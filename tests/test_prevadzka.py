"""ADR-0025: prevádzkové záznamy (scripts/prevadzka), Gmail cez IMAP (scripts/gmail) a ich stránky v UI.

Všetko na fiktívnych dátach v dočasnom priečinku. Gmail nahrádza falošný IMAP server, nič sa
nikam nepripája. Testy UI potrebujú `.[ui]`, inak sa preskočia.
"""
import email
import hashlib
import email.policy
import imaplib
import json
import os
import re
import sys
import stat
import tempfile
import time
import unittest
from contextlib import asynccontextmanager
from email.message import EmailMessage
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from jsonschema import Draft202012Validator

from scripts import gmail as G
from scripts import prevadzka as P
from scripts.prevadzka.__main__ import import_export
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None

PASSWORD = "abcd efgh ijkl mnop"


def mail(uid, thrid, subject, sender, date, body, html=False, msgid=None, attachments=()):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Date"] = sender, "firma@example.com", subject, date
    m["Message-ID"] = msgid or f"<m{uid}@example.org>"
    if html:
        m.set_content("<p>Dobrý deň,<br>prosím ponuku.</p><script>x()</script>", subtype="html")
    else:
        m.set_content(body)
    for name, data in attachments:
        m.add_attachment(data, maintype="application", subtype="octet-stream", filename=name)
    return {"uid": uid, "thrid": thrid, "raw": m.as_bytes()}


class FakeIMAP:
    """Minimálny IMAP podľa toho, čo posiela Gmail: LIST s príznakmi, UID SEARCH X-GM-RAW/X-GM-THRID, FETCH, APPEND."""
    instances = []

    def __init__(self, messages=(), password=PASSWORD.replace(" ", "")):
        self.messages, self.password, self.appended, self.literal = list(messages), password, [], None
        FakeIMAP.instances.append(self)

    def login(self, user, pw):
        if pw != self.password:
            raise imaplib.IMAP4.error("[AUTHENTICATIONFAILED] Invalid credentials")
        return "OK", [b"ok"]

    def list(self):
        return "OK", [b'(\\HasNoChildren) "/" "INBOX"', b'(\\All \\HasNoChildren) "/" "[Gmail]/V&AWE-etky spr&AOE-vy"',
                      b'(\\Drafts \\HasNoChildren) "/" "[Gmail]/Koncepty"']

    def select(self, box, readonly=False):
        self.selected = box
        return "OK", [b"1"]

    def uid(self, cmd, *args):
        if cmd == "SEARCH":
            if "X-GM-THRID" in args:
                ids = [m["uid"] for m in self.messages if m["thrid"] == args[-1]]
            else:
                self.query = self.literal.decode()
                ids = [m["uid"] for m in self.messages]
            return "OK", [" ".join(ids).encode()]
        wanted = args[0].split(",")
        data = []
        for m in self.messages:
            if m["uid"] in wanted:
                data.append((f"{m['uid']} (X-GM-THRID {m['thrid']} X-GM-MSGID 9{m['uid']} UID {m['uid']} BODY[] {{{len(m['raw'])}}}".encode(), m["raw"]))
                data.append(b")")
        return "OK", data

    def append(self, box, flags, date, raw):
        self.appended.append((box, flags, raw))
        return "OK", [b"APPEND completed"]

    def logout(self):
        return "BYE", [b""]


def fiktivne_vlakno():
    return [mail("11", "500", "Dopyt na fiktívny diel", "Fiktívny Zákazník <zakaznik@example.org>", "Mon, 05 Jan 2026 08:00:00 +0100",
                 "Dobrý deň,\nprosím ponuku na fiktívny diel A, 4 ks."),
            mail("12", "500", "Re: Dopyt na fiktívny diel", "firma@example.com", "Mon, 05 Jan 2026 09:00:00 +0100", "Doplňte výkres."),
            mail("13", "501", "Iný fiktívny dopyt", "Iný <iny@example.org>", "Tue, 06 Jan 2026 08:00:00 +0100", "", html=True)]


class StoreAndImportTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.store = P.Prevadzka(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_records_are_validated_and_stored_outside_git_paths(self):
        rec = self.store.save("sklad", {"id": "s-1", "name": "Fiktívna položka", "qty": 2.0})
        self.assertTrue((Path(self._tmp.name) / "_eos" / "prevadzka" / "sklad" / "s-1.json").is_file())
        self.assertEqual(self.store.get("sklad", "s-1")["qty"], 2.0)
        self.assertTrue(rec["createdAt"].endswith("Z"))
        cases = {"zlý-stav": ("ponuky", {"id": "q-1", "status": "hotovo", "items": []}),
                 "záporné-množstvo": ("sklad", {"id": "s-2", "name": "x", "qty": -1}),
                 "neznáme-pole": ("dodavatelia", {"id": "d-1", "name": "x", "category": "y", "status": "used", "heslo": "z"})}
        for name, (kind, record) in cases.items():
            with self.subTest(name), self.assertRaises(P.RecordError):
                self.store.save(kind, record)
        for bad in ("../x", "A", ""):
            with self.subTest(bad), self.assertRaises(KeyError):
                self.store.get("sklad", bad)
        self.store.delete("sklad", "s-1")
        self.assertEqual(self.store.list("sklad"), [])

    def test_import_maps_prototype_statuses_and_keeps_existing(self):
        export = {
            "suppliers": [{"id": "fiktivny-a", "name": "Fiktívny A", "category": "Kategória", "status": "Používame", "web": "https://example.com", "updatedAt": "x"}],
            "kb": [{"id": "k1", "title": "Fiktívne pravidlo", "category": "Iné", "source": "—", "content": "text"}],
            "quotes": [{"id": "q-1", "number": "CP 9001", "status": "Koncept v Gmaile", "items": [{"name": "Diel", "qty": "2", "unitPrice": "1,5", "basis": "KB"}],
                        "threadId": "abc"}],
            "orders": [{"id": "o-1", "status": "Čaká na materiál", "oitems": [{"name": "Diel", "qty": "2"}],
                        "materials": [{"name": "Tyč", "status": "Objednať"}], "operations": [{"part": "Diel", "minPerPiece": "", "done": True}]}],
            "stock": [{"id": "s-1", "name": "Tyč", "qty": "3", "minQty": ""}],
        }
        report = import_export(export, self.store)
        self.assertEqual({k: v["imported"] for k, v in report.items()}, {"dodavatelia": 1, "kb": 1, "sklad": 1, "ponuky": 1, "objednavky": 1})
        self.assertEqual(self.store.get("dodavatelia", "fiktivny-a")["status"], "used")
        self.assertIsNone(self.store.get("kb", "k1")["source"])
        q = self.store.get("ponuky", "q-1")
        self.assertEqual((q["status"], q["items"][0]["unitPrice"], q["items"][0]["note"]), ("gmail_draft", 1.5, "návrh ceny: KB"))
        o = self.store.get("objednavky", "o-1")
        self.assertEqual((o["status"], o["materials"][0]["status"], o["items"][0]["qty"]), ("waiting_material", "to_order", 2.0))
        again = import_export(export, self.store)
        self.assertEqual(again["dodavatelia"], {"imported": 0, "skipped": 1, "failed": 0})


class GmailTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self._tmp.name) / "cfg" / "gmail.json"

    def tearDown(self):
        self._tmp.cleanup()

    def gmail(self, messages=(), password=PASSWORD):
        self.imap = FakeIMAP(messages)
        return G.Gmail("firma@example.com", password, lambda: self.imap)

    def test_search_groups_threads_and_reads_bodies(self):
        g = self.gmail(fiktivne_vlakno())
        threads = g.search("dopyt čšť")
        self.assertEqual(self.imap.query, "dopyt čšť")  # diakritika ide ako UTF-8 literál
        self.assertEqual(self.imap.selected, '"[Gmail]/V&AWE-etky spr&AOE-vy"')  # priečinok podľa \\All, nie podľa jazyka
        self.assertEqual([(t["threadId"], t["count"]) for t in threads], [("501", 1), ("500", 2)])
        self.assertEqual(threads[1]["subject"], "Dopyt na fiktívny diel")  # predmet z prvej správy vlákna
        msgs = g.thread("500")
        self.assertEqual([m["messageId"] for m in msgs], ["<m11@example.org>", "<m12@example.org>"])
        self.assertIn("fiktívny diel A", msgs[0]["text"])
        html = g.thread("501")[0]["text"]
        self.assertIn("prosím ponuku", html)
        self.assertNotIn("<", html)
        self.assertNotIn("x()", html)
        with self.assertRaises(G.GmailError):
            g.thread("1 OR 1")

    def test_draft_is_appended_as_reply_and_never_sent(self):
        g = self.gmail()
        g.create_draft("Fiktívny <zakaznik@example.org>", "Re: Dopyt", "Text ponuky", in_reply_to="<m12@example.org>")
        box, flags, raw = self.imap.appended[0]
        self.assertEqual((box, flags), ('"[Gmail]/Koncepty"', "\\Draft"))
        self.assertIn(b"In-Reply-To: <m12@example.org>", raw)
        self.assertIn(b"To: zakaznik@example.org", raw)
        self.assertFalse(hasattr(g, "send"))
        with self.assertRaises(G.GmailError):
            g.create_draft("bez zavináča", "x", "y")

    def test_wrong_password_gives_readable_error_without_secret(self):
        g = self.gmail(password="zle heslo")
        with self.assertRaises(G.GmailError) as e:
            g.test()
        self.assertIn("heslo aplikácie", str(e.exception))
        self.assertNotIn("zleheslo", str(e.exception))

    def test_config_file_is_private_and_removable(self):
        G.save_config("firma@example.com", "abcdefghijklmnop", self.cfg)
        self.assertEqual(stat.S_IMODE(self.cfg.stat().st_mode), 0o600)
        self.assertEqual(G.load_config(self.cfg)["email"], "firma@example.com")
        G.delete_config(self.cfg)
        self.assertIsNone(G.load_config(self.cfg))


@unittest.skipIf(TestClient is None, "UI závislosti nie sú nainštalované (pip install -e .[ui])")
class PrevadzkaUiTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.intake, self.cfg = base / "intake", base / "cfg" / "gmail.json"
        self.imap = FakeIMAP(fiktivne_vlakno())
        self.client = TestClient(create_app(ROOT, self.intake, base / "spravy", gmail_config=self.cfg, imap_factory=lambda: self.imap,
                                            allowed_hosts={"eos.fiktivna-siet.ts.net"}))
        self.store = P.Prevadzka(self.intake)

    def tearDown(self):
        self._tmp.cleanup()

    def serve_client(self, login):
        origin = "https://eos.fiktivna-siet.ts.net"
        self.enterContext(patch.dict(os.environ, {
            "EOS_SERVE_ORIGIN": origin, "EOS_MAIL_SENDERS": "owner@example.org",
            "EOS_CHAT_USERS": "owner@example.org,brother@example.org",
            "EOS_NASTENKA_AUTORI": "owner@example.org:robino,brother@example.org:marco",
            "ANTHROPIC_API_KEY": "fake-key", "EOS_CLAUDE_MODEL": "fake-model",
        }))
        return TestClient(self.client.app, base_url=origin, headers={
            "origin": origin, "tailscale-user-login": login,
        }, follow_redirects=False, client=("127.0.0.1", 50000))

    def test_send_requires_matching_preview_and_rejects_repeated_confirmation(self):
        client = self.serve_client("owner@example.org")
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.store.save("ponuky", {"id": "cp-test", "status": "draft", "items": [],
                                  "email": "recipient@example.org", "subject": "Test",
                                  "gmail": {"messageId": "<original@example.org>"}})
        url = "/ponuka/cp-test/odoslat"
        self.assertEqual(client.get(url, headers={"tailscale-user-login": "brother@example.org"}).status_code, 403)
        preview = client.get(url)
        self.assertEqual(preview.status_code, 200)
        fingerprint = re.search(r'name="fingerprint" value="([a-f0-9]+)"', preview.text)[1]
        with patch.object(G.smtplib, "SMTP_SSL") as smtp:
            self.assertEqual(client.post(url, data={"fingerprint": "old"}).status_code, 409)
            smtp.assert_not_called()
            form = {"fingerprint": fingerprint}
            self.assertEqual(client.post(url, data=form).status_code, 303)
            self.assertEqual(client.post(url, data=form).status_code, 409)
            smtp.return_value.send_message.assert_called_once()
            message = smtp.return_value.send_message.call_args.args[0]
            self.assertEqual(str(message["To"]), "recipient@example.org")
            self.assertEqual(str(message["Subject"]), "Re: Test")
            self.assertEqual(str(message["In-Reply-To"]), "<original@example.org>")
        self.assertEqual(self.store.get("ponuky", "cp-test")["status"], "sent")

    def test_claude_chat_continues_and_is_private_per_tailscale_identity(self):
        client = self.serve_client("owner@example.org")
        sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=RuntimeError)
        messages = sdk.Anthropic.return_value.__enter__.return_value.messages
        messages.create.return_value = SimpleNamespace(content=[
            SimpleNamespace(type="text", text="<b>Fiktívny návrh</b>"),
        ])
        with patch.dict(sys.modules, {"anthropic": sdk}):
            first = client.post("/chat", data={"prompt": "Napíš pozdrav"})
            self.assertEqual(first.status_code, 303)
            url = first.headers["location"]
            session = url.split("=")[-1]
            self.assertIn("&lt;b&gt;Fiktívny návrh&lt;/b&gt;", client.get(url).text)
            other = {"tailscale-user-login": "brother@example.org"}
            self.assertEqual(client.get(url, headers=other).status_code, 404)
            self.assertEqual(client.post("/chat", headers=other, data={"session": session, "prompt": "Ahoj"}).status_code, 404)
            self.assertEqual(client.post("/chat", data={"session": session, "prompt": "Skráť ho"}).status_code, 303)
        self.assertEqual([m["role"] for m in messages.create.call_args.kwargs["messages"]],
                         ["user", "assistant", "user"])

    def test_claude_stream_limits_context_and_preserves_full_private_transcript(self):
        client = self.serve_client("owner@example.org")
        sent = []

        async def text_deltas():
            yield "<b>"
            yield "Odpoveď</b>"

        async def final_message():
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="<b>Odpoveď</b>")])

        @asynccontextmanager
        async def stream(**kwargs):
            sent.append(kwargs["messages"])
            yield SimpleNamespace(text_stream=text_deltas(), get_final_message=final_message)

        @asynccontextmanager
        async def api_client(**_kwargs):
            yield SimpleNamespace(messages=SimpleNamespace(stream=stream))

        sdk = SimpleNamespace(AsyncAnthropic=api_client, APIError=RuntimeError)
        with patch.dict(sys.modules, {"anthropic": sdk}):
            session = ""
            for index in range(7):
                response = client.post("/chat/stream", data={"session": session, "prompt": f"Otázka {index}"})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["cache-control"], "no-store")
                events = [json.loads(line) for line in response.iter_lines()]
                self.assertEqual(events[:2], [{"type": "delta", "text": "<b>"},
                                              {"type": "delta", "text": "Odpoveď</b>"}])
                self.assertEqual(events[2]["type"], "done")
                location = events[2]["text"]
                session = location.split("=")[-1]
            other = {"tailscale-user-login": "brother@example.org"}
            denied = client.post("/chat/stream", headers=other, data={"session": session, "prompt": "Cudzí chat"})
            self.assertEqual(json.loads(denied.text)["type"], "error")

        self.assertEqual(len(sent), 7)
        self.assertEqual([m["content"] for m in sent[-1] if m["role"] == "user"],
                         [f"Otázka {index}" for index in range(1, 7)])
        transcript = client.get(location).text
        self.assertIn("Otázka 0", transcript)
        self.assertIn("&lt;b&gt;Odpoveď&lt;/b&gt;", transcript)

    def chat_record(self, login, session):
        folder = self.intake / "_eos" / "chat" / hashlib.sha256(login.encode()).hexdigest()
        return json.loads((folder / f"{session}.json").read_text(encoding="utf-8"))

    def test_chat_model_is_chosen_from_allowed_list_and_kept_per_conversation(self):
        """Model iba z EOS_CLAUDE_MODEL a EOS_CLAUDE_MODELS; rozhovor si ho pamätá."""
        client = self.serve_client("owner@example.org")
        self.enterContext(patch.dict(os.environ, {"EOS_CLAUDE_MODELS": "claude-haiku-5-5, claude-opus-5-5"}))
        sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=RuntimeError)
        create = sdk.Anthropic.return_value.__enter__.return_value.messages.create
        create.return_value = SimpleNamespace(content=[SimpleNamespace(type="text", text="Fiktívna odpoveď")],
                                              usage=SimpleNamespace(input_tokens=1000, output_tokens=200))
        with patch.dict(sys.modules, {"anthropic": sdk}):
            page = client.get("/chat?new=1").text
            self.assertIn('<option value="fake-model" selected>', page)
            self.assertIn('<option value="claude-opus-5-5" >Opus 5.5</option>', page)
            first = client.post("/chat", data={"prompt": "Otázka", "model": "claude-opus-5-5"})
            session = first.headers["location"].split("=")[-1]
            self.assertEqual(create.call_args.kwargs["model"], "claude-opus-5-5")
            client.post("/chat", data={"session": session, "prompt": "Ďalšia otázka"})
            self.assertEqual(create.call_args.kwargs["model"], "claude-opus-5-5")
            client.post("/chat", data={"session": session, "prompt": "Rýchlo", "model": "claude-haiku-5-5"})
            self.assertEqual(create.call_args.kwargs["model"], "claude-haiku-5-5")
            calls = create.call_count
            for model in ("claude-fable-5-2", "fake-model; rm", "Opus 5.5"):
                with self.subTest(model):
                    denied = client.post("/chat", data={"session": session, "prompt": "Iný model", "model": model})
                    self.assertEqual(denied.status_code, 422)
            self.assertEqual(create.call_count, calls)
            self.assertIn('<option value="claude-haiku-5-5" selected>', client.get(f"/chat?session={session}").text)
        record = self.chat_record("owner@example.org", session)
        self.assertEqual(record["model"], "claude-haiku-5-5")
        self.assertEqual([record["usage"][turn]["model"] for turn in ("1", "3", "5")],
                         ["claude-opus-5-5", "claude-opus-5-5", "claude-haiku-5-5"])

    def test_chat_shows_token_usage_per_answer_conversation_and_month(self):
        client = self.serve_client("owner@example.org")
        self.enterContext(patch.dict(os.environ, {"EOS_CLAUDE_MODEL": "claude-opus-5-5"}))
        sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=RuntimeError)
        create = sdk.Anthropic.return_value.__enter__.return_value.messages.create
        create.return_value = SimpleNamespace(content=[SimpleNamespace(type="text", text="Fiktívna odpoveď")],
                                              usage=SimpleNamespace(input_tokens=12000, output_tokens=500))
        with patch.dict(sys.modules, {"anthropic": sdk}):
            session = client.post("/chat", data={"prompt": "Otázka"}).headers["location"].split("=")[-1]
        record = self.chat_record("owner@example.org", session)
        self.assertEqual({k: record["usage"]["1"][k] for k in ("model", "requests", "input_tokens", "output_tokens")},
                         {"model": "claude-opus-5-5", "requests": 1, "input_tokens": 12000, "output_tokens": 500})
        # Staršie rozhovory: jeden bez údajov o spotrebe, jeden z minulého mesiaca.
        folder = self.intake / "_eos" / "chat" / hashlib.sha256(b"owner@example.org").hexdigest()
        old = {"title": "Starý", "messages": [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]}
        (folder / ("a" * 32 + ".json")).write_text(json.dumps(old), encoding="utf-8")
        last_month = {**old, "usage": {"1": {"model": "claude-opus-5-5", "requests": 1, "input_tokens": 999000,
                                             "output_tokens": 0, "at": "2000-01-15T10:00:00+00:00"}}}
        (folder / ("b" * 32 + ".json")).write_text(json.dumps(last_month), encoding="utf-8")
        page = client.get(f"/chat?session={session}").text
        # 12 000 × 4 $ + 500 × 20 $ za milión = 0,058 $
        self.assertIn("Opus 5.5 · 12 000 vstup / 500 výstup · ≈ 0,06 $", page)
        self.assertIn("Rozhovor spolu:", page)
        spending = page[page.index("<summary>Spotreba</summary>"):]
        self.assertEqual(spending.count("12 000"), 2)  # dnes aj tento mesiac
        self.assertNotIn("999 000", spending)
        self.assertIn("Spotreba nezaznamenaná", client.get("/chat?session=" + "a" * 32).text)

    def test_stream_uses_chosen_model_and_saves_its_usage(self):
        client = self.serve_client("owner@example.org")
        self.enterContext(patch.dict(os.environ, {"EOS_CLAUDE_MODELS": "claude-haiku-5-5"}))
        models = []

        async def text_deltas():
            yield "Odpoveď"

        async def final_message():
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="Odpoveď")],
                                   usage=SimpleNamespace(input_tokens=300, output_tokens=40))

        @asynccontextmanager
        async def stream(**kwargs):
            models.append(kwargs["model"])
            yield SimpleNamespace(text_stream=text_deltas(), get_final_message=final_message)

        @asynccontextmanager
        async def api_client(**_kwargs):
            yield SimpleNamespace(messages=SimpleNamespace(stream=stream))

        with patch.dict(sys.modules, {"anthropic": SimpleNamespace(AsyncAnthropic=api_client, APIError=RuntimeError)}):
            response = client.post("/chat/stream", data={"prompt": "Otázka", "model": "claude-haiku-5-5"})
            denied = client.post("/chat/stream", data={"prompt": "Otázka", "model": "claude-opus-5-5"})
        session = json.loads(response.text.splitlines()[-1])["text"].split("=")[-1]
        self.assertEqual(models, ["claude-haiku-5-5"])
        self.assertEqual(json.loads(denied.text)["type"], "error")
        usage = self.chat_record("owner@example.org", session)["usage"]["1"]
        self.assertEqual((usage["model"], usage["input_tokens"], usage["output_tokens"]), ("claude-haiku-5-5", 300, 40))

    def test_gmail_order_prefills_job_and_keeps_reviewed_source_once(self):
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.imap.messages = [mail(
            "22", "502", "Objednávka fiktívnych držiakov", "Demo <demo@example.org>",
            "Mon, 05 Jan 2026 08:00:00 +0100",
            "Číslo objednávky: DEMO-2\nMnožstvo: 2 ks\nTermín dodania: podľa dohody",
        )]
        self.assertIn("Objednávka fiktívnych držiakov", self.client.get("/nova?hladat=1").text)
        preview = self.client.get("/nova?vlakno=502")
        self.assertIn('name="number" maxlength="300" value="DEMO-2"', preview.text)
        self.assertIn('name="quantity" maxlength="300" value="2 ks"', preview.text)
        form = {"vlakno": "502", "nazov": "Overená ukážka", "kto": "Marco", "number": "DEMO-2",
                "customer": "Upravený zákazník", "quantity": "2 ks"}
        first = self.client.post("/nova", data=form, files={"subory": ("vykres.txt", b"demo")},
                                 follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        url = first.headers["location"]
        self.assertEqual(self.client.post("/nova", data=form, follow_redirects=False).headers["location"], url)
        self.assertIn("Upravený zákazník", self.client.get(url).text)
        files = list(self.intake.glob("JOB-*/objednavka/objednavka-*.txt"))
        self.assertEqual(len(files), 1)
        self.assertIn("Pôvodný e-mail", files[0].read_text())
        self.assertTrue(files[0].parents[1].joinpath("vykresy/vykres.txt").exists())

    def test_gmail_order_saves_checked_attachments_with_chosen_type(self):
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.imap.messages = [mail(
            "23", "503", "Objednávka fiktívneho valca", "Demo <demo@example.org>", "Mon, 05 Jan 2026 08:00:00 +0100",
            "Zákazník: Fiktívny zákazník", attachments=[("výkres valca.pdf", b"%PDF-1.4 fiktivny"),
                                                        ("zadanie.docx", b"docx"), ("podpis.png", b"png")],
        )]
        preview = self.client.get("/nova?vlakno=503").text
        self.assertEqual(preview.count('name="prilohy"'), 3)
        self.assertIn('name="priloha-0"', preview)
        form = {"vlakno": "503", "nazov": "Fiktívny valec", "kto": "Marco", "customer": "Fiktívny zákazník",
                "prilohy": ["0", "1"], "priloha-0": "vykresy", "priloha-1": "dopyt", "priloha-2": "ine"}
        r = self.client.post("/nova", data=form, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        job = self.intake / r.headers["location"].split("/")[-1].split("?")[0]
        manifest = json.loads((job / "manifest.json").read_text(encoding="utf-8"))
        paths = sorted(f["path"] for f in manifest["files"])
        self.assertIn("vykresy/výkres valca.pdf", paths)
        self.assertIn("dopyt/zadanie.docx", paths)
        self.assertFalse(any("podpis" in p for p in paths))  # nezaškrtnutá príloha
        self.assertEqual((job / "vykresy" / "výkres valca.pdf").read_bytes(), b"%PDF-1.4 fiktivny")

    def test_gmail_attachment_failure_keeps_order_and_reports_skipped(self):
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.imap.messages = [mail("24", "504", "Objednávka", "Demo <demo@example.org>", "Mon, 05 Jan 2026 08:00:00 +0100",
                                   "Text", attachments=[("a.pdf", b"%PDF")])]
        form = {"vlakno": "504", "nazov": "Fiktívna", "kto": "Marco", "prilohy": ["0"], "priloha-0": "tajne"}
        r = self.client.post("/nova", data=form, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertIn("preskocene=a.pdf", r.headers["location"])
        with patch.object(G.Gmail, "attachment_files", side_effect=G.GmailError("výpadok")):
            form.update(vlakno="504", nazov="Iná")
            self.imap.messages = [mail("25", "505", "Objednávka 2", "Demo <demo@example.org>",
                                       "Mon, 05 Jan 2026 08:00:00 +0100", "Text", attachments=[("b.pdf", b"%PDF")])]
            form["vlakno"] = "505"
            r = self.client.post("/nova", data=form, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertIn("pr%C3%ADlohy+z+Gmailu", r.headers["location"])

    def test_gmail_attachments_only_from_message_of_the_thread(self):
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.imap.messages = fiktivne_vlakno()
        gmail = G.Gmail("firma@example.com", PASSWORD, imap_factory=lambda: self.imap)
        with self.assertRaises(G.GmailError):
            gmail.attachment_files("500", "13")  # správa z iného vlákna
        for bad in (("500", "1 OR 2"), ("x", "11")):
            with self.subTest(bad), self.assertRaises(G.GmailError):
                gmail.attachment_files(*bad)

    def test_quote_from_costing_prefills_item_customer_and_links_job(self):
        from scripts import job_intake
        from scripts.calc import kalkulacia as K
        from tests.test_kalkulacia import fiktivna_kalkulacia
        job_intake.cmd_new("JOB-2026-9101", "Fiktívny valec 2 ks", "test-suite", intake=self.intake)
        job_intake.cmd_new("JOB-2026-9102", "Fiktívna bez kalkulácie", "test-suite", intake=self.intake)
        kalk = dict(fiktivna_kalkulacia(), jobRef="JOB-2026-9101")
        (self.intake / "_eos" / "kalkulacie").mkdir(parents=True, exist_ok=True)
        (self.intake / "_eos" / "kalkulacie" / "JOB-2026-9101.json").write_text(json.dumps(kalk), encoding="utf-8")
        order = self.intake / "JOB-2026-9101" / "objednavka"
        order.mkdir(exist_ok=True)
        (order / ("objednavka-" + "a" * 32 + ".txt")).write_text(
            "Zákazník: Fiktívny zákazník\nKontaktný e-mail: zakaznik@example.org\n\nPôvodný e-mail\nText", encoding="utf-8")
        from scripts.job_intake import cmd_scan
        cmd_scan(self.intake / "JOB-2026-9101")
        self.store.save("ponuky", {"id": "cp-stara", "number": "CP 41", "status": "sent", "items": []})

        detail = self.client.get("/zakazka/JOB-2026-9101").text
        self.assertIn("Vytvoriť ponuku z kalkulácie", detail)
        r = self.client.post("/zakazka/JOB-2026-9101/ponuka", follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        quote = self.store.get("ponuky", r.headers["location"].rsplit("/", 1)[1])
        expected = K.vypocitaj(kalk)
        self.assertEqual((quote["number"], quote["status"], quote["jobRef"]), ("CP 42", "draft", "JOB-2026-9101"))
        self.assertEqual((quote["customer"], quote["email"]), ("Fiktívny zákazník", "zakaznik@example.org"))
        self.assertEqual(quote["items"], [{"name": "Fiktívny valec 2 ks", "qty": kalk["mnozstvo"], "unit": "ks",
                                           "unitPrice": expected["zaKus"], "note": "Z kalkulácie JOB-2026-9101"}])
        self.assertIn(f'href="/ponuka/{quote["id"]}"', self.client.get("/zakazka/JOB-2026-9101").text)
        self.assertEqual((quote["eosProposal"]["totalEur"], quote["eosProposal"]["jobRef"]),
                         (round(expected["spolu"], 2), "JOB-2026-9101"))            # pôvodný návrh EOS (ADR-0040)
        self.assertIsNone(quote["eosProposal"]["coefficient"])           # bez koeficientu výrobná cena s upozornením
        self.assertIn("BEZ koeficientu", quote["notes"])
        self.assertIn("Interný koeficient firmy nie je nastavený", detail)
        self.client.post("/zakazka/JOB-2026-9101/koeficient", data={"hodnota": "1,5", "dovod": "fiktívny dôvod"})
        r = self.client.post("/zakazka/JOB-2026-9101/ponuka", follow_redirects=False)
        quote = self.store.get("ponuky", r.headers["location"].rsplit("/", 1)[1])
        predaj = round(expected["spolu"] * 1.5, 2)                       # otázka 36: výrobná × koeficient zákazky
        self.assertEqual((quote["eosProposal"]["totalEur"], quote["eosProposal"]["coefficient"],
                          quote["eosProposal"]["productionCostEur"]), (predaj, 1.5, round(expected["spolu"], 2)))
        self.assertEqual(quote["items"][0]["unitPrice"], round(predaj / kalk["mnozstvo"], 2))
        self.assertIn("Zhoda návrhu EOS", self.client.get("/ponuky/zhoda").text)
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9102/ponuka").status_code, 409)
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9999/ponuka").status_code, 404)
        self.assertNotIn("Vytvoriť ponuku z kalkulácie", self.client.get("/zakazka/JOB-2026-9102").text)

    def test_ai_supplier_uses_private_proposal_and_existing_save_form(self):
        client = self.serve_client("owner@example.org")
        sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=RuntimeError)
        messages = sdk.Anthropic.return_value.__enter__.return_value.messages
        messages.create.return_value = SimpleNamespace(content=[SimpleNamespace(
            type="tool_use", name="propose_supplier",
            input={"name": "Ukážkový dodávateľ", "category": "Náradie",
                   "web": "javascript:alert(1)", "status": "used"},
        )])
        with patch.dict(sys.modules, {"anthropic": sdk}):
            url = client.post("/chat", data={"prompt": "Pridaj dodávateľa"}).headers["location"]
        self.assertEqual(self.store.list("dodavatelia"), [])
        self.assertIn("Skontrolovať dodávateľa", client.get(url).text)
        draft = "/dodavatelia/novy?chat=" + url.split("=")[-1] + "&turn=1"
        self.assertEqual(client.get(draft, headers={"tailscale-user-login": "brother@example.org"}).status_code, 404)
        form = client.get(draft)
        self.assertIn("Ukážkový dodávateľ", form.text)
        self.assertNotIn("javascript:alert(1)", form.text)
        self.assertEqual(client.post("/dodavatelia/novy", data={
            "name": "Ukážkový dodávateľ", "category": "Náradie", "status": "verify",
        }).status_code, 303)
        self.assertEqual(self.store.list("dodavatelia")[0]["status"], "verify")

    def test_chat_feedback_is_saved_for_robino(self):
        client = self.serve_client("brother@example.org")
        response = client.post("/chat/navrh", data={"topic": "Fiktívne zlepšenie", "text": "Pridať filter."})
        self.assertEqual(response.headers["location"], "/chat?submitted=1")
        self.assertIn("Fiktívne zlepšenie", client.get("/stav").text)

    def test_chat_feedback_author_follows_tailscale_identity(self):
        spravy = Path(self._tmp.name) / "spravy"
        for login, author in (("brother@example.org", "marco"), ("owner@example.org", "robino")):
            client = self.serve_client(login)
            topic = f"Fiktívny podnet {author}"
            self.assertEqual(client.post("/chat/navrh", data={"topic": topic, "text": "Text."}).status_code, 303)
            saved = [json.loads(p.read_text(encoding="utf-8")) for p in spravy.glob("*.json")]
            self.assertEqual([m["autor"] for m in saved if m["tema"] == topic], [author])

    def test_chat_feedback_rejects_identity_without_board_author(self):
        client = self.serve_client("brother@example.org")
        self.enterContext(patch.dict(os.environ, {"EOS_NASTENKA_AUTORI": "owner@example.org:robino"}))
        response = client.post("/chat/navrh", data={"topic": "Fiktívny podnet", "text": "Text."})
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("Fiktívny podnet", client.get("/stav").text)

    def test_chat_replaces_lock_left_by_crashed_worker(self):
        client = self.serve_client("owner@example.org")
        sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=RuntimeError)
        messages = sdk.Anthropic.return_value.__enter__.return_value.messages
        messages.create.return_value = SimpleNamespace(content=[SimpleNamespace(type="text", text="Fiktívna odpoveď")])
        folder = self.intake / "_eos" / "chat" / hashlib.sha256(b"owner@example.org").hexdigest()
        lock = folder / ".request"
        lock.mkdir(parents=True)
        with patch.dict(sys.modules, {"anthropic": sdk}):
            self.assertEqual(client.post("/chat", data={"prompt": "Ahoj"}).status_code, 409)
            old = time.time() - 3600
            os.utime(lock, (old, old))
            self.assertEqual(client.post("/chat", data={"prompt": "Ahoj"}).status_code, 303)
        self.assertFalse(lock.exists())

    def test_personal_gmail_connect_and_disconnect_leave_other_identity_unchanged(self):
        client = self.serve_client("owner@example.org")
        self.enterContext(patch.dict(os.environ, {"EOS_GMAIL_USERS": "owner@example.org,brother@example.org"}))
        other = {"tailscale-user-login": "brother@example.org"}
        login = {"email": "owner-mail@example.org", "heslo": PASSWORD}
        self.assertEqual(client.post("/gmail", data=login).status_code, 303)
        self.assertNotIn(login["email"], client.get("/gmail", headers=other).text)
        brother_login = {**login, "email": "brother-mail@example.org"}
        self.assertEqual(client.post("/gmail", headers=other, data=brother_login).status_code, 303)
        self.assertIn(brother_login["email"], client.get("/gmail", headers=other).text)
        self.assertEqual(client.post("/gmail", headers=other, data={"akcia": "odpojit"}).status_code, 303)
        self.assertIn(login["email"], client.get("/gmail").text)
        self.assertFalse(self.cfg.exists())

    def test_gmail_connects_only_with_valid_app_password(self):
        r = self.client.post("/gmail", data={"email": "firma@example.com", "heslo": "zle"})
        self.assertEqual(r.status_code, 422)
        self.assertFalse(self.cfg.exists())
        r = self.client.post("/gmail", data={"email": "firma@example.com", "heslo": PASSWORD}, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertEqual(G.load_config(self.cfg)["appPassword"], PASSWORD.replace(" ", ""))
        self.assertNotIn(PASSWORD.replace(" ", ""), self.client.get("/gmail").text)
        self.client.post("/gmail", data={"akcia": "odpojit"})
        self.assertFalse(self.cfg.exists())

    def test_quote_from_gmail_to_draft_to_order(self):
        G.save_config("firma@example.com", PASSWORD, self.cfg)
        self.assertIn("Dopyt na fiktívny diel", self.client.get("/ponuky?hladat=1").text)
        r = self.client.post("/ponuky/z-gmailu", data={"vlakno": "500"}, follow_redirects=False)
        url = r.headers["location"]
        self.assertEqual(self.client.post("/ponuky/z-gmailu", data={"vlakno": "500"}, follow_redirects=False).headers["location"], url)
        q = self.store.list("ponuky")[0]
        self.assertEqual((q["email"], q["customer"], q["gmail"]["messageId"]), ("zakaznik@example.org", "Fiktívny Zákazník", "<m12@example.org>"))
        self.assertIn("prosím ponuku na fiktívny diel A", self.client.get(url).text)
        form = {"number": "CP 9001", "email": "zakaznik@example.org", "status": "draft",
                "items-0-name": "Fiktívny diel A", "items-0-qty": "4", "items-0-unit": "ks", "items-0-unitPrice": "12,50"}
        self.client.post(url, data={**form, "akcia": "koncept"})
        draft = email.message_from_bytes(self.imap.appended[-1][2], policy=email.policy.default)
        self.assertEqual((draft["Subject"], draft["In-Reply-To"]), ("Re: Dopyt na fiktívny diel", "<m12@example.org>"))
        self.assertIn("50,00 €", draft.get_content())  # 4 × 12,50
        self.assertEqual(self.store.list("ponuky")[0]["status"], "gmail_draft")
        r = self.client.post(url, data={**form, "status": "accepted", "akcia": "objednavka"}, follow_redirects=False)
        o = self.store.list("objednavky")[0]
        self.assertEqual((r.headers["location"], o["number"], o["items"][0]["qty"]), (f"/objednavka/{o['id']}", "OBJ 9001", 4.0))

    def test_line_rows_add_remove_and_reject_bad_numbers(self):
        url = self.client.post("/ponuky/nova", follow_redirects=False).headers["location"]
        rows = {"items-0-name": "A", "items-1-name": "B", "items-2-name": "C"}
        self.client.post(url, data={**rows, "akcia": "odobrat-items-1"})
        self.assertEqual([i["name"] for i in self.store.list("ponuky")[0]["items"]], ["A", "C"])
        r = self.client.post(url, data={"items-0-name": "A", "items-0-qty": "dva", "akcia": "ulozit"})
        self.assertEqual(r.status_code, 422)
        self.assertIn("nie je číslo", r.text)

    def test_order_checks_stock_and_exports_valid_price_search_input(self):
        self.store.save("sklad", {"id": "s-1", "name": "Fiktívna tyč", "qty": 5.0, "unit": "ks"})
        self.store.save("dodavatelia", {"id": "fiktivny-a", "name": "Fiktívny A", "category": "X", "status": "used", "web": "https://www.example.com/sk"})
        self.store.save("dodavatelia", {"id": "bez-webu", "name": "Bez webu", "category": "X", "status": "used"})
        o = self.store.save("objednavky", {"id": "o-1", "status": "accepted", "items": [], "materials": [], "operations": []})
        mats = {"materials-0-name": "Fiktívna tyč", "materials-0-qty": "2", "materials-0-status": "verify",
                "materials-1-name": "Fiktívna rúra", "materials-1-qty": "1", "materials-1-status": "verify"}
        self.client.post(f"/objednavka/{o['id']}", data={**mats, "akcia": "sklad"})
        self.assertEqual([m["status"] for m in self.store.get("objednavky", "o-1")["materials"]], ["in_stock", "to_order"])
        r = self.client.post(f"/objednavka/{o['id']}", data={**mats, "materials-0-status": "in_stock", "materials-1-status": "to_order", "akcia": "ceny"})
        data = r.json()
        schema = json.loads((ROOT / "scripts" / "ai" / "cenovy_dopyt.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(list(Draft202012Validator(schema).iter_errors(data)), [])
        self.assertEqual(([i["text"] for i in data["items"]], [s["domain"] for s in data["suppliers"]]), (["Fiktívna rúra"], ["example.com"]))

    def test_material_prices_need_date_source_and_web_link_and_old_ones_are_flagged(self):
        """Otázky 27–29: cena za kg s dátumom a zdrojom; web = trieda W s odkazom; staršia ako lehota je označená."""
        zaklad = {"name": "Fiktívna oceľ X1 plech", "eurPerKg": "1,5", "supplier": "Fiktívny A", "sourceKind": "web"}
        r = self.client.post("/ceny/novy", data={**zaklad, "date": "2026-01-02"})
        self.assertEqual(r.status_code, 422)
        self.assertIn("odkaz", r.text)
        r = self.client.post("/ceny/novy", data={**zaklad, "date": "2026-01-02", "url": "https://example.com/x"}, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        cena = self.store.list("ceny")[0]
        self.assertEqual((cena["eurPerKg"], cena["source"], cena["date"]), (1.5, "W", "2026-01-02"))
        self.assertEqual(self.client.post("/ceny/novy", data={**zaklad, "sourceKind": "cennik"}).status_code, 422)  # bez dátumu
        self.assertEqual(len(self.store.errors("ceny", {"id": "c-x", "name": "x", "eurPerKg": 1, "date": "2026-01-01",
                                                         "supplier": "x", "sourceKind": "web", "source": "P", "url": "u"})) > 0, True)
        from datetime import date
        from scripts.web import prevadzka_ui as U
        with patch.dict(os.environ, {"EOS_CENA_PLATNOST_DNI": "60"}):
            self.assertTrue(U.price_is_old("2026-01-01", today=date(2026, 3, 3)))
            self.assertFalse(U.price_is_old("2026-01-01", today=date(2026, 3, 1)))
        self.assertIn("stará", self.client.get("/ceny").text)  # 2026-01-02 je dnes dávno staršia ako 60 dní

    def test_material_price_changes_follow_company_permission(self):
        """Otázka 28: kto smie meniť ceny materiálu, je nastavenie firmy (EOS_MATERIAL_PRICES); bez neho smie každý."""
        data = {"name": "Fiktívna oceľ", "eurPerKg": "2", "date": "2026-01-02", "supplier": "Fiktívny", "sourceKind": "cennik"}
        self.assertEqual(self.client.post("/ceny/novy", data=data, follow_redirects=False).status_code, 303)
        nakupca, iny = self.serve_client("nakupca@example.org"), self.serve_client("brother@example.org")
        with patch.dict(os.environ, {"EOS_MATERIAL_PRICES": "nakupca@example.org"}):
            self.assertEqual(iny.post("/ceny/novy", data=data).status_code, 403)
            self.assertEqual(iny.post(f"/ceny/{self.store.list('ceny')[0]['id']}", data={"akcia": "zmazat"}).status_code, 403)
            self.assertEqual(nakupca.post("/ceny/novy", data=data).status_code, 303)
        self.assertEqual(len(self.store.list("ceny")), 2)

    def test_records_pages_and_foreign_origin(self):
        r = self.client.post("/kb/novy", data={"title": "Fiktívne pravidlo", "category": "Iné", "source": "P", "content": "text"}, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertIn("Fiktívne pravidlo", self.client.get("/kb").text)
        r = self.client.post("/dodavatelia/novy", data={"name": "X", "category": "Y", "status": "used", "searchUrl": "https://example.com/s"})
        self.assertEqual(r.status_code, 422)  # vyhľadávanie bez {q}
        self.assertEqual(self.client.post("/sklad/novy", data={"name": "x"}, headers={"origin": "https://eos.fiktivna-siet.ts.net"},
                                          follow_redirects=False).status_code, 303)
        self.assertEqual(self.client.post("/sklad/novy", data={"name": "x"}, headers={"origin": "https://cudzia.example.net"}).status_code, 403)


if __name__ == "__main__":
    unittest.main()
