"""ADR-0042: nastavenia firmy a tlač cenovej ponuky (ADR-0043). Všetky údaje sú fiktívne."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts import job_intake
from scripts.calc import firma as F
from tests.test_kalkulacia import fiktivna_kalkulacia
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.prevadzka import Prevadzka, new_id
    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


class FirmaTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cesta = Path(self._tmp.name) / "firma.json"

    def tearDown(self):
        self._tmp.cleanup()

    def test_empty_settings_are_valid_and_keep_laser(self):
        f = F.nacitaj(self.cesta)
        self.assertEqual(F.chyby(f), [])
        self.assertTrue(f["moduly"]["laser"])
        self.assertIsNone(f["dph"]["platca"])

    def test_save_records_change_and_rejects_vat_without_rate_or_source(self):
        f = F.prazdne()
        f["dph"] = {"platca": True, "sadzbaPercent": None, "zdroj": None}
        with self.assertRaises(ValueError):
            F.uloz(self.cesta, f, kto="robino", cast="dph")
        self.assertFalse(self.cesta.exists())
        f["dph"] = {"platca": True, "sadzbaPercent": 10.0, "zdroj": "fiktívny zákon"}
        ulozene = F.uloz(self.cesta, f, kto="robino", cast="dph")
        self.assertEqual(ulozene["zmeny"][-1]["cast"], "dph")
        self.assertEqual(F.nacitaj(self.cesta)["dph"]["sadzbaPercent"], 10.0)

    def test_totals_follow_vat_setting(self):
        f = F.prazdne()
        self.assertEqual(F.sucty(100, f)["stav"], "nevyplnene")
        f["dph"] = {"platca": False, "sadzbaPercent": None, "zdroj": None}
        self.assertEqual((F.sucty(100, f)["stav"], F.sucty(100, f)["sDph"]), ("neplatca", None))
        f["dph"] = {"platca": True, "sadzbaPercent": 10.0, "zdroj": "fiktívny zákon"}
        self.assertEqual(F.sucty(100, f), {"bezDph": 100, "sadzba": 10.0, "dph": 10.0, "sDph": 110.0, "stav": "platca"})

    def test_norm_owned_and_cooperation_matching(self):
        f = F.prazdne()
        f["zdrojeFirmy"] = [{"oznacenie": "FIKT 123-4", "vydanie": "2020", "forma": "papier"}]
        f["kooperaciaVzdy"] = ["Fiktívne kalenie"]
        self.assertFalse(F.chyba_norma("Norma FIKT 123‑4 tab. 2".replace("‑", "-"), f))
        self.assertFalse(F.chyba_norma("fikt 1234", f))
        self.assertTrue(F.chyba_norma("FIKT 999", f))
        self.assertEqual(F.kooperacia("fiktívne kalenie dielu", f), "Fiktívne kalenie")
        self.assertIsNone(F.kooperacia("sústruženie", f))

    def test_terms_proposal_has_no_invented_numbers(self):
        f = F.prazdne()
        self.assertIn("[doplň počet dní]", F.navrh_podmienok(f))
        f["platnostPonukyDni"] = 21
        self.assertIn("21 dní", F.navrh_podmienok(f))


@unittest.skipIf(TestClient is None, "UI závislosti nie sú nainštalované (pip install -e .[ui])")
class FirmaUiTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        job_intake.cmd_new("JOB-2026-9001", "Fiktívna zákazka", "test-suite", intake=self.intake)
        kalk = self.intake / "_eos" / "kalkulacie"
        kalk.mkdir(parents=True)
        (kalk / "JOB-2026-9001.json").write_text(json.dumps(fiktivna_kalkulacia(), ensure_ascii=False), encoding="utf-8")
        self.client = TestClient(create_app(ROOT, self.intake, Path(self._tmp.name) / "spravy"))
        self.store = Prevadzka(self.intake)

    def tearDown(self):
        self._tmp.cleanup()

    def firma(self):
        return json.loads((self.intake / "_eos" / "firma.json").read_text(encoding="utf-8"))

    def post(self, cast, data):
        return self.client.post(f"/nastavenia/{cast}", data={"kto": "robino", **data}, follow_redirects=False)

    def test_sections_save_with_who_and_history(self):
        self.assertIn("Nastavenia firmy", self.client.get("/nastavenia").text)
        self.assertEqual(self.client.post("/nastavenia/udaje", data={"nazov": "X"}).status_code, 422)  # bez „kto“
        self.assertEqual(self.post("udaje", {"nazov": "Fiktívna s.r.o.", "ico": "00000000"}).status_code, 303)
        self.assertEqual(self.post("dph", {"platca": "ano", "sadzbaPercent": "", "zdroj": ""}).status_code, 422)
        self.post("dph", {"platca": "ano", "sadzbaPercent": "10,5", "zdroj": "fiktívny zákon"})
        self.post("ponuka", {"platnostPonukyDni": "14", "podmienkyPonuky": "Fiktívne podmienky."})
        self.post("kooperacia", {"kooperaciaVzdy": "Proces Y\n\nProces Y\nFiktívne kalenie"})
        self.post("zdroje", {"zdroj-0-oznacenie": "FIKT 1", "zdroj-0-vydanie": "2020", "zdroj-0-forma": "pdf",
                             "zdroj-1-oznacenie": "", "zdroj-1-vydanie": "", "zdroj-1-forma": "papier"})
        self.post("stroje", {"stroj-0-nazov": "Fiktívny sústruh", "stroj-0-druh": "sústruh",
                             "stroj-0-limity": "fiktívny limit", "stroj-0-zdroj": "fiktívny návod"})
        f = self.firma()
        self.assertEqual(F.chyby(f), [])
        self.assertEqual((f["udaje"]["nazov"], f["dph"]["sadzbaPercent"], f["platnostPonukyDni"]), ("Fiktívna s.r.o.", 10.5, 14))
        self.assertEqual(f["kooperaciaVzdy"], ["Proces Y", "Fiktívne kalenie"])
        self.assertEqual(f["zdrojeFirmy"], [{"oznacenie": "FIKT 1", "vydanie": "2020", "forma": "pdf"}])
        self.assertEqual(f["dielna"]["stroje"][0]["nazov"], "Fiktívny sústruh")
        self.assertEqual([z["cast"] for z in f["zmeny"]], ["udaje", "dph", "ponuka", "kooperacia", "zdroje", "stroje"])
        self.assertEqual(self.post("neexistuje", {}).status_code, 404)

    def test_logo_upload_accepts_only_png_or_jpeg(self):
        r = self.client.post("/nastavenia/logo", data={"kto": "robino"}, files={"subor": ("x.png", b"GIF89a", "image/png")})
        self.assertEqual(r.status_code, 422)
        self.client.post("/nastavenia/logo", data={"kto": "robino"}, files={"subor": ("x.png", PNG, "image/png")})
        r = self.client.get("/nastavenia/logo")
        self.assertEqual((r.status_code, r.headers["content-type"], r.content), (200, "image/png", PNG))
        self.client.post("/nastavenia/logo", data={"kto": "robino", "zmazat": "1"})
        self.assertEqual(self.client.get("/nastavenia/logo").status_code, 404)

    def test_laser_module_toggles_navigation(self):
        self.assertIn('href="/laser"', self.client.get("/nastavenia").text)
        self.post("moduly", {})
        self.assertNotIn('href="/laser"', self.client.get("/nastavenia").text)
        self.post("moduly", {"laser": "ano", "vrstvy_rez": "CUT, cut2", "vrstvy_ohyb": "BEND"})
        self.assertIn('href="/laser"', self.client.get("/nastavenia").text)
        self.assertEqual(self.firma()["laserVrstvy"], {"rez": ["CUT", "cut2"], "ohyb": ["BEND"]})   # otázka 68
        self.post("moduly", {"laser": "ano"})
        self.assertNotIn("laserVrstvy", self.firma())

    def test_cooperation_chip_in_costing(self):
        self.post("kooperacia", {"kooperaciaVzdy": "Proces Y"})
        self.assertIn("firma: kooperácia", self.client.get("/zakazka/JOB-2026-9001").text)

    def test_needed_norm_note_on_parameters(self):
        self.client.post("/parametre/novy", data={"id": "fikt_hodnota", "nazov": "Fiktívna", "jednotka": "x",
                                                  "hodnota": "1", "trieda": "N", "citacia": "FIKT 77", "kto": "robino"})
        pred = self.client.get("/parametre").text.count(">potrebná norma<")
        self.assertGreaterEqual(pred, 1)
        self.post("zdroje", {"zdroj-0-oznacenie": "FIKT 77", "zdroj-0-vydanie": "", "zdroj-0-forma": "papier"})
        self.assertEqual(self.client.get("/parametre").text.count(">potrebná norma<"), pred - 1)

    def test_job_parameter_choice_in_costing(self):
        """Otázka 50: v kalkulácii sa dá pri zákazke zvoliť prax namiesto predvolenej hodnoty a vrátiť späť."""
        from tests.test_zdrojovy_vypocet import fiktivne_parametre, kalkulacia_so_vzorcami
        (self.intake / "_eos" / "parametre.json").write_text(json.dumps(fiktivne_parametre(), ensure_ascii=False), encoding="utf-8")
        k = dict(kalkulacia_so_vzorcami(), jobRef="JOB-2026-9001")
        (self.intake / "_eos" / "kalkulacie" / "JOB-2026-9001.json").write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
        r = self.client.post("/zakazka/JOB-2026-9001/volba/koef", data={"index": "1", "dovod": "", "kto": "marco"})
        self.assertIn("Voľba sa neuložila", r.text)
        r = self.client.post("/zakazka/JOB-2026-9001/volba/koef", data={"index": "1", "dovod": "fiktívna prax", "kto": "marco"})
        self.assertIn("Pre túto zákazku zvolil", r.text)
        self.assertIn("Vrátiť predvolenú", r.text)
        r = self.client.post("/zakazka/JOB-2026-9001/volba/koef", data={"index": "0"})
        self.assertNotIn("Pre túto zákazku zvolil", r.text)
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/volba/nie", data={"index": "1", "dovod": "x", "kto": "marco"}).status_code, 404)

    def test_book_value_comparison_on_parameters_page(self):
        """Otázka 47: hodnota z knihy alebo normy je návrh, kým ju technológ neporovná so zdrojom."""
        self.client.post("/parametre/novy", data={"id": "fikt_kniha", "nazov": "Fiktívna", "jednotka": "x",
                                                  "hodnota": "1", "trieda": "L", "citacia": "fiktívna kniha", "kto": "marco"})
        self.assertIn("Hodnotu ešte nikto neporovnal", self.client.get("/parametre").text)
        r = self.client.post("/parametre/fikt_kniha/overenie", data={"overenie": "porovnané s tab. 1", "kto": "marco"})
        self.assertIn("porovnané so zdrojom", r.text)
        self.assertEqual(self.client.post("/parametre/nie/overenie", data={"overenie": "x", "kto": "marco"}).status_code, 404)

    def test_printable_quote_with_and_without_vat(self):
        q = self.store.save("ponuky", {"id": new_id("cp"), "number": "CP 9", "status": "draft", "customer": "Fiktívny odberateľ",
                                       "subject": "Fiktívny diel", "items": [
                                           {"name": "Diel A", "qty": 2, "unit": "ks", "unitPrice": 50, "note": ""},
                                           {"name": "Diel B", "qty": 1, "unit": "ks", "unitPrice": None, "note": ""}]})
        r = self.client.get(f"/ponuka/{q['id']}/tlac")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Chýba v", r.text)                                   # firma ešte nevyplnila údaje ani DPH
        self.post("udaje", {"nazov": "Fiktívna s.r.o.", "ico": "00000000", "iban": "SK00 FIKT"})
        self.post("dph", {"platca": "ano", "sadzbaPercent": "10", "zdroj": "fiktívny zákon"})
        self.post("ponuka", {"platnostPonukyDni": "14", "podmienkyPonuky": "Fiktívne podmienky."})
        t = self.client.get(f"/ponuka/{q['id']}/tlac").text
        for text in ("Fiktívna s.r.o.", "IČO: 00000000", "Spolu bez DPH", "DPH 10 %", "Spolu s DPH", "110,00",
                     "Fiktívne podmienky.", "Platnosť do", "Cena za j."):
            self.assertIn(text, t)
        self.assertNotIn("Chýba v", t)
        self.post("dph", {"platca": "nie", "sadzbaPercent": "", "zdroj": ""})
        t = self.client.get(f"/ponuka/{q['id']}/tlac").text
        self.assertIn("Nie sme platcami DPH.", t)
        self.assertNotIn("Spolu s DPH", t)
        self.assertIn("Tlač / PDF", self.client.get(f"/ponuka/{q['id']}").text)
        self.assertEqual(self.client.get("/ponuka/neexistuje/tlac").status_code, 404)


if __name__ == "__main__":
    unittest.main()
