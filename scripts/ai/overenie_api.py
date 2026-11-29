"""Skúška skutočného Claude API pred ostrou prevádzkou (chat ADR-0026/0027, ceny ADR-0024).

Príkazový riadok:
    python -m scripts.ai.overenie_api             # jedna krátka správa cez kód chatu EOS
    python -m scripts.ai.overenie_api --nastroje  # aj krok s nástrojmi EOS (číta iba repozitár)
    python -m scripts.ai.overenie_api --ceny      # aj hľadanie cien na fiktívnom príklade, 1 hľadanie

Kľúč a model berie rovnako ako služba: `ANTHROPIC_API_KEY` alebo systemd credential
`anthropic_key`, model z `EOS_CLAUDE_MODEL`. Kľúč nikdy nevypíše. Neposiela žiadne údaje
zákaziek: iba pevný skúšobný text a fiktívny príklad `priklad_vstup.json`.
Návratový kód 0 = všetko prešlo, 1 = niektorá skúška zlyhala, 2 = chýba nastavenie.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from scripts import audit

from . import chat_client

ROOT = Path(__file__).resolve().parents[2]
PROMPT = "Toto je skúška spojenia EOS. Odpovedz iba slovom OK."
TOOLS_PROMPT = "Skúška nástrojov EOS: nájdi v repozitári súbor ROADMAP.md a odpovedz iba jeho názvom."
EXAMPLE = Path(__file__).with_name("priklad_vstup.json")


def key_source() -> str:
    if os.getenv("ANTHROPIC_API_KEY"):
        return "premenná ANTHROPIC_API_KEY"
    if os.getenv("CREDENTIALS_DIRECTORY"):
        return "systemd credential anthropic_key"
    return "-"


def check_chat(key: str, model: str, prompt: str, tools=None) -> bool:
    usage, started = chat_client.new_usage(), time.monotonic()
    try:
        answer, _supplier, sources = chat_client.reply(key, model, [{"role": "user", "content": prompt}], tools, usage=usage)
    except ImportError:
        print("  ZLYHALO: chýba balík anthropic (pip install -e '.[ai]').")
        return False
    except chat_client.ChatError:
        print("  ZLYHALO: Claude nevrátil odpoveď. Pri chybe API je dôvod v riadku WARNING vyššie"
              " (typ chyby, status, request_id), inak bola odpoveď prázdna.")
        return False
    ms = int((time.monotonic() - started) * 1000)
    print(f"  OK za {ms} ms, požiadavky {usage['requests']}, tokeny vstup {usage['input_tokens']} / výstup {usage['output_tokens']}")
    print(f"  odpoveď: {answer[:80]!r}")
    if tools is not None:
        print(f"  prečítané zdroje: {', '.join(sources) or 'žiadne'}")
        if not sources:
            print("  ZLYHALO: Claude nepoužil nástroje EOS.")
            return False
    return True


def check_prices() -> bool:
    from . import hladanie_cien as H

    dopyt = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    model = os.environ.get("EOS_AI_MODEL", H.DEFAULT_MODEL)
    started = time.monotonic()
    try:
        navrh = H.search(dopyt, H._make_client(), model=model, max_searches=1, max_fetches=1)
    except H.SearchError as exc:
        print(f"  ZLYHALO: {exc}")
        return False
    except Exception as exc:  # chyba SDK alebo API: vypíš iba typ a status, nie obsah
        print(f"  ZLYHALO: {type(exc).__name__} status={getattr(exc, 'status_code', '-')}")
        return False
    ms = int((time.monotonic() - started) * 1000)
    stavy = sorted({item.get("priceStatus", "?") for item in navrh.get("items", [])})
    print(f"  OK za {ms} ms, model {model}, položky {len(navrh.get('items', []))}, stavy {', '.join(stavy) or '-'}")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m scripts.ai.overenie_api", description=__doc__.splitlines()[0])
    parser.add_argument("--nastroje", action="store_true", help="over aj krok s nástrojmi EOS na čítanie repozitára")
    parser.add_argument("--ceny", action="store_true", help="over aj hľadanie cien na fiktívnom príklade")
    args = parser.parse_args(argv)
    audit.configure()

    key, model = chat_client.settings()
    print(f"Kľúč: {key_source() if key else 'CHÝBA'} · model: {model or 'CHÝBA (EOS_CLAUDE_MODEL)'}")
    if not key or not model:
        print("Nastav kľúč a model podľa docs/manual/SERVER.md, časť „Odoslanie ponúk a Claude rozhovory“.")
        return 2

    results = []
    print("1. Chat bez nástrojov")
    results.append(check_chat(key, model, PROMPT))
    if args.nastroje:
        from .nastroje import Nastroje

        print("2. Chat s nástrojmi EOS")
        results.append(check_chat(key, model, TOOLS_PROMPT, Nastroje(ROOT)))
    if args.ceny:
        print("3. Hľadanie cien (fiktívny príklad)")
        results.append(check_prices())
    print("Výsledok: " + ("všetko prešlo" if all(results) else "niektorá skúška zlyhala"))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
