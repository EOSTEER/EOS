"""ADR-0021: lokálne UI v0 (scripts/web) nad fiktívnou zákazkou v dočasnom intake/.

Potrebuje voliteľné závislosti `ui` (fastapi, jinja2, httpx); bez nich sa testy preskočia.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts import job_intake
from tests.test_kalkulacia import fiktivna_kalkulacia
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None


@unittest.skipIf(TestClient is None, "UI závislosti nie sú nainštalované (pip install -e .[ui])")
class WebUiTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        job_intake.cmd_new("JOB-2026-9001", "Fiktívna zákazka", "test-suite", intake=self.intake)
        job_intake.cmd_new("JOB-2026-9002", "Fiktívna bez kalkulácie", "test-suite", intake=self.intake)
        kalk = self.intake / "_eos" / "kalkulacie"
        kalk.mkdir(parents=True)
        (kalk / "JOB-2026-9001.json").write_text(json.dumps(fiktivna_kalkulacia(), ensure_ascii=False), encoding="utf-8")
        self.status = Path(self._tmp.name) / "spravy"
        self.client = TestClient(create_app(ROOT, self.intake, self.status))

    def tearDown(self):
        self._tmp.cleanup()

    def stored(self):
        return json.loads((self.intake / "_eos" / "kalkulacie" / "JOB-2026-9001.json").read_text(encoding="utf-8"))

    def test_job_list_shows_both_jobs_and_totals(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("JOB-2026-9001", r.text)
        self.assertIn("JOB-2026-9002", r.text)
        self.assertIn("131,00", r.text)
        self.assertIn("nesedí s ponukou", r.text)  # fiktívna ponuka 120 € ≠ výpočet 131 €

    def test_job_detail_renders_calculation_and_empty_state(self):
        self.assertIn("65,50 €", self.client.get("/zakazka/JOB-2026-9001").text)
        self.assertIn("nemá kalkuláciu", self.client.get("/zakazka/JOB-2026-9002").text)
        self.assertEqual(self.client.get("/zakazka/JOB-2026-9999").status_code, 404)
        self.assertEqual(self.client.get("/zakazka/nieco").status_code, 404)

    def test_documents_are_grouped_in_collapsible_folders(self):
        """Podklady po priečinkoch; veľká skupina a automatické výrezy sú zbalené."""
        d = self.intake / "JOB-2026-9002"
        for rel in ["vykresy/fiktivny.pdf", "dopyt/dopyt.txt", "ine/poznamka.txt",
                    *[f"ine/vyrez_fiktivny_s1_P{i}.png" for i in range(1, 4)],
                    *[f"modely/diel{i}.step" for i in range(11)]]:
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_bytes(b"x")
        job_intake.cmd_scan(d)
        html = self.client.get("/zakazka/JOB-2026-9002").text
        skupiny = re.findall(r'<details class="podklady" data-skupina="([^"]*)"( open)?>', html)
        self.assertEqual(skupiny, [("vykresy", " open"), ("modely", ""), ("dopyt", " open"), ("ine", " open"), ("vyrezy", "")])
        self.assertIn("Výrezy z výkresov (automaticky)", html)
        self.assertIn("Podklady (17)", html)

    def test_parameter_proposal_adoption_and_rect_tube_switch(self):
        """Prevzatie návrhu so zdrojom na stránke Parametre; prepínač jakla pri zákazke (otázky 22–24)."""
        self.assertIn("Prevziať", self.client.get("/parametre").text)
        r = self.client.post("/parametre/navrh/hustota_ocel", data={"kto": "marco"})
        self.assertEqual(r.status_code, 200)
        p = json.loads((self.intake / "_eos" / "parametre.json").read_text(encoding="utf-8"))
        self.assertEqual([(x["id"], x["zdroj"]["trieda"]) for x in p["parametre"]], [("hustota_ocel", "N")])
        r = self.client.post("/zakazka/JOB-2026-9001/jakel", data={"norma": "EN 10219-2"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.stored()["jakelNorma"], "EN 10219-2")
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/jakel", data={"norma": "iná"}).status_code, 422)

    def test_editing_time_recalculates_saves_and_logs(self):
        r = self.client.post("/zakazka/JOB-2026-9001/operacia/O1", data={"casNaKusMin": "90"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("161,00 €", r.text)  # +30 min × 2 ks × 30 €/h = +30 €
        s = self.stored()
        self.assertEqual(s["operacie"][0]["casNaKusMin"], 90.0)
        self.assertEqual([z["pole"] for z in s["zmeny"]], ["operacie.O1.casNaKusMin"])

    def test_material_purchase_method_whole_or_exact_length(self):
        """Otázka 26: pri riadku materiálu sa volí celá dĺžka so zvyškom na sklad alebo presná dĺžka."""
        m_id = self.stored()["material"][0]["id"]
        r = self.client.post(f"/zakazka/JOB-2026-9001/material/{m_id}/nakup", data={"sposob": "cela_dlzka"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("Zvyšok zapíš do", r.text)
        self.assertEqual(self.stored()["material"][0]["sposobNakupu"], "cela_dlzka")
        self.client.post(f"/zakazka/JOB-2026-9001/material/{m_id}/nakup", data={"sposob": ""})
        self.assertIsNone(self.stored()["material"][0]["sposobNakupu"])
        self.assertEqual([z["pole"] for z in self.stored()["zmeny"]], [f"material.{m_id}.sposobNakupu"] * 2)
        self.assertEqual(self.client.post(f"/zakazka/JOB-2026-9001/material/{m_id}/nakup", data={"sposob": "x"}).status_code, 422)
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/material/M99/nakup", data={"sposob": "presna_dlzka"}).status_code, 404)

    def test_setup_time_is_edited_per_operation(self):
        """Otázka 40: čas nastavenia sa zadáva pri operácii, prázdne pole ho zruší."""
        r = self.client.post("/zakazka/JOB-2026-9001/operacia/O1/nastavenie", data={"hodnota": "25,5"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("Nastavenie (min)", r.text)
        self.assertEqual(self.stored()["operacie"][0]["casNastaveniaMin"], 25.5)
        self.assertIn("nie je nezáporné číslo",
                      self.client.post("/zakazka/JOB-2026-9001/operacia/O1/nastavenie", data={"hodnota": "-1"}).text)
        self.client.post("/zakazka/JOB-2026-9001/operacia/O1/nastavenie", data={"hodnota": ""})
        self.assertIsNone(self.stored()["operacie"][0]["casNastaveniaMin"])
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/operacia/O99/nastavenie", data={"hodnota": "1"}).status_code, 404)

    def test_actual_times_follow_company_permission(self):
        """Otázka 41: zapisovať skutočné časy smie iba rola s oprávnením (EOS_ACTUAL_TIMES); bez nastavenia každý."""
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {"EOS_ACTUAL_TIMES": "majster@example.org"}):
            self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/skutocnost/O1", data={"hodnota": "55"}).status_code, 403)
        self.assertIsNone(self.stored()["operacie"][0].get("skutocnyCasNaKusMin"))
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/skutocnost/O1", data={"hodnota": "55"}).status_code, 200)
        self.assertEqual(self.stored()["operacie"][0]["skutocnyCasNaKusMin"], 55.0)

    def test_invalid_value_is_rejected_without_saving(self):
        r = self.client.post("/zakazka/JOB-2026-9001/operacia/O1", data={"casNaKusMin": "-5"})
        self.assertIn("nie je nezáporné číslo", r.text)
        self.assertEqual(self.stored()["zmeny"], [])

    def test_rate_toggle_and_unify(self):
        self.client.post("/zakazka/JOB-2026-9001/sadzba", data={"pracaEurH": "40"})
        self.client.post("/zakazka/JOB-2026-9001/nakup/N2/zapocitat")
        self.client.post("/zakazka/JOB-2026-9001/operacia/O2/sadzba")
        s = self.stored()
        self.assertEqual(s["sadzby"]["pracaEurH"], 40.0)
        self.assertTrue(s["nakup"][1]["zapocitat"])
        self.assertIsNone(s["operacie"][1]["sadzbaEurH"])
        self.assertEqual(len(s["zmeny"]), 3)

    def _so_vzorcami(self):
        """ADR-0034: fiktívne parametre so zdrojom a kalkulácia s riadkami zo vzorca."""
        from scripts.calc import parametre as PR
        from tests.test_zdrojovy_vypocet import fiktivne_parametre, kalkulacia_so_vzorcami
        PR.uloz(self.intake / "_eos" / "parametre.json", fiktivne_parametre())
        (self.intake / "_eos" / "kalkulacie" / "JOB-2026-9001.json").write_text(
            json.dumps(kalkulacia_so_vzorcami(), ensure_ascii=False), encoding="utf-8")

    def test_parameter_change_needs_reason_recalculates_jobs_and_shows_impact(self):
        self._so_vzorcami()
        r = self.client.get("/parametre")
        self.assertIn("Fiktívny koeficient", r.text)
        self.assertIn("Fiktívna norma A", r.text)
        r = self.client.post("/parametre/koef/hodnota", data={"hodnota": "3", "kto": "marco", "dovod": ""})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(self.stored()["material"][0]["kg"], 10.0)
        r = self.client.post("/parametre/koef/hodnota", data={"hodnota": "3", "kto": "marco", "dovod": "nové meranie"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("+20,00", r.text)  # dopad na JOB-2026-9001
        s = self.stored()
        self.assertEqual((s["material"][0]["kg"], s["operacie"][0]["casNaKusMin"]), (15.0, 31.0))
        r = self.client.post("/parametre/koef/alternativa/0", data={"kto": "robino", "dovod": "späť na normu"})
        self.assertIn("späť na normu", r.text)

    def test_calculation_shows_breakdown_scenario_override_and_actual_time(self):
        self._so_vzorcami()
        r = self.client.get("/zakazka/JOB-2026-9001")
        self.assertIn("2 · 2,5 · 2", r.text)          # rozpis s dosadenými číslami
        self.assertIn("Norma ↔ prax", r.text)         # scenár s alternatívou
        r = self.client.post("/zakazka/JOB-2026-9001/oprava/material/M1", data={"hodnota": "12", "dovod": "", "kto": "marco"})
        self.assertIn("Oprava sa neuložila", r.text)
        r = self.client.post("/zakazka/JOB-2026-9001/oprava/material/M1",
                             data={"hodnota": "12", "dovod": "iný polotovar", "kto": "marco"})
        self.assertIn("iný polotovar", r.text)
        self.assertEqual(self.stored()["material"][0]["oprava"]["kto"], "marco")
        self.client.post("/zakazka/JOB-2026-9001/oprava/material/M1/zrusit")
        self.assertEqual(self.stored()["material"][0]["kg"], 10.0)
        self.client.post("/zakazka/JOB-2026-9001/skutocnost/O1", data={"hodnota": "28"})
        self.assertEqual(self.stored()["operacie"][0]["skutocnyCasNaKusMin"], 28.0)
        self.assertIn("Fiktívny čas", self.client.get("/parametre").text)  # presnosť podľa vzorca
        self.assertEqual(self.client.post("/zakazka/JOB-2026-9001/oprava/nakup/N1",
                                          data={"hodnota": "1", "dovod": "x", "kto": "marco"}).status_code, 404)

    def test_import_rejects_file_outside_manifest(self):
        r = self.client.post("/zakazka/JOB-2026-9002/import", data={"subor": "../../etc/passwd"})
        self.assertEqual(r.status_code, 400)

    def test_model_page_lists_entities_and_gaps(self):
        r = self.client.get("/model")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Čo model ešte nevie", r.text)
        self.assertIn("Materiál", r.text)

    def test_calculations_stay_outside_job_folders(self):
        problems, _ = job_intake.cmd_check(self.intake / "JOB-2026-9001")
        self.assertEqual(problems, [])

    def test_new_job_with_upload_preview_and_path_safety(self):
        r = self.client.post("/nova", data={"nazov": "Fiktívna nová", "kto": "Marco", "priecinok": "vykresy"},
                             files=[("subory", ("výkres 1.pdf", b"%PDF-1.4 fiktivny", "application/pdf")),
                                    ("subory", ("../manifest.json", b"{}", "application/json"))],
                             follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        ref, preskocene = r.headers["location"].rsplit("/", 1)[1].split("?")
        self.assertRegex(ref, r"^JOB-\d{4}-\d{4}$")
        self.assertNotIn(ref, {"JOB-2026-9001", "JOB-2026-9002"})  # ďalšie voľné číslo, nič neprepíše
        self.assertIn("manifest.json", self.client.get(f"/zakazka/{ref}?{preskocene}").text)
        z = json.loads((self.intake / ref / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(f["path"] for f in z["files"]), ["vykresy/výkres 1.pdf"])
        self.assertEqual(z["title"], "Fiktívna nová")
        self.assertIn("<iframe", self.client.get(f"/zakazka/{ref}").text)
        r = self.client.get(f"/zakazka/{ref}/subor/vykresy/v%C3%BDkres%201.pdf")
        self.assertEqual((r.status_code, r.headers["content-type"]), (200, "application/pdf"))
        self.assertTrue(r.headers["content-disposition"].startswith("inline"))
        for zly in ("manifest.json", "vykresy/manifest.json", "../JOB-2026-9001/manifest.json", "%2E%2E/x.pdf"):
            self.assertEqual(self.client.get(f"/zakazka/{ref}/subor/{zly}").status_code, 404, zly)
        self.assertEqual(self.client.post("/nova", data={"nazov": " ", "kto": "Marco"}).status_code, 422)
        self.assertEqual(job_intake.cmd_check(self.intake / ref)[0], [])

    def test_bulk_import_creates_one_job_per_folder_with_chosen_categories(self):
        """Drag & drop na stránke Zákazky: každý odlišný názov je nová zákazka, súbory podľa zvoleného druhu."""
        self.assertIn('id="import-zakaziek"', self.client.get("/").text)
        rows = [("Fiktívny valec A", "ponuka", ("kalkulácia.xls", b"xls")),
                ("Fiktívny valec A", "vykresy", ("výkres.pdf", b"%PDF-1.4")),
                ("Fiktívny držiak B", "dopyt", ("zadanie.docx", b"docx")),
                ("Fiktívny držiak B", "dopyt", (".DS_Store", b"x")),
                ("Fiktívny držiak B", "ine", ("../manifest.json", b"{}"))]
        r = self.client.post("/zakazky/import",
                             data={"kto": "Marco", "nazov": [n for n, _, _ in rows], "priecinok": [p for _, p, _ in rows]},
                             files=[("subory", (name, body, "application/octet-stream")) for _, _, (name, body) in rows],
                             follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        params = dict(p.split("=", 1) for p in r.headers["location"].split("?", 1)[1].split("&"))
        refs = params["importovane"].replace("%2C", ",").split(",")
        self.assertEqual(len(refs), 2)
        self.assertNotIn("JOB-2026-9001", refs)
        manifests = [json.loads((self.intake / ref / "manifest.json").read_text(encoding="utf-8")) for ref in refs]
        self.assertEqual([m["title"] for m in manifests], ["Fiktívny valec A", "Fiktívny držiak B"])
        self.assertEqual(sorted(f["path"] for f in manifests[0]["files"]), ["ponuka/kalkulácia.xls", "vykresy/výkres.pdf"])
        self.assertEqual([f["path"] for f in manifests[1]["files"]], ["dopyt/zadanie.docx"])  # .DS_Store vynechaný
        self.assertIn("manifest.json", params.get("preskocene", "").replace("%2F", "/"))
        page = self.client.get(r.headers["location"]).text
        self.assertIn("Založené zákazky", page)
        for ref in refs:
            self.assertIn(f'href="/zakazka/{ref}"', page)
            self.assertEqual(job_intake.cmd_check(self.intake / ref)[0], [])

    def test_bulk_import_rejects_incomplete_or_unknown_input_without_creating_jobs(self):
        before = sorted(p.name for p in self.intake.glob("JOB-*"))
        file = [("subory", ("a.pdf", b"%PDF", "application/pdf"))]
        cases = {
            "neznámy druh": ({"kto": "Marco", "nazov": "X", "priecinok": "tajne"}, file),
            "prázdny názov": ({"kto": "Marco", "nazov": " ", "priecinok": "vykresy"}, file),
            "chýba kto": ({"kto": "", "nazov": "X", "priecinok": "vykresy"}, file),
            "nesedí počet polí": ({"kto": "Marco", "nazov": ["X", "Y"], "priecinok": "vykresy"}, file),
            "bez súborov": ({"kto": "Marco", "nazov": "X", "priecinok": "vykresy"}, []),
        }
        for name, (data, files) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.client.post("/zakazky/import", data=data, files=files or None).status_code, 422)
        self.assertEqual(sorted(p.name for p in self.intake.glob("JOB-*")), before)

    def test_calculation_from_template_job_and_row_editing(self):
        r = self.client.post("/zakazka/JOB-2026-9002/kalkulacia/nova",
                             data={"mnozstvo": "4", "vzor": "JOB-2026-9001", "pracaEurH": ""}, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertIn("Skopírované z JOB-2026-9001", self.client.get("/zakazka/JOB-2026-9002").text)
        base = "/zakazka/JOB-2026-9002"
        r = self.client.post(f"{base}/pridaj/operacie", data={"diel": "Diel A", "proces": "Proces Z", "a": "10",
                                                              "b": "4", "polozkaPonuky": "Priame mzdy"})
        self.assertIn("Proces Z", r.text)
        self.client.post(f"{base}/pole/material/M1/kg", data={"hodnota": "25"})
        self.client.post(f"{base}/odober/nakup/N2")
        self.client.post(f"{base}/mnozstvo", data={"mnozstvo": "5"})
        self.assertIn("nie je nezáporné číslo", self.client.post(f"{base}/mnozstvo", data={"mnozstvo": "0"}).text)
        self.assertEqual(self.client.post(f"{base}/pole/operacie/O1/proces", data={"hodnota": "1"}).status_code, 404)
        k = json.loads((self.intake / "_eos" / "kalkulacie" / "JOB-2026-9002.json").read_text(encoding="utf-8"))
        self.assertEqual((k["mnozstvo"], k["material"][0]["kg"], [n["id"] for n in k["nakup"]]), (5.0, 25.0, ["N1"]))
        self.assertEqual(k["operacie"][-1]["id"], "O4")
        self.assertEqual(self.client.post(f"{base}/kalkulacia/nova", data={"mnozstvo": "1"}).status_code, 409)
        r = self.client.post("/zakazka/JOB-2026-9001/kalkulacia/nova", data={"mnozstvo": "1", "pracaEurH": "1"})
        self.assertEqual(r.status_code, 409)

    def test_empty_calculation_needs_valid_numbers(self):
        r = self.client.post("/zakazka/JOB-2026-9002/kalkulacia/nova", data={"mnozstvo": "0", "pracaEurH": "30"})
        self.assertEqual(r.status_code, 422)
        r = self.client.post("/zakazka/JOB-2026-9002/kalkulacia/nova", data={"mnozstvo": "3", "pracaEurH": "30"},
                             follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertIn("Zatiaľ bez operácií", self.client.get("/zakazka/JOB-2026-9002").text)

    def test_cross_site_posts_are_rejected(self):
        for h in ({"Origin": "https://zla-stranka.example"}, {"Sec-Fetch-Site": "cross-site"}):
            r = self.client.post("/zakazka/JOB-2026-9001/sadzba", data={"pracaEurH": "99"}, headers=h)
            self.assertEqual(r.status_code, 403, h)
        self.assertEqual(self.stored()["sadzby"]["pracaEurH"], 30.0)
        r = self.client.post("/zakazka/JOB-2026-9001/sadzba", data={"pracaEurH": "35"},
                             headers={"Origin": "http://127.0.0.1:8000", "Sec-Fetch-Site": "same-origin"})
        self.assertEqual((r.status_code, self.stored()["sadzby"]["pracaEurH"]), (200, 35.0))

    def test_status_board_split_reply_resolve_and_privacy(self):
        r = self.client.post("/stav", data={"autor": "robino", "pre": "marco", "typ": "otazka",
                                            "tema": "Hustota ocele", "text": "Z ktorého katalógu?"},
                             follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        (id_,) = [p.stem for p in self.status.glob("*.json")]
        self.client.post("/stav", data={"autor": "marco", "typ": "feedback", "text": "Z normy.", "odpovedNa": id_})
        odpoved = next(json.loads(p.read_text(encoding="utf-8")) for p in self.status.glob("*.json") if p.stem != id_)
        self.assertEqual((odpoved["autor"], odpoved["pre"], odpoved["tema"]), ("marco", "robino", "Re: Hustota ocele"))
        stranka = self.client.get("/stav").text
        marco, robino = stranka.split('id="h-robino"')
        self.assertIn("Hustota ocele", marco)
        self.assertNotIn("Hustota ocele", robino)
        self.assertIn("Z normy.", marco)
        self.assertIn('class="badge">1<', self.client.get("/").text)
        self.client.post(f"/stav/{id_}/vyriesit", data={"kto": "marco"})
        self.assertNotIn("Hustota ocele", self.client.get("/stav").text)
        self.assertIn("Hustota ocele", self.client.get("/stav?vsetky=1").text)
        r = self.client.post("/stav", data={"autor": "robino", "pre": "marco", "typ": "info", "tema": "x",
                                            "text": "Fiktívna zákazka sa posunie."})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(len(list(self.status.glob("*.json"))), 2)
        self.assertEqual(self.client.post("/stav/nieco/vyriesit", data={"kto": "marco"}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
