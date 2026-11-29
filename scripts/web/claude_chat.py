"""Súkromné rozhovory v EOS cez firemné Claude API."""

import hashlib
import json
import os
import tempfile
import time
from contextlib import aclosing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import Form, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse

from scripts.ai import chat_client
from scripts.audit import audit
from scripts.ai.context import Turn, prepare_context

from .tailnet_identity import authorized_user

MAX_TURNS = 60
# Allow an 8 000-character prompt even if each Unicode character takes four bytes.
MAX_CONTEXT_BYTES = 32_000
# A request lock older than this is left over from a crashed worker. The Claude client
# gives up after 40 s, so a live request never holds the lock this long.
STALE_LOCK_SECONDS = 300


def board_author(identity: str) -> str | None:
    """Map a Tailscale login to a board author from EOS_NASTENKA_AUTORI (login:marco,...)."""
    for pair in os.getenv("EOS_NASTENKA_AUTORI", "").split(","):
        login, _, author = pair.partition(":")
        if login.strip().casefold() == identity and author.strip() in {"marco", "robino"}:
            return author.strip()
    return None


def acquire(lock: Path) -> None:
    """Take the per-user request lock, replacing one left over from a crashed worker."""
    try:
        lock.mkdir(mode=0o700)
        return
    except FileExistsError:
        pass
    try:
        stale = time.time() - lock.stat().st_mtime > STALE_LOCK_SECONDS
    except FileNotFoundError:
        stale = True
    if stale:
        try:
            lock.rmdir()
        except FileNotFoundError:
            pass
        try:
            lock.mkdir(mode=0o700)
            return
        except FileExistsError:
            pass
    raise HTTPException(409, "Predošlá správa sa ešte spracúva.")


def tokens(amount) -> str:
    """12345 → „12 345“ (úzka medzera ako v ostatných číslach EOS)."""
    return f"{int(amount or 0):,}".replace(",", " ")


def cost_text(amount: float | None) -> str:
    if amount is None:
        return "cena neznáma"
    return "≈ " + (f"{amount:.2f}" if amount >= 0.01 else f"{amount:.4f}").replace(".", ",") + " $"


def add_usage(total: dict, entry: dict) -> None:
    """Pripočíta jednu odpoveď do súčtu podľa modelu: {model: {input_tokens, output_tokens, cost, known}}."""
    model = str(entry.get("model", "?"))
    row = total.setdefault(model, {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "known": True})
    used_in, used_out = int(entry.get("input_tokens", 0) or 0), int(entry.get("output_tokens", 0) or 0)
    row["input_tokens"] += used_in
    row["output_tokens"] += used_out
    cost = chat_client.estimate_cost(model, used_in, used_out)
    if cost is None:
        row["known"] = False
    else:
        row["cost"] += cost


def usage_summary(records, now: datetime) -> dict:
    """Spotreba používateľa dnes a tento mesiac (UTC) podľa modelu, zo `usage` v uložených rozhovoroch."""
    day, month = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")
    summary = {"today": {}, "month": {}}
    for record in records:
        for entry in (record.get("usage") or {}).values():
            when = str(entry.get("at", ""))
            if when.startswith(month):
                add_usage(summary["month"], entry)
                if when.startswith(day):
                    add_usage(summary["today"], entry)
    return summary


def save(path: Path, record: dict):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        try:
            json.dump(record, file, ensure_ascii=False)
            file.flush()
            os.replace(file.name, path)
        finally:
            Path(file.name).unlink(missing_ok=True)


def register(app, templates, root: Path, board, tools=None):
    """`tools`: scripts.ai.nastroje.Nastroje (čítanie EOS cez bránu, ADR-0027) alebo None."""
    templates.env.globals["eos_chat_available"] = lambda request: bool(
        authorized_user(request, "EOS_CHAT_USERS")
    )
    templates.env.filters["tokens"] = tokens
    templates.env.globals.update(chat_cost=lambda model, i, o: cost_text(chat_client.estimate_cost(model, i, o)),
                                 cost_text=cost_text, model_label=chat_client.model_label)

    def user_folder(request):
        identity = authorized_user(request, "EOS_CHAT_USERS")
        if not identity:
            raise HTTPException(403, "Chat je dostupný iba povoleným používateľom.")
        return root / hashlib.sha256(identity.encode()).hexdigest()

    def log_reply(request, mode, model, started, usage, result):
        """Auditný záznam odpovede: kto, výsledok, trvanie a tokeny. Bez textu rozhovoru."""
        audit("chat.reply", user=authorized_user(request, "EOS_CHAT_USERS") or "-", mode=mode, model=model,
              result=result, ms=int((time.monotonic() - started) * 1000), **usage)

    def load(folder, chat_id):
        try:
            path = folder / f"{UUID(chat_id).hex}.json"
            return path, json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, FileNotFoundError):
            raise HTTPException(404, "Rozhovor sa nenašiel.") from None

    @app.get("/chat")
    def chat(request: Request, session: str = "", error: str = "", submitted: bool = False, new: bool = False):
        folder = user_folder(request)
        chats = sorted(folder.glob("*.json"), key=lambda entry: entry.stat().st_mtime, reverse=True)
        records = [(entry.stem, json.loads(entry.read_text(encoding="utf-8"))) for entry in chats]
        sessions = [(chat_id, record["title"]) for chat_id, record in records]
        if not session and not new and not error and sessions:
            session = sessions[0][0]
        current = load(folder, session)[1] if session else None
        models = chat_client.allowed_models()
        selected = (current or {}).get("model")
        if selected not in models:
            selected = models[0] if models else ""
        conversation: dict = {}
        for entry in ((current or {}).get("usage") or {}).values():
            add_usage(conversation, entry)
        return templates.TemplateResponse(request, "claude_chat.html", {
            "sessions": sessions, "session": session, "current": current,
            "ready": all(chat_client.settings()), "error": error == "api", "submitted": submitted,
            "models": models, "selected_model": selected, "conversation_usage": conversation,
            "spending": usage_summary((record for _, record in records), datetime.now(timezone.utc)),
        }, headers={"Cache-Control": "no-store", "X-Frame-Options": "SAMEORIGIN"})

    @app.post("/chat/navrh")
    def submit_feedback(request: Request, topic: str = Form(...), text: str = Form(...),
                        session: str = Form("")):
        folder = user_folder(request)
        if session:
            load(folder, session)
        author = board_author(authorized_user(request, "EOS_CHAT_USERS"))
        if author is None:
            raise HTTPException(403, "Tvoj účet nie je priradený k autorovi nástenky (EOS_NASTENKA_AUTORI).")
        try:
            board.pridaj(autor=author, pre="robino", typ="feedback",
                         tema=topic.strip(), text=text.strip())
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        return RedirectResponse("/chat?" + (f"session={UUID(session).hex}&" if session else "") + "submitted=1", 303)

    @contextmanager
    def prepare(request, session, prompt, choice=""):
        folder = user_folder(request)
        key, model = chat_client.settings()
        if not key or not model:
            raise HTTPException(503, "Claude API ešte nie je nastavené.")
        models = chat_client.allowed_models()
        if not models:
            raise HTTPException(503, "EOS_CLAUDE_MODEL nemá platný názov modelu.")
        choice = choice.strip()
        if choice and choice not in models:
            raise HTTPException(422, "Tento model nie je v EOS povolený.")
        prompt = prompt.strip()
        if not 1 <= len(prompt) <= 8000:
            raise HTTPException(422, "Napíš správu s najviac 8 000 znakmi.")
        try:
            prompt.encode("utf-8")
        except UnicodeEncodeError:
            raise HTTPException(422, "Správa obsahuje neplatný text.") from None
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        path, record = load(folder, session) if session else (
            folder / f"{uuid4().hex}.json", {"title": prompt[:65], "messages": []}
        )
        lock = folder / ".request"
        acquire(lock)
        try:
            if session:
                path, record = load(folder, session)
            if len(record["messages"]) >= MAX_TURNS:
                raise HTTPException(422, "Tento rozhovor dosiahol limit. Začni nový.")
            # Model: výber z formulára, inak model rozhovoru, inak predvolený (prvý povolený).
            model = choice or (record.get("model") if record.get("model") in models else models[0])
            record["model"] = model
            history = record["messages"]
            turns = [
                Turn(index // 2 + 1, history[index]["content"], history[index + 1]["content"])
                for index in range(0, len(history), 2)
            ]
            context = prepare_context(
                prompt, turns, can_use_source=lambda _source: False, max_bytes=MAX_CONTEXT_BYTES,
            )
            model_messages = [{"role": message.role, "content": message.content}
                              for message in context.messages]
            def finish(answer, supplier, sources=(), usage=None):
                record["messages"] = history + [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": answer},
                ]
                if usage is not None:
                    record.setdefault("usage", {})[str(len(history) + 1)] = {
                        "model": model, "requests": int(usage.get("requests", 0)),
                        "input_tokens": int(usage.get("input_tokens", 0)),
                        "output_tokens": int(usage.get("output_tokens", 0)),
                        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    }
                if supplier:
                    record.setdefault("suppliers", {})[str(len(history) + 1)] = supplier
                if sources:
                    record.setdefault("sources", {})[str(len(history) + 1)] = list(sources)[:20]
                save(path, record)
                return f"/chat?session={path.stem}"

            yield key, model, model_messages, finish
        finally:
            lock.rmdir()

    @app.post("/chat")
    def chat_send(request: Request, session: str = Form(""), prompt: str = Form(...), model: str = Form("")):
        with prepare(request, session, prompt, model) as (key, model, messages, finish):
            started, usage = time.monotonic(), chat_client.new_usage()
            try:
                answer, supplier, sources = chat_client.reply(key, model, messages, tools, usage=usage)
            except ImportError:
                log_reply(request, "form", model, started, usage, "missing_dependency")
                raise HTTPException(503, "Chýba voliteľná závislosť EOS pre Claude API.") from None
            except chat_client.ChatError:
                log_reply(request, "form", model, started, usage, "api_error")
                return RedirectResponse("/chat?error=api" + (f"&session={UUID(session).hex}" if session else ""), 303)
            log_reply(request, "form", model, started, usage, "ok")
            return RedirectResponse(finish(answer, supplier, sources, usage=usage), 303)

    @app.post("/chat/stream")
    async def chat_stream(request: Request, session: str = Form(""), prompt: str = Form(...), model: str = Form("")):
        choice = model
        user_folder(request)

        def event(kind, text):
            return json.dumps({"type": kind, "text": text}, ensure_ascii=False) + "\n"

        async def generate():
            started, usage, model = time.monotonic(), chat_client.new_usage(), ""
            try:
                with prepare(request, session, prompt, choice) as (key, model, messages, finish):
                    async with aclosing(chat_client.stream_reply(key, model, messages, tools, usage=usage)) as stream:
                        async for update in stream:
                            if isinstance(update, str):
                                yield event("delta", update)
                            else:
                                location = finish(*update, usage=usage)
                    log_reply(request, "stream", model, started, usage, "ok")
                    yield event("done", location)
            except HTTPException as exc:
                yield event("error", exc.detail)
            except (ImportError, OSError, chat_client.ChatError) as exc:
                log_reply(request, "stream", model, started, usage, type(exc).__name__)
                yield event("error", "Claude nevrátil odpoveď. Správu môžeš skúsiť znova.")

        return StreamingResponse(generate(), media_type="application/x-ndjson",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    def supplier_proposal(request: Request, session: str, turn: str) -> dict:
        _, record = load(user_folder(request), session)
        proposal = record.get("suppliers", {}).get(turn)
        if proposal is None:
            raise HTTPException(404, "Návrh dodávateľa sa nenašiel.")
        return {**proposal, "status": "verify"}

    return supplier_proposal
