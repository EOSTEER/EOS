"""ADR-0034 krok 1 a 2, ADR-0035: vyťaženie výkresu, kontroly v kóde a výrezy.

Všetky výkresy, rozmery a zákazky sú fiktívne. Claude API nahrádza náhradný klient.
Výrezy potrebujú `.[pdf]` (pypdfium2, Pillow); bez nich sa ich test preskočí.
"""
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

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
        ]:
            with self.subTest(text=text):
                self.assertEqual(KO.precitaj_oznacenie(text), ocakavane)

    def test_item_checks(self):
        pripady = [
            (polozka(stockDimsOnView=[20, 30]), [("kota_sedi", "info")]),
            (polozka(stockDimsOnView=[25]), [("kota_nesedi", "question")]),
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
                  "references": [{"kind": "zle", "text": "x"}], "notes": ["Zvárať a5"]}],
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
        self.assertEqual(n["questions"], [{"text": "Chýba akosť pri poz. 2.", "itemId": "P2"}])
        self.assertTrue({("kota_sedi", "info"), ("akost_chyba", "error"), ("pocet_chyba", "question"),
                         ("istota_citania", "question")} <= set(kody(n["findings"])))
        req = json.dumps(klient.poziadavky[0], ensure_ascii=False)
        self.assertIn('"type": "document"', req)
        self.assertIn("Vyťaženie výkresu do formulára EOS", klient.poziadavky[0]["system"])
        self.assertNotIn("Ručná skúška", klient.poziadavky[0]["system"])
        self.assertNotIn("Tajný zákazník", req)                                  # názov zákazky do AI nejde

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
