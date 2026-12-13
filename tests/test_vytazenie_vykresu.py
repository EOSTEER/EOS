"""ADR-0034 krok 1 a 2, ADR-0035: vyťaženie výkresu, kontroly v kóde a výrezy.

Všetky výkresy, rozmery a zákazky sú fiktívne. Claude API nahrádza náhradný klient.
Výrezy potrebujú `.[pdf]` (pypdfium2, Pillow); bez nich sa ich test preskočí.
"""
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import job_intake
from scripts.ai import vytazenie_vykresu as VV
from scripts.calc import kontroly as KO
from scripts.web.sklad import Sklad

try:
    import pypdfium2  # noqa: F401
    from PIL import Image

    from scripts.ai import vyrezy as VY
except ImportError:  # pragma: no cover - závisí od prostredia
    VY = None


def polozka(**k) -> dict:
    zaklad = {"id": "P1", "file": "vykresy/a.pdf", "page": 1, "sheet": 1, "assembly": "DIEL (7)", "position": "7",
              "quantity": 1, "quantityTotal": None, "kind": "stock", "name": None,
              "stock": {"designation": "PL 10x20x30", "shape": "plate", "dims": {"t": 10, "w": 20, "l": 30}},
              "grade": "X1", "stockDimsOnView": [], "finishedDims": [],
              "location": {"description": "rozpiska", "bbox": None}, "confidence": "high", "confidenceReason": None, "crop": None}
    zaklad.update(k)
    return zaklad


def navrh(items=None, drawings=None, mnozstvo=2) -> dict:
    return {"formatVersion": "0.1.0", "status": "draft", "createdAt": "2026-01-01T00:00:00Z", "model": "fiktivny",
            "apiCalls": 1, "jobRef": "JOB-2026-9001", "orderQuantity": {"value": mnozstvo, "source": "dopyt"},
            "drawings": drawings or [], "items": items if items is not None else [polozka()], "questions": [], "findings": []}


def kody(nalezy) -> list[tuple[str, str]]:
    return [(n["code"], n["severity"]) for n in nalezy]


class KontrolyTests(unittest.TestCase):
    def test_reads_stock_designations(self):
        for text, ocakavane in [
            ("PL 25x465x510", ("plate", {"t": 25, "w": 465, "l": 510})),
            ("TROBD 300x200x12,5-1000", ("rect_tube", {"a": 300, "b": 200, "t": 12.5, "l": 1000})),
            ("TRKR 76x16-43", ("round_tube", {"d": 76, "t": 16, "l": 43})),
            ("KR 50x209", ("round_bar", {"d": 50, "l": 209})),
            ("HEB 200", None),
            # normové značky prierezu (ČSN EN ISO 5261, otázka 17): plochá tyč ▬ b × h je šírka × hrúbka
            ("Ø 50 – 209", ("round_bar", {"d": 50, "l": 209})),
            ("Ø 60 × 5 – 2000", ("round_tube", {"d": 60, "t": 5, "l": 2000})),
            ("▬ 50 × 10 – 100", ("plate", {"w": 50, "t": 10, "l": 100})),
            ("▬ 120 × 80 × 6 – 500", ("rect_tube", {"a": 120, "b": 80, "t": 6, "l": 500})),
            ("□ 40 × 3 – 600", ("rect_tube", {"a": 40, "b": 40, "t": 3, "l": 600})),
            ("□ 40 – 600", None),
            ("⬡ 24 – 100", None),
        ]:
            with self.subTest(text=text):
                self.assertEqual(KO.precitaj_oznacenie(text), ocakavane)

    def test_item_checks(self):
        pripady = [
            (polozka(stockDimsOnView=[20, 30]), [("kota_sedi", "info")]),
            (polozka(stockDimsOnView=[25]), [("kota_mensia", "question")]),
            (polozka(stockDimsOnView=[35]), [("kota_nesedi", "question")]),
            (polozka(stock={"designation": "PL 10x20x30", "shape": "plate", "dims": {"t": 10, "w": 20, "l": 300}}),
             [("polotovar_nesedi", "error")]),
            (polozka(finishedDims=[28, 18]), [("pridavok", "info")]),
            (polozka(finishedDims=[31]), [("pridavok_zaporny", "error")]),
            (polozka(grade=None, quantity=None), [("pocet_chyba", "question"), ("akost_chyba", "error")]),
            (polozka(stock=None), [("polotovar_chyba", "error")]),
            (polozka(confidence="medium", confidenceReason="rozmazané"), [("istota_citania", "question")]),
            (polozka(stock={"designation": "HEB 200-500", "shape": "other", "dims": {}}), [("polotovar_neznamy", "question")]),
            (polozka(kind="purchased", stock=None, grade=None, name="Fiktívna matica"), []),
            (polozka(kind="purchased", stock=None, grade=None), [("nakup_bez_nazvu", "question")]),
        ]
        for it, ocakavane in pripady:
            with self.subTest(it=it["stock"], ocakavane=ocakavane):
                self.assertEqual(kody(KO.skontroluj_polozku(it)), ocakavane)

    def test_missing_sheets_cad_quantity_and_order(self):
        listy = [{"file": f"vykresy/l{n}.pdf", "page": 1, "drawingNumber": "F1", "sheet": n, "sheetsTotal": None,
                  "references": []} for n in (2, 4)]
        listy[0]["references"] = [{"kind": "cad", "text": "kóty z modelu"}]
        nalezy = KO.skontroluj(navrh(drawings=listy, mnozstvo=None), [{"category": "drawing"}])
        self.assertEqual([n["severity"] for n in nalezy], sorted((n["severity"] for n in nalezy), key=KO.PORADIE.get))
        self.assertTrue({("cad_chyba", "error"), ("mnozstvo_chyba", "error"), ("listy_chybaju", "error")} <= set(kody(nalezy)))
        self.assertIn("chýbajú 1, 3", next(n["text"] for n in nalezy if n["code"] == "listy_chybaju"))
        self.assertNotIn(("cad_chyba", "error"), kody(KO.skontroluj(navrh(drawings=listy), [{"category": "model"}])))

    def test_quantity_from_drawing_first_then_documents_then_by_hand(self):
        """Otázka 18: výkres má prednosť, rozpor s podkladmi je otázka, bez oboch zadá počet človek."""
        s_vykresom = polozka(quantityTotal=3)
        self.assertNotIn("mnozstvo_chyba", [n["code"] for n in KO.skontroluj(navrh([s_vykresom], mnozstvo=None), [])])
        self.assertIn(("mnozstvo_chyba", "error"), kody(KO.skontroluj(navrh([polozka()], mnozstvo=None), [])))
        rozpor = [n for n in KO.skontroluj(navrh([s_vykresom], mnozstvo=5), []) if n["code"] == "pocet_rozpor"]
        self.assertEqual([n["severity"] for n in rozpor], ["question"])
        self.assertIn("3 ks", rozpor[0]["text"])
        self.assertNotIn("pocet_rozpor", [n["code"] for n in KO.skontroluj(navrh([s_vykresom], mnozstvo=3), [])])
        from scripts.calc import navrh_kalkulacie as NK
        self.assertEqual((NK._pocet(polozka(quantity=2, quantityTotal=3), 5), NK._pocet(polozka(quantity=2), 5)), (6, 10))

    def test_time_factors_are_warnings_including_heat_treatment(self):
        """Otázka 21: skryté faktory času sú upozornenia; tepelné spracovanie z pečiatky aj bez AI."""
        d = {"file": "vykresy/a.pdf", "page": 1, "drawingNumber": None, "sheet": None, "sheetsTotal": None, "references": [],
             "heatTreatment": "kalené 58 HRC", "timeFactors": [{"kind": "deep_drilling", "text": "vŕtanie Ø6 hĺbka 120"}]}
        nalezy = [n for n in KO.skontroluj(navrh(drawings=[d]), []) if n["code"] == "cas_faktor"]
        self.assertEqual(len(nalezy), 2)
        self.assertTrue(all(n["severity"] == "question" for n in nalezy))
        self.assertIn("hlboké vŕtanie", nalezy[0]["text"])
        self.assertIn("tepelné spracovanie", nalezy[1]["text"])
        d["timeFactors"].append({"kind": "heat_treatment", "text": "kalené"})
        self.assertEqual(len([n for n in KO.skontroluj(navrh(drawings=[d]), []) if n["code"] == "cas_faktor"]), 2)

    def test_cross_sheet_counts(self):
        diel = polozka(id="P1", assembly="ÚCHYT (5)", quantityTotal=3)
        odkaz = polozka(id="P2", assembly="RÁM (9)", position="5", kind="subassembly", stock=None, quantity=2)
        self.assertEqual(kody(KO.skontroluj_pocty([diel, odkaz])), [("pocty_nesedia", "question")])
        diel["quantityTotal"] = 4
        self.assertEqual(kody(KO.skontroluj_pocty([diel, odkaz])), [("pocty_info", "info")])


class FiktivnyKlient:
    """Namiesto Claude API vráti pripravený vstup nástroja a zapamätá si požiadavky."""

    def __init__(self, vstup):
        self.vstup, self.poziadavky = vstup, []
        self.messages = self

    def create(self, **kw):
        self.poziadavky.append(kw)
        return {"stop_reason": "tool_use", "content": [{"type": "tool_use", "name": VV.RESULT_TOOL_NAME, "input": self.vstup}]}


VSTUP_AI = {
    "orderQuantity": {"value": 4, "source": "rohová pečiatka"},
    "drawings": [{"page": 1, "drawingNumber": "F1", "sheet": 1, "sheetsTotal": 1, "title": "KONZOLA (3)",
                  "references": [{"kind": "zle", "text": "x"}], "notes": ["Zvárať a5"],
                  "timeFactors": [{"kind": "roughness", "text": "Ra 0,8"}, {"kind": "zle", "text": "x"}]}],
    "items": [
        {"page": 1, "assembly": "KONZOLA (3)", "position": "1", "quantity": 2, "kind": "stock", "grade": "X1",
         "stock": {"designation": "PL 10x50x80", "shape": "plate", "dims": {"t": 10, "w": 50, "l": 80}},
         "stockDimsOnView": [50, 80], "location": {"description": "rozpiska poz 1", "bbox": [0.1, 0.1, 0.5, 0.3]},
         "confidence": "high"},
        {"page": 1, "position": "2", "quantity": -3, "kind": "stock", "grade": None,
         "stock": {"designation": "KR 20x40", "shape": "round_bar", "dims": {"d": 20, "l": 40}},
         "location": {"description": "rozpiska poz 2", "bbox": [0.9, 0.1, 0.2, 0.3]}, "confidence": "isto"},
        {"page": 1, "kind": "neviem", "confidence": "high"},
    ],
    "questions": [{"text": "Chýba akosť pri poz. 2.", "position": "2"}],
}


class VytazenieTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        job_intake.cmd_new("JOB-2026-9001", "Fiktívna zákazka Tajný zákazník", "test-suite", intake=self.intake)
        self.sklad = Sklad(self.intake)
        self.sklad.uloz_podklad("JOB-2026-9001", "vykresy", "konzola.pdf", self.pdf())
        # Tieto testy overujú čítanie bez zakrytia pečiatky (prechodné obdobie, ADR-0039 bod 6); zakrytie má ZakrytieTests.
        self.enterContext(patch.dict(os.environ, {"EOS_ZAKRYTIE_PECIATKY": "0"}))

    def tearDown(self):
        self._tmp.cleanup()

    def pdf(self) -> bytes:
        if VY is None:
            return b"%PDF-1.4 fiktivny vykres"
        out = io.BytesIO()
        Image.new("RGB", (400, 300), "white").save(out, "PDF")
        return out.getvalue()

    def povol_ai(self):
        m = self.intake / "JOB-2026-9001" / "manifest.json"
        data = json.loads(m.read_text(encoding="utf-8"))
        data["aiProcessingAllowed"] = True
        m.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_refuses_without_ai_permission(self):
        klient = FiktivnyKlient(VSTUP_AI)
        with self.assertRaises(VV.ChybaVytazenia):
            VV.vytaz(self.sklad, "JOB-2026-9001", klient, vyrezy=False)
        self.assertEqual(klient.poziadavky, [])

    def test_extracts_normalizes_checks_and_saves_draft(self):
        self.povol_ai()
        klient = FiktivnyKlient(VSTUP_AI)
        n = VV.vytaz(self.sklad, "JOB-2026-9001", klient, vyrezy=False,
                     now=lambda: datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(VV.chyby_vystupu(n), [])
        self.assertEqual(VV.nacitaj(self.sklad, "JOB-2026-9001"), n)
        self.assertEqual([i["id"] for i in n["items"]], ["P1", "P2"])          # neznámy druh vynechaný
        p2 = n["items"][1]
        self.assertEqual((p2["quantity"], p2["confidence"], p2["location"]["bbox"]), (None, "low", None))
        self.assertEqual(n["drawings"][0]["references"], [])                     # neznámy druh odkazu vynechaný
        self.assertEqual(n["drawings"][0]["timeFactors"], [{"kind": "roughness", "text": "Ra 0,8"}])  # otázka 21
        self.assertIn(("cas_faktor", "question"), kody(n["findings"]))
        self.assertEqual(n["questions"], [{"text": "Chýba akosť pri poz. 2.", "itemId": "P2"}])
        self.assertTrue({("kota_sedi", "info"), ("akost_chyba", "error"), ("pocet_chyba", "question"),
                         ("istota_citania", "question")} <= set(kody(n["findings"])))
        req = json.dumps(klient.poziadavky[0], ensure_ascii=False)
        self.assertIn('"type": "document"', req)
        self.assertIn("Vyťaženie výkresu do formulára EOS", klient.poziadavky[0]["system"])
        self.assertNotIn("Ručná skúška", klient.poziadavky[0]["system"])
        self.assertNotIn("Tajný zákazník", req)                                  # názov zákazky do AI nejde

    def test_no_forced_tool_choice_and_reminder_when_tool_is_not_called(self):
        """Niektoré modely nepodporujú tool_choice typu tool/any; nástroj sa nevynucuje, chýbajúci sa pripomenie."""
        self.povol_ai()

        class NajprvText(FiktivnyKlient):
            def create(self, **kw):
                self.poziadavky.append(kw)
                if len(self.poziadavky) == 1:
                    return {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Čítam výkres."}]}
                return {"stop_reason": "tool_use",
                        "content": [{"type": "tool_use", "name": VV.RESULT_TOOL_NAME, "input": self.vstup}]}

        klient = NajprvText(VSTUP_AI)
        n = VV.vytaz(self.sklad, "JOB-2026-9001", klient, vyrezy=False)
        self.assertEqual(n["apiCalls"], 2)
        self.assertTrue(all("tool_choice" not in kw for kw in klient.poziadavky))
        self.assertEqual(klient.poziadavky[1]["messages"][-1]["role"], "user")
        self.assertEqual(len(klient.poziadavky[0]["messages"]), 1)       # prvá požiadavka sa dodatočne nemenila

    @unittest.skipIf(VY is None, "výrezy potrebujú .[pdf] (pypdfium2, Pillow)")
    def test_crops_are_saved_to_job_files(self):
        self.povol_ai()
        n = VV.vytaz(self.sklad, "JOB-2026-9001", FiktivnyKlient(VSTUP_AI))
        cesta = n["items"][0]["crop"]
        self.assertTrue(cesta.startswith("ine/vyrez_konzola_s1_P1"))
        with Image.open(self.intake / "JOB-2026-9001" / cesta) as obr:
            self.assertLess(obr.size[0], 400)
        self.assertIsNone(n["items"][1]["crop"])                                 # bez platného obdĺžnika
        self.assertIn(cesta, [f["path"] for f in self.sklad.zakazka("JOB-2026-9001")["subory"]])


if __name__ == "__main__":
    unittest.main()


class NavrhKalkulacieTests(unittest.TestCase):
    """ADR-0034 krok 3: z vyťaženia návrh kalkulácie so vzorcom podľa tvaru (fiktívne hodnoty)."""

    def parametre(self):
        from scripts.calc import parametre as PR
        from tests.test_zdrojovy_vypocet import fiktivne_parametre
        p = fiktivne_parametre()   # vzorec „obsah“ = a · b · koef, koef = 2
        return PR.prirad(p, "plate", "obsah", {"a": "w", "b": "l"}, kto="robino")

    def test_mapping_must_match_formula_and_shape(self):
        from scripts.calc import parametre as PR
        p = self.parametre()
        for tvar, vzorec, vstupy in [("plate", "obsah", {"a": "w"}), ("plate", "nic", {"a": "w", "b": "l"}),
                                     ("round_bar", "obsah", {"a": "w", "b": "l"}), ("kocka", "obsah", {})]:
            with self.subTest(tvar=tvar, vzorec=vzorec), self.assertRaises(ValueError):
                PR.prirad(p, tvar, vzorec, vstupy, kto="robino")

    def test_rect_tube_follows_job_standard_and_is_estimate_until_verified(self):
        """Otázky 23–24: jakel za tepla predvolene, za studena podľa zákazky; bez overenia vzorca je hmotnosť odhad."""
        from scripts.calc import navrh_kalkulacie as NK
        from scripts.calc import parametre as PR
        p = PR.pridaj_vzorec(self.parametre(), id_="obsah2", nazov="Fiktívny obsah 2", vyraz="a * b * koef * 10", jednotka="kg",
                             vstupy={"a": "x", "b": "y"}, zdroj={"trieda": "N", "citacia": "Fiktívna"}, kto="robino")
        p = PR.prirad(p, "rect_tube", "obsah", {"a": "a", "b": "b"}, kto="robino")
        p = PR.prirad(p, "rect_tube_cold", "obsah2", {"a": "a", "b": "b"}, kto="robino")
        jakel = polozka(id="J1", quantity=1, stock={"designation": "TROBD 20x30x2-100", "shape": "rect_tube",
                                                    "dims": {"a": 20, "b": 30, "t": 2, "l": 100}})
        n = navrh(items=[jakel], mnozstvo=1)
        n["findings"] = KO.skontroluj(n, [])
        k, _ = NK.navrhni(None, n, p, job_ref="JOB-2026-9001", nazov="Fiktívna")
        r = k["material"][0]
        self.assertEqual((r["vypocet"]["vzorec"], r["kg"], r["navrh"]["kontrola"]), ("obsah", 20 * 30 * 2, "otazka"))
        self.assertIn("odhad", " ".join(r["navrh"]["nalezy"]))
        k, _ = NK.navrhni(dict(k, jakelNorma="EN 10219-2"), n, p, job_ref="JOB-2026-9001", nazov="Fiktívna")
        self.assertEqual((k["material"][0]["vypocet"]["vzorec"], k["material"][0]["kg"]), ("obsah2", 20 * 30 * 2 * 10))
        p = PR.nastav_overenie(p, "obsah2", "fiktívne overenie na 3 rozmeroch", kto="robino", dovod="test")
        k, _ = NK.navrhni(k, n, p, job_ref="JOB-2026-9001", nazov="Fiktívna")
        self.assertNotIn("odhad", " ".join(k["material"][0]["navrh"]["nalezy"]))
        self.assertEqual(k["material"][0]["navrh"]["kontrola"], "sedi")
        self.assertEqual(PR.chyby(p), [])

    def test_draft_rows_use_formula_checks_and_keep_confirmed(self):
        from scripts.calc import kalkulacia as K
        from scripts.calc import navrh_kalkulacie as NK
        n = navrh(items=[polozka(id="P1", quantity=2, quantityTotal=3, stockDimsOnView=[20, 30]),
                         polozka(id="P2", grade=None),
                         polozka(id="P3", stock={"designation": "KR 10x50", "shape": "round_bar", "dims": {"d": 10, "l": 50}}),
                         polozka(id="P4", kind="purchased", stock=None, grade=None, name="Fiktívna matica", quantity=4),
                         polozka(id="P5", kind="subassembly", stock=None, quantity=1)], mnozstvo=2)
        n["findings"] = KO.skontroluj(n, [])
        k, chyby = NK.navrhni(None, n, self.parametre(), job_ref="JOB-2026-9001", nazov="Fiktívna")
        self.assertEqual((chyby, K.chyby_formatu(k)), ([], []))
        m = {r["navrh"]["polozka"]: r for r in k["material"]}
        self.assertEqual(sorted(m), ["P1", "P2", "P3"])                 # podzostava nie je riadok
        self.assertEqual(m["P1"]["kg"], 20 * 30 * 2 * 6)               # a·b·koef × 2 ks × 3 zostavy z výkresu (prednosť pred množstvom 2, otázka 18)
        self.assertEqual(m["P1"]["navrh"]["kontrola"], "sedi")
        self.assertEqual(m["P2"]["navrh"]["kontrola"], "chyba")          # chýba akosť
        self.assertNotIn("vypocet", m["P3"])                             # tyč nemá priradený vzorec
        self.assertEqual(m["P3"]["navrh"]["kontrola"], "otazka")
        self.assertEqual([(r["nazov"].split(" · ")[-1], r["kusov"]) for r in k["nakup"]], [("Fiktívna matica", 8)])
        self.assertIn("sadzba_chyba", [u["kod"] for u in k["upozornenia"]])
        k, pocet = NK.potvrd_bez_nalezov(k)
        self.assertEqual(pocet, 2)                                       # P1 a matica
        k2, _ = NK.navrhni(k, n, self.parametre(), job_ref="JOB-2026-9001", nazov="Fiktívna")
        self.assertEqual(len(k2["material"]), 3)                         # potvrdený P1 ostal, návrhy sa nahradili
        self.assertEqual(NK.pocet_navrhov(k2), {"sedi": 0, "otazka": 1, "chyba": 1})

    def test_missing_cad_model_stops_proposal(self):
        """Otázka 20: výkres odkazuje na CAD model, ktorý v zákazke nie je → návrh sa nepohne, kalkulácia sa nemení."""
        from scripts.calc import navrh_kalkulacie as NK
        n = navrh(drawings=[{"file": "vykresy/a.pdf", "page": 1, "sheet": 1, "sheetsTotal": 1,
                             "references": [{"kind": "cad", "text": "kóty podľa 3D modelu"}]}])
        n["findings"] = KO.skontroluj(n, [])
        self.assertEqual([b["code"] for b in NK.blokery(n)], ["cad_chyba"])
        with self.assertRaises(NK.NavrhZastaveny):
            NK.navrhni(None, n, self.parametre(), job_ref="JOB-2026-9001", nazov="Fiktívna")
        n["findings"] = KO.skontroluj(n, [{"category": "model"}])
        self.assertEqual(NK.blokery(n), [])
        k, _ = NK.navrhni(None, n, self.parametre(), job_ref="JOB-2026-9001", nazov="Fiktívna")
        self.assertEqual(len(k["material"]), 1)


class AutomatickeVytazenieUiTests(unittest.TestCase):
    """Nahratie PDF do Výkresov spustí vyťaženie a návrh kalkulácie (synchrónne, náhradný klient)."""

    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"EOS_ZAKRYTIE_PECIATKY": "0"}))  # zakrytie overuje ZakrytieTests
        try:
            from fastapi.testclient import TestClient
            from scripts.web.app import create_app
        except ImportError:
            self.skipTest("UI závislosti nie sú nainštalované (pip install -e .[ui])")
        from scripts.calc import parametre as PR
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        PR.uloz(self.intake / "_eos" / "parametre.json", NavrhKalkulacieTests.parametre(self))
        self.klient = FiktivnyKlient(VSTUP_AI)
        app = create_app(Path(VV.ROOT), self.intake, self.intake / "spravy",
                         vytazenie_klient=lambda: self.klient, vytazenie_synchronne=True)
        self.client = TestClient(app)

    def tearDown(self):
        self._tmp.cleanup()

    def test_new_job_has_ai_upload_extracts_and_rows_can_be_confirmed(self):
        r = self.client.post("/nova", data={"nazov": "Fiktívna", "kto": "test", "priecinok": "vykresy"},
                             files=[("subory", ("konzola.pdf", b"%PDF-1.4 fiktivny", "application/pdf"))],
                             follow_redirects=False)
        job = r.headers["location"].rsplit("/", 1)[-1]
        self.assertTrue(Sklad(self.intake).zakazka(job)["aiPovolene"])
        self.assertEqual(len(self.klient.poziadavky), 1)
        stranka = self.client.get(f"/zakazka/{job}").text
        self.assertIn("Návrh pripravený", stranka)
        self.assertIn("návrh AI", stranka)
        self.assertIn('class="alerts vf-zoznam"', stranka)  # nálezy sú za filtrom chyby / upozornenia / otázky AI
        self.assertIn('class="vf-seg"', stranka)
        self.assertEqual(stranka.count('class="vf-radio"'), 4)
        self.assertEqual(stranka.count(" checked>"), 1)
        kalk = json.loads((self.intake / "_eos" / "kalkulacie" / f"{job}.json").read_text(encoding="utf-8"))
        self.assertEqual(kalk["mnozstvo"], 4)                            # z pečiatky
        self.assertEqual(kalk["material"][0]["kg"], 50 * 80 * 2 * 2 * 4)  # w·l·koef × 2 ks × 4 ks zákazky
        self.client.post(f"/zakazka/{job}/navrh/potvrdit")
        kalk = json.loads((self.intake / "_eos" / "kalkulacie" / f"{job}.json").read_text(encoding="utf-8"))
        self.assertTrue(kalk["material"][0]["navrh"]["potvrdene"])
        self.client.post(f"/zakazka/{job}/podklady", data={"priecinok": "dopyt"},
                         files=[("subory", ("dopyt.txt", b"text", "text/plain"))])
        self.assertEqual(len(self.klient.poziadavky), 1)                 # iný podklad než výkres nespúšťa AI
        self.client.post(f"/zakazka/{job}/ai")
        self.assertFalse(Sklad(self.intake).zakazka(job)["aiPovolene"])
        self.assertEqual(self.client.post(f"/zakazka/{job}/vytazenie").status_code, 409)

    def test_missing_cad_model_waits_and_model_upload_finishes_without_ai(self):
        """Otázka 20: chýba CAD model → stav „zastavené“, kalkulácia bez návrhu; po nahratí modelu sa návrh
        dokončí bez nového volania AI."""
        self.klient.vstup = json.loads(json.dumps(VSTUP_AI))
        self.klient.vstup["drawings"][0]["references"] = [{"kind": "cad", "text": "chýbajúce kóty z modelu"}]
        r = self.client.post("/nova", data={"nazov": "CAD", "kto": "test", "priecinok": "vykresy"},
                             files=[("subory", ("a.pdf", b"%PDF-1.4 cad", "application/pdf"))], follow_redirects=False)
        job = r.headers["location"].rsplit("/", 1)[-1]
        self.assertIn("Návrh zastavený: chýba CAD model", self.client.get(f"/zakazka/{job}").text)
        self.assertIsNone(Sklad(self.intake).nacitaj_kalkulaciu(job))
        self.client.post(f"/zakazka/{job}/podklady", data={"priecinok": "modely"},
                         files=[("subory", ("a.step", b"ISO-10303-21; fiktivny", "application/octet-stream"))])
        self.assertEqual(len(self.klient.poziadavky), 1)                 # kontroly znova, AI nie
        self.assertIn("Návrh pripravený", self.client.get(f"/zakazka/{job}").text)
        self.assertEqual(len(Sklad(self.intake).nacitaj_kalkulaciu(job)["material"]), 2)

    def test_restricted_job_turns_ai_off_and_needs_explicit_consent(self):
        """Otázka 13: zákazku s najvyššou dôvernosťou smie Claude čítať iba s výslovným povolením pri nej."""
        sklad = Sklad(self.intake, ai_predvolene=True)
        job = sklad.nova_zakazka("Dôverná", "test")
        self.assertTrue(sklad.zakazka(job)["aiPovolene"])
        self.assertEqual(self.client.post(f"/zakazka/{job}/doveronost", data={"hodnota": "tajne"}).status_code, 422)
        self.client.post(f"/zakazka/{job}/doveronost", data={"hodnota": "restricted"})
        z = sklad.zakazka(job)
        self.assertEqual((z["doveronost"], z["aiPovolene"]), ("restricted", False))   # prechod na restricted AI vypne
        stranka = self.client.get(f"/zakazka/{job}").text
        self.assertIn("Výslovne povoľujem AI", stranka)
        self.assertEqual(self.client.post(f"/zakazka/{job}/ai").status_code, 409)       # bez povolenia sa nezapne
        self.assertFalse(sklad.zakazka(job)["aiPovolene"])
        self.client.post(f"/zakazka/{job}/ai", data={"povolenie": "ano"})
        self.assertTrue(sklad.zakazka(job)["aiPovolene"])
        self.client.post(f"/zakazka/{job}/ai")                                         # vypnúť sa dá vždy
        self.assertFalse(sklad.zakazka(job)["aiPovolene"])
        self.client.post(f"/zakazka/{job}/doveronost", data={"hodnota": "internal"})
        self.client.post(f"/zakazka/{job}/ai")
        self.assertTrue(sklad.zakazka(job)["aiPovolene"])

    def test_progress_is_reported_and_shown_while_running(self):
        kroky = []
        sklad = Sklad(self.intake, ai_predvolene=True)
        job = sklad.nova_zakazka("Priebeh", "test")
        sklad.uloz_podklad(job, "vykresy", "a.pdf", b"%PDF-1.4 a")
        sklad.uloz_podklad(job, "vykresy", "b.pdf", b"%PDF-1.4 b")
        VV.vytaz(sklad, job, FiktivnyKlient(VSTUP_AI), vyrezy=False, priebeh=lambda *a: kroky.append(a))
        self.assertEqual([(h, c) for h, c, _ in kroky], [(0, 3), (1, 3), (2, 3)])
        self.assertIn("výkres 2 z 2", kroky[1][2])
        stav = self.intake / "_eos" / "vytazenia" / f"{job}.stav.json"
        stav.write_text(json.dumps({"stav": "bezi", "cas": "2026-01-01T00:00:10Z", "text": "AI číta výkres 2 z 2: b.pdf",
                                    "hotovo": 1, "celkom": 4, "zaciatok": "2026-01-01T00:00:00Z"}), encoding="utf-8")
        r = self.client.get(f"/zakazka/{job}/vytazenie/stav")
        self.assertIn('role="progressbar"', r.text)
        self.assertIn('aria-valuenow="25"', r.text)
        self.assertIn("krok 2 z 4", r.text)
        self.assertIn('hx-trigger="every 3s"', r.text)

    def test_missing_key_is_reported_not_raised(self):
        from scripts.web import vytazenie_ui
        def bez_kluca():
            raise RuntimeError("Chýba API kľúč pre Claude.")
        from fastapi.testclient import TestClient
        from scripts.web.app import create_app
        client = TestClient(create_app(Path(VV.ROOT), self.intake, self.intake / "spravy",
                                       vytazenie_klient=bez_kluca, vytazenie_synchronne=True))
        r = client.post("/nova", data={"nazov": "Bez kľúča", "kto": "test", "priecinok": "vykresy"},
                        files=[("subory", ("a.pdf", b"%PDF-1.4", "application/pdf"))])
        self.assertIn("Vyťaženie zlyhalo", r.text)
        self.assertIn("Chýba API kľúč", r.text)
        self.assertIn("bezi", vytazenie_ui.STAVY)
