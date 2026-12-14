"""ADR-0037: diely laseru na zákazke – revízie, stavy, ručné zmeny, schválenie, balík, dodávatelia, AI, skutočné časy.

Geometria, sadzby, dodávatelia aj odpovede AI sú fiktívne. Testy UI potrebujú voliteľné závislosti `ui`.
"""
import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from scripts import job_intake
from scripts.calc import dxf as D
from scripts.calc import laser_package as PK
from scripts.calc import laser_parts as LP
from tests.test_laser import FICTIONAL, PART, circle, dxf, fictional_rates, value
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None

JOB = "JOB-2026-9001"


def info(text: str, name: str = "diel.dxf") -> dict:
    return {"path": f"vykresy/{name}", "name": name, "sha256": hashlib.sha256(text.encode()).hexdigest()}


def complete(job: dict, part_id: str, classification: str = "flat") -> None:
    for key, raw in (("classification", classification), ("material", "fikt-a"), ("thicknessMm", "2"), ("quantity", "10")):
        LP.set_value(job, part_id, key, raw, "", "test")


def extraction(number: str = "D-100") -> dict:
    """Fiktívne vyťaženie výkresu vo formáte ADR-0034 (iba polia, ktoré laser číta)."""
    return {"model": "fiktivny-model", "questions": [{"text": "Akosť nie je čitateľná.", "itemId": "I-1"}],
            "drawings": [{"file": "vykresy/D-100.pdf", "sha256": "a" * 64, "page": 1, "drawingNumber": number,
                          "revision": "A", "title": "Fiktívna konzola", "material": None}],
            "items": [{"id": "I-1", "file": "vykresy/D-100.pdf", "page": 1, "quantity": 2, "quantityTotal": 12,
                       "name": "Konzola", "grade": None, "confidence": "medium",
                       "stock": {"designation": "P3", "shape": "plate", "dims": {"t": 3, "w": 200, "l": 140}},
                       "location": {"description": "rohová pečiatka", "bbox": None}}]}


class LaserPartsTests(unittest.TestCase):
    def setUp(self):
        self.job, text = LP.new_job(JOB), dxf(PART)
        self.part, _ = LP.add_drawing(self.job, "D-100", "A", info(text), D.analyse(text), None, "test")

    def test_status_flow_and_values_keep_origin(self):
        self.assertEqual(LP.status(self.part), "analysed")
        self.assertEqual(self.part["values"]["cutLengthMm"]["origin"], "dxf")
        self.assertIsNone(self.part["values"]["material"]["value"])  # nič sa nedopĺňa odhadom
        complete(self.job, self.part["id"])
        self.assertEqual(LP.status(self.part), "awaiting-approval")
        self.assertEqual(self.part["values"]["quantity"]["origin"], "manual")
        self.assertEqual(LP.format_errors(self.job), [])

    def test_change_needs_reason_and_cancels_approval(self):
        complete(self.job, self.part["id"])
        LP.approve(self.job, self.part["id"], "technológ", LP.price(self.part, fictional_rates()), {"id": "x", "version": 1})
        self.assertEqual(LP.status(self.part), "approved")
        with self.assertRaisesRegex(ValueError, "dôvod"):
            LP.set_value(self.job, self.part["id"], "quantity", "20", "", "test")
        LP.set_value(self.job, self.part["id"], "quantity", "20", "zákazník zmenil množstvo", "test")
        self.assertEqual(LP.status(self.part), "awaiting-approval")
        self.assertEqual(self.part["overrides"][-1]["reason"], "zákazník zmenil množstvo")

    def test_revisions_never_mix(self):
        other = info(dxf([circle(0, 0, 5)]))
        with self.assertRaisesRegex(ValueError, "novú revíziu"):
            LP.add_drawing(self.job, "D-100", "A", other, None, "x", "test")
        p, _ = LP.add_drawing(self.job, "D-100", "B", other, D.analyse(dxf([circle(0, 0, 5)])), None, "test")
        self.assertEqual((p["revision"], p["revisions"][0]["revision"], len(self.job["parts"])), ("B", "A", 1))

    def test_bend_lines_from_bend_layer_suggest_bends(self):
        """Otázka 68: ohybové čiary z vrstvy ohybu sa navrhnú ako počet ohybov (stredná istota)."""
        text = dxf([["0", "LWPOLYLINE", "8", "CUT", "90", 4, "70", 1, "10", 0, "20", 0, "10", 80, "20", 0, "10", 80, "20", 40, "10", 0, "20", 40],
                    ["0", "LINE", "8", "BEND", "10", 40, "20", 0, "11", 40, "21", 40]])
        a = D.analyse(text, layers={"rez": ["CUT"], "ohyb": ["BEND"]})
        p, _ = LP.add_drawing(self.job, "D-950", "A", info(text, "d950.dxf"), a, None, "t")
        self.assertEqual((p["values"]["bends"]["value"], p["values"]["bends"]["confidence"]), (1, "medium"))
        self.assertEqual(LP.format_errors(self.job), [])

    def test_missing_revision_gets_date_and_existing_part_keeps_its_revision(self):
        """Otázka 67: diel bez revízie od zákazníka dostane dátum; prázdne pole neskôr revíziu nemení."""
        from datetime import datetime, timezone
        p, _ = LP.add_drawing(self.job, "D-900", "  ", info(dxf([circle(0, 0, 5)]), "d900.dxf"),
                              D.analyse(dxf([circle(0, 0, 5)])), None, "t")
        self.assertEqual(p["revision"], datetime.now(timezone.utc).date().isoformat())
        LP.add_pdf(self.job, "D-900", "", info("pdf", "d900.pdf"), "t")         # PDF k tej istej revízii
        self.assertEqual(len(p["revisions"]), 0)
        q, _ = LP.add_pdf(self.job, "D-901", "DOP-77", info("pdf", "d901.pdf"), "t")
        self.assertEqual(q["revision"], "DOP-77")

    def test_only_flat_or_confirmed_bent_parts_without_errors_can_be_approved(self):
        complete(self.job, self.part["id"], "welded")
        with self.assertRaisesRegex(ValueError, "ploché"):
            LP.approve(self.job, self.part["id"], "t", LP.price(self.part, fictional_rates()), None)
        LP.set_value(self.job, self.part["id"], "classification", "bent", "fiktívna zmena", "test")  # otázka 69
        with self.assertRaisesRegex(ValueError, "rozvin"):
            LP.approve(self.job, self.part["id"], "t", LP.price(self.part, fictional_rates()), None)
        LP.approve(self.job, self.part["id"], "t", LP.price(self.part, fictional_rates()), None, unfolding_confirmed=True)
        self.assertTrue(self.part["approval"]["unfoldingConfirmed"])
        self.assertEqual(LP.format_errors(self.job), [])
        bad = dxf([circle(0, 0, 10), circle(15, 0, 10)])
        p, _ = LP.add_drawing(self.job, "D-200", "", info(bad, "zly.dxf"), D.analyse(bad), None, "t")
        self.assertEqual(LP.status(p), "validation-failed")
        p, _ = LP.add_pdf(self.job, "D-300", "", info("pdf", "d300.pdf"), "t")
        self.assertEqual(LP.status(p), "manual-cad-required")

    def test_external_mode_uses_supplier_offer(self):
        complete(self.job, self.part["id"])
        PK.add_offer(self.job, "Fiktívny dodávateľ", "F-1", "V", 5,
                     [{"partId": self.part["id"], "unitPriceEur": 2.0, "oneOffEur": None}], "t")
        offer = PK.offer_for_part(self.job, "OF-001", self.part["id"])
        LP.set_pricing(self.job, self.part["id"], {"mode": "external", "profileId": None, "commercial": "markup",
                                                   "usage": "bbox", "offer": offer}, "t")
        r = LP.price(self.part, fictional_rates())
        self.assertAlmostEqual(r["costEur"], 20)
        self.assertEqual(PK.compare_offers(self.job)[0]["offers"][0]["totalEur"], 20)
        self.assertEqual(LP.format_errors(self.job), [])


class LaserPackageTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.text = dxf(PART)
        (self.dir / "vykresy").mkdir()
        (self.dir / "vykresy" / "diel.dxf").write_text(self.text, encoding="utf-8")
        self.job = LP.new_job(JOB)
        self.part, _ = LP.add_drawing(self.job, "D-100", "A", info(self.text), D.analyse(self.text), None, "test")
        complete(self.job, self.part["id"])
        self.rates = fictional_rates()

    def tearDown(self):
        self._tmp.cleanup()

    def build(self, kind, purpose):
        results = {self.part["id"]: LP.price(self.part, self.rates)}
        return PK.build(self.job, self.dir, kind, purpose, lambda p: self.rates, results)

    def test_production_needs_approval_and_unchanged_file(self):
        with self.assertRaisesRegex(ValueError, "schválený"):
            self.build("internal", "production")
        LP.approve(self.job, self.part["id"], "technológ", LP.price(self.part, self.rates), {"id": "x", "version": 1})
        data, included, _ = self.build("internal", "production")
        z = zipfile.ZipFile(io.BytesIO(data))
        dxf_name = f"{JOB}/Fiktivny-material-A_2mm/D-100_REV-A_QTY-10.dxf"
        self.assertIn(dxf_name, z.namelist())
        self.assertEqual(z.read(dxf_name).decode(), self.text)  # originál bez úprav
        self.assertEqual(included[0]["fileSha256"], hashlib.sha256(self.text.encode()).hexdigest())
        (self.dir / "vykresy" / "diel.dxf").write_text(self.text + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "zmenil"):
            self.build("internal", "production")

    def test_supplier_package_hides_internal_data(self):
        LP.approve(self.job, self.part["id"], "Tajný Technológ", LP.price(self.part, self.rates), {"id": "x", "version": 1})
        data, _, manifest = self.build("supplier", "rfq")
        z = zipfile.ZipFile(io.BytesIO(data))
        text = "".join(z.read(n).decode("utf-8", errors="replace") for n in z.namelist() if not n.endswith(".dxf"))
        for secret in ("Tajný Technológ", "approvedBy", "profile", "estimatedCutMinPerPiece", "Eur", "notes"):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, text)
        self.assertEqual(manifest["parts"][0]["quantity"], 10)

    def test_actuals_import(self):
        done, errors = PK.import_actuals(self.job, "partNumber;revision;cutTimeMinPerPiece\nD-100;A;0,5\nX;A;1\n", "CSV", "t")
        self.assertEqual((done, errors), (1, ["Riadok 3: diel a revízia nie sú v zákazke."]))
        self.assertEqual(self.part["actuals"][0]["cutTimeMinPerPiece"], 0.5)


class LaserExtractionTests(unittest.TestCase):
    def test_proposal_takes_plate_values_from_matching_drawing(self):
        job, text = LP.new_job(JOB), dxf(PART)
        p, _ = LP.add_drawing(job, "D 100", "A", info(text), D.analyse(text), None, "t")
        proposal, _ = LP.proposal_from_extraction(p, extraction("d-100"))  # číslo sa porovná bez medzier a veľkosti
        values = {i["key"]: i["value"] for i in proposal["items"]}
        self.assertEqual((values["thicknessMm"], values["quantity"], values["widthMm"]), (3, 12, 200))
        self.assertEqual(proposal["questions"], ["Akosť nie je čitateľná."])
        self.assertIsNone(LP.value(p, "thicknessMm"))  # bez potvrdenia sa nič nezapíše
        self.assertIsNone(LP.proposal_from_extraction(p, extraction("D-999"))[0])
        self.assertIsNone(LP.proposal_from_extraction(p, None)[0])


@unittest.skipIf(TestClient is None, "UI závislosti nie sú nainštalované (pip install -e .[ui])")
class LaserJobPageTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        job_intake.cmd_new(JOB, "Fiktívna zákazka", "test-suite", intake=self.intake)
        folder = self.intake / "_eos" / "laser" / "profily" / "fikt"
        folder.mkdir(parents=True)
        rates = fictional_rates()
        rates["profile"] = {"id": "fikt", "name": "Fiktívny stroj", "kind": "internal", "version": 1, "validFrom": None}
        (folder / "v0001.json").write_text(json.dumps(rates, ensure_ascii=False), encoding="utf-8")
        self.app = create_app(ROOT, self.intake, self.intake / "spravy")
        self.client = TestClient(self.app)
        self.url = f"/zakazka/{JOB}/laser"

    def tearDown(self):
        self._tmp.cleanup()

    def upload(self, name="D-100.dxf", text=None, rev="A"):
        return self.client.post(f"{self.url}/subory", files={"subory": (name, (text or dxf(PART)).encode())},
                                data={"revizia": rev, "kto": "test"})

    def fill(self):
        for key, raw in (("classification", "flat"), ("material", "fikt-a"), ("thicknessMm", "2"), ("quantity", "10")):
            self.client.post(f"{self.url}/P-001/pole/{key}", data={"hodnota": raw, "kto": "test"})

    def stored(self):
        return json.loads((self.intake / "_eos" / "laser" / "zakazky" / f"{JOB}.json").read_text(encoding="utf-8"))

    def test_upload_fill_quote_approve_and_package(self):
        r = self.upload()
        self.assertIn("Nový diel D-100", r.text)
        self.assertTrue((self.intake / JOB / "vykresy" / "D-100.dxf").is_file())  # originál v zákazke
        self.fill()
        self.assertIn("Čaká na schválenie", self.client.get(f"{self.url}/P-001").text)
        r = self.client.post(f"{self.url}/do-ponuky", data={"kto": "test"}, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        quote = json.loads(next((self.intake / "_eos" / "prevadzka").rglob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual((quote["jobRef"], quote["items"][0]["laserPart"], quote["items"][0]["qty"]), (JOB, f"{JOB}/P-001@A", 10))
        self.client.post(f"{self.url}/do-ponuky", data={"kto": "test"})
        quote = json.loads(next((self.intake / "_eos" / "prevadzka").rglob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(len(quote["items"]), 1)  # opakované pridanie nezdvojí položku
        self.client.post(f"{self.url}/P-001/schvalit", data={"kto": "technológ"})
        self.assertEqual(self.stored()["parts"][0]["approval"]["profileVersion"], 1)
        self.client.post(f"{self.url}/balik", data={"druh": "internal", "ucel": "production", "kto": "test"})
        self.assertEqual(LP.status(self.stored()["parts"][0]), "exported")
        z = zipfile.ZipFile(io.BytesIO(self.client.get(f"{self.url}/balik/PKG-001").content))
        self.assertIn(f"{JOB}/manufacturing_manifest.csv", z.namelist())

    def test_permissions_and_ai_gate(self):
        self.upload()
        self.fill()
        with mock.patch.dict(os.environ, {"EOS_LASER_APPROVERS": "nikto@example.com"}):
            self.assertEqual(self.client.post(f"{self.url}/P-001/schvalit", data={"kto": "x"}).status_code, 403)
        self.client.post(f"{self.url}/subory", files={"subory": ("D-100.pdf", b"%PDF fiktivny")}, data={"revizia": "A"})
        self.assertEqual(self.client.post(f"{self.url}/P-001/ai", data={}).status_code, 403)  # aiProcessingAllowed: false
        manifest = self.intake / JOB / "manifest.json"
        m = json.loads(manifest.read_text(encoding="utf-8"))
        m["aiProcessingAllowed"] = True
        manifest.write_text(json.dumps(m), encoding="utf-8")
        vytazenia = self.intake / "_eos" / "vytazenia"
        vytazenia.mkdir(parents=True)
        (vytazenia / f"{JOB}.json").write_text(json.dumps(extraction(), ensure_ascii=False), encoding="utf-8")
        self.client.post(f"{self.url}/P-001/ai", data={"kto": "test"})
        self.assertEqual(self.stored()["parts"][0]["values"]["quantity"]["value"], 10)  # bez potvrdenia sa nič nemení
        self.client.post(f"{self.url}/P-001/ai/quantity", data={"kto": "test"})
        q = self.stored()["parts"][0]["values"]["quantity"]
        self.assertEqual((q["value"], q["origin"], q["validation"]), (12, "ai", "confirmed"))

    def test_manual_page_and_pdf_upload_starts_extraction(self):
        r = self.client.get("/laser/navod")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Na čo EOS Laser slúži", r.text)
        self.assertIn("/static/laser-navod-detail.webp", r.text)
        self.assertEqual(self.client.get("/static/laser-navod-detail.webp").status_code, 200)
        started = []
        self.app.state.laser_on_pdf = started.append
        self.upload()
        self.assertEqual(started, [])  # DXF vyťaženie nespúšťa
        self.client.post(f"{self.url}/subory", files={"subory": ("D-100.pdf", b"%PDF fiktivny")}, data={"revizia": "A"})
        self.assertEqual(started, [JOB])

    def test_supplier_suggestions_and_own_company(self):
        data = json.loads((ROOT / "scripts" / "calc" / "laser_dodavatelia_navrhy.json").read_text(encoding="utf-8"))
        for s in data["suppliers"]:  # každý návrh má zdroj, nie cenu
            with self.subTest(name=s["name"]):
                self.assertTrue(s["source"].startswith(("http://", "https://")))
                self.assertEqual(set(s), {"name", "location", "web", "email", "supplies", "source"})
        page = self.client.get("/laser/dodavatelia").text
        self.assertIn(data["suppliers"][1]["name"], page)
        self.client.post("/laser/dodavatelia/pridat", data={"navrh": "1"})
        self.client.post("/laser/dodavatelia/pridat", data={"navrh": "1"})  # druhý raz sa nezdvojí
        r = self.client.post("/laser/dodavatelia/pridat", data={"name": "Fiktívna kovovýroba", "email": "dopyt@example.com",
                                                                "location": "Fiktívne mesto"})
        self.assertIn("je medzi dodávateľmi", r.text)
        saved = [json.loads(p.read_text(encoding="utf-8")) for p in (self.intake / "_eos" / "prevadzka").rglob("*.json")]
        names = sorted(x["name"] for x in saved if x.get("category") == "Laserové rezanie")
        self.assertEqual(names, sorted([data["suppliers"][1]["name"], "Fiktívna kovovýroba"]))
        self.assertTrue(all(x["status"] == "verify" for x in saved if x.get("category") == "Laserové rezanie"))
        self.assertEqual(self.client.post("/laser/dodavatelia/pridat", data={"name": "X", "email": "bez zavinaca"}).status_code, 422)
        self.upload()
        self.assertIn("Fiktívna kovovýroba", self.client.get(f"{self.url}").text)  # ponúkne sa v dopyte

    def test_supplier_offer_rfq_and_actuals(self):
        self.upload()
        self.fill()
        r = self.client.post(f"{self.url}/ponuka-dodavatela", data={"dodavatel": "Fiktívny dodávateľ", "zdroj": "V",
                                                                    "lehota": "5", "cena-P-001": "2,5"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("Porovnanie", r.text)
        self.assertIn("2,50", self.client.get("/laser/dodavatelia").text)
        r = self.client.post(f"{self.url}/dopyt", data={"kto": "test"})
        self.assertIn("aspoň jedného dodávateľa", r.text)
        r = self.client.post(f"{self.url}/skutocne-casy", files={"subor": ("casy.csv", b"partNumber;revision;cutTimeMinPerPiece\nD-100;A;0,4\n")})
        self.assertIn("Načítané skutočné časy: 1", r.text)
        self.assertIn("Skutočnosť vs. odhad", self.client.get(f"{self.url}/P-001").text)
