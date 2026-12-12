"""ADR-0039: zakrytie rohovej pečiatky pred AI. Výkresy sú fiktívne (jednofarebné strany), API nahrádza náhradný klient.

Potrebuje `.[pdf]` (pypdfium2, Pillow); bez neho sa testy preskočia.
"""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import job_intake
from scripts.ai import vytazenie_vykresu as VV
from scripts.web.sklad import Sklad
from tests.test_vytazenie_vykresu import VSTUP_AI, FiktivnyKlient

try:
    import pypdfium2  # noqa: F401
    from PIL import Image

    from scripts.ai import zakrytie as ZK
except ImportError:  # pragma: no cover - závisí od prostredia
    ZK = None

JOB = "JOB-2026-9001"


def pdf_strany(farby=("red", "blue"), velkost=(842, 595)) -> bytes:
    """Fiktívny výkres A4 na šírku (842 × 595 bodov), každá strana inej farby."""
    strany = [Image.new("RGB", velkost, f) for f in farby]
    out = io.BytesIO()
    strany[0].save(out, "PDF", resolution=72, save_all=True, append_images=strany[1:])
    return out.getvalue()


def png(data: bytes):
    return Image.open(io.BytesIO(data)).convert("RGB")


@unittest.skipIf(ZK is None, "zakrytie potrebuje .[pdf] (pypdfium2, Pillow)")
class ZakrytieTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        job_intake.cmd_new(JOB, "Fiktívna zákazka", "test-suite", intake=self.intake, ai_allowed=True)
        self.sklad = Sklad(self.intake)
        self.subor = self.sklad.uloz_podklad(JOB, "vykresy", "zostava.pdf", pdf_strany())
        self.enterContext(patch.dict(os.environ, {"EOS_ZAKRYTIE_PECIATKY": "1"}))

    def tearDown(self):
        self._tmp.cleanup()

    def test_default_area_is_bottom_right_and_is_filled_in_the_image(self):
        z = ZK.zaznam_suboru(self.sklad, JOB, self.subor)
        self.assertEqual(len(z["strany"]), 2)
        x0, y0, x1, y1 = z["strany"][0]["oblasti"][0]
        self.assertEqual((x1, y1), (1.0, 1.0))
        self.assertAlmostEqual(x0, 1 - 200 * 72 / 25.4 / 842, places=3)    # 200 mm od pravého okraja
        self.assertAlmostEqual(y0, 1 - 80 * 72 / 25.4 / 595, places=3)     # 80 mm od dolného okraja
        obr = png(ZK.vykresli(self.sklad.cesta_suboru(JOB, self.subor).read_bytes(), 1, z["strany"][0]["oblasti"], 800))
        w, h = obr.size
        self.assertEqual(obr.getpixel((w - 5, h - 5)), (0, 0, 0))           # pečiatka zakrytá
        self.assertGreater(obr.getpixel((5, 5))[0], 200)                    # zvyšok strany (červená) ostal
        self.assertLessEqual(max(obr.size), 800)

    def test_nothing_goes_to_ai_without_confirmation_and_only_images_after_it(self):
        klient = FiktivnyKlient(VSTUP_AI)
        with self.assertRaises(VV.ChybaVytazenia) as e:
            VV.vytaz(self.sklad, JOB, klient, vyrezy=False)
        self.assertIn("nie je potvrdené", str(e.exception))
        self.assertEqual(klient.poziadavky, [])
        with self.assertRaises(ZK.ChybaZakrytia):
            ZK.potvrd(self.sklad, JOB, self.subor, " ")                     # bez mena sa nepotvrdí
        ZK.potvrd(self.sklad, JOB, self.subor, "marco")
        VV.vytaz(self.sklad, JOB, klient, vyrezy=False)
        obsah = klient.poziadavky[0]["messages"][0]["content"]
        self.assertEqual([b["type"] for b in obsah if b["type"] != "text"], ["image", "image"])
        self.assertNotIn("document", json.dumps(klient.poziadavky[0]))
        pdf = self.sklad.cesta_suboru(JOB, self.subor).read_bytes()
        self.assertNotIn(__import__("base64").b64encode(pdf).decode()[:200], json.dumps(klient.poziadavky[0]))
        self.assertEqual(ZK.chyby(ZK.nacitaj(self.sklad, JOB)), [])

    def test_changed_areas_or_file_cancel_confirmation(self):
        ZK.potvrd(self.sklad, JOB, self.subor, "marco")
        ZK.nastav_oblasti(self.sklad, JOB, self.subor, 2, [[0.0, 0.0, 0.3, 0.2], [0.7, 0.8, 1.0, 1.0]])
        self.assertFalse(ZK.potvrdene(self.sklad, JOB, self.subor))
        self.assertEqual(len(ZK.nacitaj(self.sklad, JOB)["subory"][self.subor]["strany"][1]["oblasti"]), 2)
        ZK.potvrd(self.sklad, JOB, self.subor, "marco")
        for zle in ([[0.5, 0.5, 0.4, 0.6]], [[0, 0, 1.2, 1]]):
            with self.subTest(zle=zle), self.assertRaises(ZK.ChybaZakrytia):
                ZK.nastav_oblasti(self.sklad, JOB, self.subor, 1, zle)
        # nová verzia toho istého súboru (iný SHA-256): potvrdenie neplatí
        (self.intake / JOB / self.subor).write_bytes(pdf_strany(("green",)))
        job_intake.cmd_scan(self.intake / JOB)
        self.assertFalse(ZK.potvrdene(self.sklad, JOB, self.subor))
        self.assertEqual(len(ZK.zaznam_suboru(self.sklad, JOB, self.subor)["strany"]), 1)
        with self.assertRaises(ZK.ChybaZakrytia):
            ZK.strany_pre_ai(self.sklad, JOB, self.subor)

    def test_ui_waits_for_confirmation_then_reads_drawing(self):
        try:
            from fastapi.testclient import TestClient
            from scripts.web.app import create_app
        except ImportError:
            self.skipTest("UI závislosti nie sú nainštalované (pip install -e .[ui])")
        klient = FiktivnyKlient(VSTUP_AI)
        client = TestClient(create_app(Path(VV.ROOT), self.intake, self.intake / "spravy",
                                       vytazenie_klient=lambda: klient, vytazenie_synchronne=True))
        r = client.post(f"/zakazka/{JOB}/podklady", data={"priecinok": "vykresy"},
                        files=[("subory", ("dalsi.pdf", pdf_strany(("white",)), "application/pdf"))])
        self.assertLess(r.status_code, 400)
        stranka = client.get(f"/zakazka/{JOB}").text
        self.assertIn("Čaká na potvrdenie zakrytia pečiatky", stranka)
        self.assertIn("Pečiatka je zakrytá – potvrdiť", stranka)
        self.assertEqual(klient.poziadavky, [])
        nahlad = client.get(f"/zakazka/{JOB}/zakrytie/nahlad", params={"subor": self.subor, "strana": 1})
        self.assertEqual((nahlad.status_code, nahlad.headers["content-type"]), (200, "image/png"))
        self.assertEqual(client.get(f"/zakazka/{JOB}/zakrytie/nahlad", params={"subor": "ine/x.pdf"}).status_code, 404)
        r = client.post(f"/zakazka/{JOB}/zakrytie/oblasti", data={"subor": self.subor, "strana": "1", "akcia": "pridat",
                                                                    "o0-x0": "60", "o0-y0": "70", "o0-x1": "100", "o0-y1": "100"},
                        follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        self.assertEqual(len(ZK.nacitaj(self.sklad, JOB)["subory"][self.subor]["strany"][0]["oblasti"]), 2)
        for f in VV.vykresy_zakazky(self.sklad.zakazka(JOB)):
            client.post(f"/zakazka/{JOB}/zakrytie/potvrdit", data={"subor": f["path"], "kto": "marco"})
        self.assertEqual(len(klient.poziadavky), 2)                          # oba výkresy po potvrdení
        self.assertIn("Návrh pripravený", client.get(f"/zakazka/{JOB}").text)
