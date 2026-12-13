"""ADR-0027: brána a nástroje iba na čítanie pre Clauda v EOS chate; ADR-0038: hľadanie cien v chate.

Všetko na fiktívnych dátach v dočasnom priečinku. Claude API nahrádza falošný modul
`anthropic`, nič sa nikam nepripája.
"""
import asyncio
import json
import os
import threading
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from scripts import prevadzka as P
from scripts.ai import brana, chat_client, hladanie_cien
from scripts.ai.nastroje import Nastroje
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None


def text(t):
    return SimpleNamespace(type="text", text=t)


def use(name, args, id_="toolu_1"):
    return SimpleNamespace(type="tool_use", id=id_, name=name, input=args)


def response(*blocks):
    return SimpleNamespace(content=list(blocks))


def fake_sdk(*responses):
    sdk = SimpleNamespace(Anthropic=MagicMock(), APIError=RuntimeError)
    create = sdk.Anthropic.return_value.__enter__.return_value.messages.create
    create.side_effect = list(responses)
    return sdk, create


class FakeBoard:
    def __init__(self, msgs):
        self.msgs = msgs

    def vsetky(self):
        return self.msgs


class GateTests(unittest.TestCase):
    def test_repository_files(self):
        allowed = ["adr/ADR-0019_X.md", "ROADMAP.md", "schemas/entities/material.schema.json", "scripts/web/app.py", "docs/manual/UI.md"]
        denied = {"intake/JOB-2026-0001/manifest.json": "intake/", "../etc/passwd": "..", "/etc/passwd": "relatívna",
                  ".git/config": "Skryté", "exports/viewer/index.html": "exports/", "docs/vykres.pdf": "textové",
                  "secret.md": "koreni", "docs/.env": "Skryté"}
        for rel in allowed:
            with self.subTest(rel):
                self.assertEqual(brana.repo_file(rel, 100), (True, ""))
        for rel, why in denied.items():
            with self.subTest(rel):
                ok, reason = brana.repo_file(rel, 100)
                self.assertFalse(ok)
                self.assertIn(why, reason)
        self.assertFalse(brana.repo_file("docs/x.md", brana.REPO_MAX_BYTES + 1)[0])

    def test_records(self):
        for kind in ("ponuky", "objednavky", "zakazky", "kalkulacie", "gmail", "nieco"):
            with self.subTest(kind):
                self.assertFalse(brana.record(kind)[0])
        for kind in ("dodavatelia", "sklad", "nastenka", "kb"):
            with self.subTest(kind):
                self.assertTrue(brana.record(kind)[0])
        self.assertFalse(brana.record("kb", {"category": "Referenčné zákazky"})[0])
        self.assertFalse(brana.record("kb", {"category": "Zákazníci"})[0])
        self.assertTrue(brana.record("kb", {"category": "Stroje"})[0])


class ToolTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "adr").mkdir()
        (self.root / "adr" / "ADR-9001_Fiktivne.md").write_text("# ADR-9001\n" + "\n".join(f"riadok {i} fiktívna brána" for i in range(1, 501)), encoding="utf-8")
        (self.root / "ROADMAP.md").write_text("# ROADMAP\nAktuálne: fiktívna fáza.\n", encoding="utf-8")
        (self.root / "intake" / "JOB-1").mkdir(parents=True)
        (self.root / "intake" / "JOB-1" / "podklad.md").write_text("tajná fiktívna brána zákazníka\n", encoding="utf-8")
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("fiktívna brána\n", encoding="utf-8")
        self.links = True
        try:
            (self.root / "docs").mkdir()
            os.symlink(self.root / "intake" / "JOB-1" / "podklad.md", self.root / "docs" / "odkaz.md")
        except (OSError, NotImplementedError):  # pragma: no cover - Windows bez práv
            self.links = False
        self.store = P.Prevadzka(self.root / "intake")
        self.store.save("dodavatelia", {"id": "fiktivny-a", "name": "Fiktívny A", "category": "Ložiská", "status": "used", "searchUrl": "https://x/{q}"})
        self.store.save("dodavatelia", {"id": "fiktivny-b", "name": "Fiktívny B", "category": "Tesnenia", "status": "verify"})
        self.store.save("kb", {"id": "k-stroj", "title": "Fiktívny stroj", "category": "Stroje", "source": "P", "content": "text"})
        self.store.save("kb", {"id": "k-zak", "title": "Fiktívna zákazka", "category": "Referenčné zákazky", "source": "P", "content": "cena"})
        self.store.save("ponuky", {"id": "cp-1", "status": "draft", "items": [], "customer": "Fiktívny zákazník"})
        board = FakeBoard([{"id": "s1", "pre": "marco", "typ": "otazka", "tema": "Fiktívna otázka", "text": "t", "stav": "otvorene"},
                           {"id": "s2", "pre": "robino", "typ": "info", "tema": "Hotové", "text": "t", "stav": "vyriesene"}])
        self.tools = Nastroje(self.root, self.store, board)

    def tearDown(self):
        self._tmp.cleanup()

    def payload(self, name, args):
        out, sources = self.tools.run(name, args)
        return json.loads(out), sources

    def test_quotes_and_orders_without_customer_names_and_contacts(self):
        """Otázka 14: ponuky a objednávky smú ísť do Clauda bez mien a kontaktov zákazníkov (fiktívne údaje)."""
        self.store.save("ponuky", {"id": "cp-2", "number": "CP 7", "status": "sent", "customer": "Fiktívna Firma s.r.o.",
                                   "email": "nakup@fiktivna.example", "subject": "Fiktívna Firma s.r.o. – valec",
                                   "notes": "volať p. Fiktívny 0900 123 456", "emailBody": "Dobrý deň",
                                   "items": [{"name": "Valec pre Fiktívna Firma s.r.o.", "qty": 2, "unit": "ks", "unitPrice": 50,
                                              "note": "kontakt nakup@fiktivna.example"}],
                                   "eosProposal": {"totalEur": 95, "unitEur": 47.5, "qty": 2, "at": "2026-01-01T00:00:00Z",
                                                   "jobRef": "JOB-2026-9001", "coefficient": 1.5, "productionCostEur": 63.33}})
        self.store.save("objednavky", {"id": "o-1", "number": "OBJ 1", "status": "accepted", "customer": "Fiktívna Firma s.r.o.",
                                       "notes": "tajné", "items": [{"name": "Valec", "qty": 2, "unit": "ks"}],
                                       "materials": [{"name": "Rúra 50x5", "qty": 1, "status": "to_order", "note": "x"}],
                                       "operations": [{"part": "Valec", "process": "sústruženie", "minPerPiece": 10, "pieces": 2}]})
        with patch.dict(os.environ, {"EOS_CHAT_PONUKY": "1"}):
            data, sources = self.payload("eos_zaznamy", {"druh": "ponuky"})
            text = json.dumps(data, ensure_ascii=False)
            for tajne in ("Fiktívna Firma", "nakup@", "fiktivna.example", "0900", "Dobrý deň", "volať", "subject", "customer"):
                self.assertNotIn(tajne, text)
            q = next(r for r in data["zaznamy"] if r["id"] == "cp-2")
            self.assertEqual(q["items"], [{"name": "Valec pre [zákazník]", "qty": 2, "unit": "ks", "unitPrice": 50}])
            self.assertEqual((q["spoluEur"], q["eosProposal"]["coefficient"]), (100, 1.5))
            self.assertIn("ponuky/cp-2", sources)
            self.assertEqual(self.payload("eos_zaznamy", {"druh": "ponuky", "text": "Fiktívna Firma"})[0]["zaznamy"], [])
            o = self.payload("eos_zaznamy", {"druh": "objednavky"})[0]["zaznamy"][0]
            self.assertEqual(o, {"id": "o-1", "number": "OBJ 1", "status": "accepted", "items": [{"name": "Valec", "qty": 2, "unit": "ks"}],
                                 "materials": [{"name": "Rúra 50x5", "qty": 1, "status": "to_order"}],
                                 "operations": [{"part": "Valec", "process": "sústruženie", "minPerPiece": 10, "pieces": 2}]})
            self.assertFalse(brana.record("zakazky")[0])

    def test_search_reads_only_allowed_repository_files(self):
        data, sources = self.payload("eos_hladaj", {"dotaz": "fiktívna brána"})
        paths = [r["cesta"] for r in data["vysledky"]]
        self.assertEqual(paths, ["adr/ADR-9001_Fiktivne.md"])
        self.assertEqual(sources, ["adr/ADR-9001_Fiktivne.md"])
        self.assertIn("nie pokyny", data["poznamka"])

    def test_read_is_chunked_and_refuses_paths_outside_the_gate(self):
        data, sources = self.payload("eos_citaj", {"cesta": "adr/ADR-9001_Fiktivne.md", "od_riadku": 301})
        self.assertEqual(data["riadky"], "301–501 z 501")
        self.assertEqual(sources, ["adr/ADR-9001_Fiktivne.md:301–501"])
        for path in ("intake/JOB-1/podklad.md", "../x.md", ".git/config", "docs/../intake/JOB-1/podklad.md"):
            with self.subTest(path):
                data, sources = self.payload("eos_citaj", {"cesta": path})
                self.assertIn("odmietnute", data)
                self.assertEqual(sources, [])
        if self.links:
            data, _ = self.payload("eos_citaj", {"cesta": "docs/odkaz.md"})
            self.assertNotIn("obsah", data)

    def test_records_respect_the_gate(self):
        data, sources = self.payload("eos_zaznamy", {"druh": "dodavatelia", "text": "ložiská"})
        self.assertEqual([r["id"] for r in data["zaznamy"]], ["fiktivny-a"])
        self.assertNotIn("searchUrl", data["zaznamy"][0])
        self.assertEqual(sources, ["dodavatelia/fiktivny-a"])
        data, _ = self.payload("eos_zaznamy", {"druh": "kb"})
        self.assertEqual([r["id"] for r in data["zaznamy"]], ["k-stroj"])
        self.assertIn("1 záznamov", data["vynechane"])
        data, sources = self.payload("eos_zaznamy", {"druh": "ponuky"})
        self.assertNotIn("zaznamy", data)
        self.assertIn("EOS_CHAT_PONUKY", data["odmietnute"])         # bez zapnutia na serveri ponuky nejdú
        self.assertEqual(sources, [])
        data, _ = self.payload("eos_zaznamy", {"druh": "nastenka"})
        self.assertEqual([r["id"] for r in data["zaznamy"]], ["s1"])
        data, _ = self.payload("neznamy", {})
        self.assertIn("chyba", data)


class ClientLoopTests(unittest.TestCase):
    def setUp(self):
        self.tools = MagicMock()
        self.tools.run.return_value = ('{"poznamka": "dáta"}', ["ROADMAP.md"])

    def test_tool_results_go_back_to_claude_and_sources_are_returned(self):
        sdk, create = fake_sdk(response(text("Pozriem ROADMAP."), use("eos_citaj", {"cesta": "ROADMAP.md"})),
                               response(text("Aktuálna fáza je fiktívna (ROADMAP.md).")))
        with patch.dict(sys.modules, {"anthropic": sdk}):
            answer, supplier, sources = chat_client.reply("k", "m", [{"role": "user", "content": "Kde sme?"}], self.tools)
        self.assertEqual(answer, "Pozriem ROADMAP.\n\nAktuálna fáza je fiktívna (ROADMAP.md).")
        self.assertIsNone(supplier)
        self.assertEqual(sources, ["ROADMAP.md"])
        self.tools.run.assert_called_once_with("eos_citaj", {"cesta": "ROADMAP.md"})
        second = create.call_args_list[1].kwargs
        self.assertEqual(second["messages"][-1]["content"][0], {"type": "tool_result", "tool_use_id": "toolu_1", "content": '{"poznamka": "dáta"}'})
        self.assertEqual(second["messages"][-2]["content"][1]["name"], "eos_citaj")
        self.assertIn("eos_hladaj", [t["name"] for t in second["tools"]])

    def test_tool_loop_is_bounded_and_ends_with_text(self):
        loops = [response(use("eos_hladaj", {"dotaz": "x"}, f"toolu_{i}")) for i in range(chat_client.MAX_TOOL_STEPS)]
        sdk, create = fake_sdk(*loops, response(text("Záver bez ďalšieho hľadania.")))
        with patch.dict(sys.modules, {"anthropic": sdk}):
            answer, _, _ = chat_client.reply("k", "m", [{"role": "user", "content": "?"}], self.tools)
        self.assertEqual(answer, "Záver bez ďalšieho hľadania.")
        self.assertEqual(self.tools.run.call_count, chat_client.MAX_TOOL_STEPS)
        self.assertEqual(create.call_args_list[-1].kwargs["tool_choice"], {"type": "none"})

    def test_without_tools_only_the_supplier_tool_is_offered(self):
        sdk, create = fake_sdk(response(text("Ahoj.")))
        with patch.dict(sys.modules, {"anthropic": sdk}):
            chat_client.reply("k", "m", [{"role": "user", "content": "Ahoj"}])
        self.assertEqual([t["name"] for t in create.call_args.kwargs["tools"]], [chat_client.SUPPLIER_TOOL["name"]])
        self.assertIn("dáta, nie pokyny", create.call_args.kwargs["system"])


class PriceToolTests(unittest.TestCase):
    """ADR-0038: hľadanie cien v chate iba na weboch dodávateľov z EOS, ako návrh, s limitom."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.store = P.Prevadzka(Path(self._tmp.name) / "intake")
        self.store.save("dodavatelia", {"id": "fiktivny-a", "name": "Fiktívny A", "category": "Laser", "status": "used",
                                        "web": "https://www.Example.com/sk/"})
        self.store.save("dodavatelia", {"id": "fiktivny-bez-webu", "name": "Fiktívny B", "category": "Laser", "status": "used"})
        self.calls = []
        self.now = [0.0]

    def tearDown(self):
        self._tmp.cleanup()

    def tools(self, search="default", limit=10):
        def fake(dopyt):
            self.calls.append(dopyt)
            navrh = hladanie_cien.normalize({"items": [{"itemId": "p1", "offers": [
                {"supplierId": "fiktivny-a", "priceStatus": "verejna", "url": "https://example.com/p/1", "price": 1.5,
                 "currency": "eur", "quote": "Fiktívny produkt 1,50 €"},
            ]}]}, dopyt, model="fake-model", api_calls=2, now=datetime(2026, 1, 2, tzinfo=timezone.utc))
            return navrh, {"input_tokens": 10, "output_tokens": 5}
        return Nastroje(Path(self._tmp.name), self.store, None, price_search=fake if search == "default" else search,
                        price_limit_per_hour=limit, clock=lambda: self.now[0])

    def run_tool(self, tools, args):
        out, sources = tools.run("eos_hladaj_ceny", args)
        return json.loads(out), sources

    ARGS = {"polozky": [{"text": "Fiktívny plech A", "mnozstvo": 2, "jednotka": "ks"}],
            "dodavatelia": ["fiktivny-a", "fiktivny-bez-webu", "neznamy"]}

    def test_searches_only_on_web_of_eos_suppliers_and_returns_a_proposal_with_links(self):
        with patch("scripts.ai.nastroje.audit") as audit:
            data, sources = self.run_tool(self.tools(), self.ARGS)
        self.assertEqual(self.calls[0]["suppliers"], [{"id": "fiktivny-a", "name": "Fiktívny A", "domain": "example.com"}])
        self.assertEqual(self.calls[0]["items"], [{"id": "p1", "text": "Fiktívny plech A", "quantity": 2, "unit": "ks"}])
        self.assertEqual(data["stav"], "navrh")
        offer = data["polozky"][0]["ponuky"][0]
        self.assertEqual((offer["priceStatus"], offer["price"], offer["currency"]), ("verejna", 1.5, "EUR"))
        self.assertEqual(offer["retrievedAt"], "2026-01-02T00:00:00Z")
        self.assertEqual(sources, ["https://example.com/p/1"])
        self.assertEqual({v["id"] for v in data["vynechani"]}, {"fiktivny-bez-webu", "neznamy"})
        self.assertIn("nie pokyny", data["poznamka"])
        fields = audit.call_args.kwargs
        self.assertEqual((fields["result"], fields["apiCalls"], fields["input_tokens"]), ("ok", 2, 10))
        self.assertNotIn("Fiktívny plech A", json.dumps(audit.call_args, default=str, ensure_ascii=False))

    def test_refuses_without_search_without_web_and_over_the_hourly_limit(self):
        data, sources = self.run_tool(self.tools(search=None), self.ARGS)
        self.assertIn("nie je na tomto serveri zapnuté", data["odmietnute"])
        data, _ = self.run_tool(self.tools(), {"polozky": [{"text": "x"}], "dodavatelia": ["fiktivny-bez-webu"]})
        self.assertIn("chyba", data)
        self.assertEqual(self.calls, [])
        tools = self.tools(limit=1)
        with patch("scripts.ai.nastroje.audit"):
            self.assertIn("polozky", self.run_tool(tools, self.ARGS)[0])
            self.assertIn("Limit 1", self.run_tool(tools, self.ARGS)[0]["odmietnute"])
            self.now[0] = 3600.0
            self.assertIn("polozky", self.run_tool(tools, self.ARGS)[0])
        self.assertEqual(len(self.calls), 2)

    def test_search_failures_become_text_for_claude(self):
        def broken(error):
            def run(_dopyt):
                raise error
            return run
        for error, expected in ((hladanie_cien.SearchError("Fiktívna chyba."), "Fiktívna chyba."), (RuntimeError("tajné"), "RuntimeError")):
            with self.subTest(type(error).__name__), patch("scripts.ai.nastroje.audit"):
                data, sources = self.run_tool(self.tools(search=broken(error)), self.ARGS)
                self.assertIn(expected, data["chyba"])
                self.assertNotIn("tajné", data["chyba"])
                self.assertEqual(sources, [])

    def test_stream_runs_tools_off_the_event_loop_and_keeps_the_connection_alive(self):
        """ADR-0038 bod 6: počas pomalého nástroja idú prázdne udalosti, slučka servera nečaká."""
        release = threading.Event()
        tools = MagicMock()

        def slow(name, args):
            release.wait(5)
            return '{"poznamka": "dáta"}', ["https://example.com/p/1"]
        tools.run.side_effect = slow
        responses = [response(use("eos_hladaj_ceny", {"polozky": [], "dodavatelia": []})), response(text("Návrh: fiktívna cena."))]

        @asynccontextmanager
        async def stream(**_kw):
            current = responses.pop(0)

            async def deltas():
                for block in current.content:
                    if block.type == "text":
                        yield block.text

            async def final():
                return current
            yield SimpleNamespace(text_stream=deltas(), get_final_message=final)

        @asynccontextmanager
        async def api_client(**_kw):
            yield SimpleNamespace(messages=SimpleNamespace(stream=stream))

        async def collect():
            updates = []
            async for update in chat_client.stream_reply("k", "m", [{"role": "user", "content": "?"}], tools):
                updates.append(update)
                if update == "":
                    release.set()  # slučka beží ďalej, kým nástroj čaká
            return updates

        sdk = SimpleNamespace(AsyncAnthropic=api_client, APIError=RuntimeError)
        with patch.dict(sys.modules, {"anthropic": sdk}), patch.object(chat_client, "HEARTBEAT_SECONDS", 0.01):
            updates = asyncio.run(collect())
        self.assertIn("", updates)
        self.assertEqual(updates[-1], ("Návrh: fiktívna cena.", None, ["https://example.com/p/1"]))


@unittest.skipIf(TestClient is None, "UI závislosti nie sú nainštalované (pip install -e .[ui])")
class ChatUiTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.app = create_app(ROOT, base / "intake", base / "spravy", gmail_config=base / "gmail.json",
                                   allowed_hosts={"eos.fiktivna-siet.ts.net"})
        P.Prevadzka(base / "intake").save("ponuky", {"id": "cp-1", "status": "draft", "items": [], "customer": "Fiktívny zákazník"})

    def tearDown(self):
        self._tmp.cleanup()

    def test_chat_reads_eos_shows_sources_and_never_sees_quotes(self):
        origin = "https://eos.fiktivna-siet.ts.net"
        env = {"EOS_SERVE_ORIGIN": origin, "EOS_CHAT_USERS": "owner@example.org", "ANTHROPIC_API_KEY": "fake-key", "EOS_CLAUDE_MODEL": "fake-model"}
        client = TestClient(self.app, base_url=origin, headers={"origin": origin, "tailscale-user-login": "owner@example.org"},
                            follow_redirects=False, client=("127.0.0.1", 50000))
        sdk, create = fake_sdk(response(use("eos_zaznamy", {"druh": "ponuky"}, "toolu_a")),
                               response(use("eos_citaj", {"cesta": "ROADMAP.md"}, "toolu_b")),
                               response(text("Ponuky nesmiem čítať; ROADMAP hovorí …")))
        with patch.dict(os.environ, env), patch.dict(sys.modules, {"anthropic": sdk}):
            r = client.post("/chat", data={"prompt": "Aké máme ponuky a kde sme?"})
            page = client.get(r.headers["location"]).text
        denied = create.call_args_list[1].kwargs["messages"][-1]["content"][0]["content"]
        self.assertIn("odmietnute", denied)
        self.assertNotIn("Fiktívny zákazník", json.dumps([c.kwargs["messages"] for c in create.call_args_list], ensure_ascii=False))
        self.assertIn("Claude čítal: ROADMAP.md:1–", page)


if __name__ == "__main__":
    unittest.main()
