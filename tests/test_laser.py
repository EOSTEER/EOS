"""ADR-0036: čítanie DXF, výpočet ceny laserového rezania a stránka Laser.

Geometria aj sadzby sú fiktívne testovacie hodnoty, nie technické údaje.
Testy UI potrebujú voliteľné závislosti `ui`; bez nich sa preskočia.
"""
import json
import math
import tempfile
import unittest
from pathlib import Path

from scripts.calc import dxf as D
from scripts.calc import laser as L
from tests.validation_support import ROOT

try:
    from fastapi.testclient import TestClient

    from scripts.web.app import create_app
except ImportError:  # pragma: no cover - závisí od prostredia
    TestClient = None

FICTIONAL = {"source": "P", "reference": "fiktívna testovacia hodnota"}


def dxf(entities: list, units: int | None = 4) -> str:
    head = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", str(units), "0", "ENDSEC"] if units is not None else []
    body = ["0", "SECTION", "2", "ENTITIES"] + [str(x) for e in entities for x in e] + ["0", "ENDSEC", "0", "EOF"]
    return "\r\n".join(head + body)


def line(a, b, c, d):
    return ["0", "LINE", "10", a, "20", b, "11", c, "21", d]


def circle(x, y, r):
    return ["0", "CIRCLE", "10", x, "20", y, "40", r]


def lwpoly(vertices, closed=True):
    out = ["0", "LWPOLYLINE", "90", len(vertices), "70", 1 if closed else 0]
    for x, y, bulge in vertices:
        out += ["10", x, "20", y] + (["42", bulge] if bulge else [])
    return out


QUARTER = math.tan(math.pi / 8)  # bulge oblúka 90°
# Fiktívny diel: obrys s tromi vydutými oblúkmi R20, štyri diery a drážka s polkruhmi R6.
PART = [
    lwpoly([(0, 0, 0), (180, 0, 0), (180, 60, QUARTER), (200, 80, 0), (200, 120, QUARTER), (180, 140, 0), (20, 140, QUARTER), (0, 120, 0)]),
    circle(20, 20, 5.5), circle(160, 20, 5.5), circle(20, 120, 5.5), circle(100, 70, 22),
    lwpoly([(60, 30, 0), (140, 30, 1), (140, 42, 0), (60, 42, 1)]),
]
PART_LENGTH = 180 + 60 + 40 + 160 + 120 + 3 * (math.pi / 2 * 20) + 3 * 2 * math.pi * 5.5 + 2 * math.pi * 22 + 160 + 2 * math.pi * 6


def value(v):
    return {"value": v, **FICTIONAL}


def fictional_rates() -> dict:
    rates = L.empty_rates()
    rates["general"].update({k: value(v) for k, v in {
        "machineRateEurPerMin": 2, "rapidPerContourS": 0.6, "handlingPerPieceMin": 0.1, "partGapMm": 5,
        "netAreaFactor": 1.2, "bendEurPerBend": 1, "bendSetupEur": 10, "jobSetupEur": 15,
        "minimumOrderEur": 30, "markupPercent": 10, "vatPercent": 20}.items()})
    rates["materials"] = [{"id": "fikt-a", "name": "Fiktívny materiál A", "densityKgM3": value(8000),
                           "priceEurPerKg": value(1.5),
                           "thicknesses": [{"thicknessMm": 2, "cutSpeedMPerMin": 10, "pierceS": 0.3, **FICTIONAL}]}]
    return rates


MANUAL = {"cutLengthMm": 1000, "pierces": 4, "widthMm": 100, "heightMm": 50, "parts": 1, "netAreaMm2": 4000}


class DxfReadingTests(unittest.TestCase):
    def test_part_with_bulges_holes_and_slot(self):
        g = D.analyse(dxf(PART))
        self.assertAlmostEqual(g["cutLengthMm"], PART_LENGTH, places=6)
        self.assertEqual((g["pierces"], g["openContours"], g["parts"], g["holes"]), (6, 0, 1, 5))
        self.assertEqual(g["partRects"], [(200.0, 140.0)])
        self.assertEqual(g["warnings"], [])

    def test_lines_join_into_two_parts_and_open_arc_is_reported(self):
        square = [line(0, 0, 100, 0), line(100, 50, 100, 0), line(0, 50, 100, 50), line(0, 0, 0, 50)]
        rect = [line(200, 0, 250, 0), line(250, 0, 250, 40), line(250, 40, 200, 40), line(200, 40, 200, 0)]
        arc = ["0", "ARC", "10", 50, "20", 25, "40", 10, "50", 0, "51", 180]
        g = D.analyse(dxf(square + rect + [arc]))
        self.assertAlmostEqual(g["cutLengthMm"], 300 + 180 + math.pi * 10, places=6)
        self.assertEqual((g["pierces"], g["openContours"], g["parts"]), (3, 1, 2))
        self.assertAlmostEqual(g["netAreaMm2"], 7000, places=6)
        self.assertIn("nie je uzavretých", g["warnings"][0])

    def test_units_and_skipped_entities(self):
        g = D.analyse(dxf([circle(0, 0, 1), ["0", "INSERT", "2", "BLOK"], ["0", "TEXT", "1", "x"]], units=1))
        self.assertAlmostEqual(g["cutLengthMm"], 2 * math.pi * 25.4, places=6)  # palce → mm
        self.assertIn("INSERT ×1, TEXT ×1", g["warnings"][0])
        self.assertIn("rozložiť", g["warnings"][0])
        self.assertIn("predpokladajú sa mm", D.analyse(dxf([circle(0, 0, 1)], units=None))["warnings"][0])

    def test_geometry_checks_find_crossings_and_duplicates(self):
        bow = lwpoly([(0, 0, 0), (100, 100, 0), (100, 0, 0), (0, 100, 0)])
        cases = {"self-intersection": [bow], "contour-overlap": [circle(0, 0, 10), circle(15, 0, 10)],
                 "duplicate": [circle(0, 0, 10), circle(0, 0, 10)]}
        for code, entities in cases.items():
            with self.subTest(code=code):
                self.assertIn(code, [i["code"] for i in D.analyse(dxf(entities))["issues"]])
        self.assertAlmostEqual(D.analyse(dxf(cases["duplicate"]))["cutLengthMm"], 2 * math.pi * 10)
        self.assertEqual(D.analyse(dxf(PART))["featureSizesMm"], [11.0, 11.0, 11.0, 12.0, 44.0])

    def test_unreadable_files_raise_dxf_error(self):
        for text in ("AutoCAD Binary DXF\r\n\x1a\x00", "nie je to výkres", dxf([["0", "TEXT", "1", "x"]])):
            with self.subTest(text=text[:20]), self.assertRaises(D.DxfError):
                D.analyse(text)


class DxfLayerTests(unittest.TestCase):
    """Otázka 68: čo z DXF sa nereže, sa rozlišuje podľa názvov vrstiev z nastavení firmy (fiktívne vrstvy)."""

    @staticmethod
    def on(layer, entity):
        return entity[:2] + ["8", layer] + entity[2:]

    def drawing(self):
        return dxf([self.on("REZ", lwpoly([(0, 0, 0), (100, 0, 0), (100, 50, 0), (0, 50, 0)])),
                    self.on("OHYB", line(50, 0, 50, 50)), self.on("KOTY", line(0, -10, 100, -10))])

    def test_without_settings_everything_is_cut(self):
        a = D.analyse(self.drawing())
        self.assertAlmostEqual(a["cutLengthMm"], 300 + 50 + 100)
        self.assertEqual(a["bendLines"], 0)

    def test_cut_and_bend_layers(self):
        a = D.analyse(self.drawing(), layers={"rez": ["rez"], "ohyb": ["OHYB"]})
        self.assertAlmostEqual(a["cutLengthMm"], 300)                 # iba obrys; ohyb a kóty sa nerežú
        self.assertEqual((a["bendLines"], a["pierces"], a["openContours"]), (1, 1, 0))
        self.assertTrue(any("KOTY ×1" in w for w in a["warnings"]))
        only_bend = D.analyse(self.drawing(), layers={"rez": [], "ohyb": ["OHYB"]})
        self.assertAlmostEqual(only_bend["cutLengthMm"], 300 + 100)    # bez zoznamu rezu sa reže všetko okrem ohybu


class LaserCalculationTests(unittest.TestCase):
    def test_price_breakdown_follows_formula(self):
        # Ručný prepočet: čas 0,1 + 0,02 + 0,04 + 0,1 = 0,26 min/ks; plech 110 × 60 mm × 2 mm × 8000 = 0,1056 kg/ks.
        r = L.calculate(MANUAL, fictional_rates(), "fikt-a", 2, 10, bends=2)
        self.assertTrue(r["ok"])
        lines = {x["key"]: x["eur"] for x in r["lines"]}
        self.assertAlmostEqual(r["time"]["perPieceMin"], 0.26)
        self.assertAlmostEqual(lines["laser"], 0.26 * 2 * 10)
        self.assertAlmostEqual(lines["material"], 0.1056 * 1.5 * 10)
        self.assertAlmostEqual(lines["bends"], 2 * 1 * 10)
        self.assertAlmostEqual(r["costEur"], 26.784)
        self.assertAlmostEqual(lines["commercial"], 2.6784)  # prirážka 10 % z nákladu
        self.assertAlmostEqual(lines["bendSetup"] + lines["setup"], 25)
        self.assertAlmostEqual(r["totalEur"], 54.4624)
        self.assertAlmostEqual(r["totalWithVatEur"], 54.4624 * 1.2)
        self.assertTrue(all(u["source"] == "P" for u in r["used"]))

    def test_net_area_usage_needs_known_area(self):
        """Otázka 60: predvolene netto plocha × koeficient; bez známej plochy sa netto nepočíta (nie 0 kg)."""
        self.assertEqual(L.DEFAULT_USAGE, "net")
        r = L.calculate(dict(MANUAL, netAreaMm2=0.0), fictional_rates(), "fikt-a", 2, 10, usage="net")
        self.assertFalse(r["ok"])
        self.assertIn("Netto plocha", r["missing"][0])
        ok = L.calculate(dict(MANUAL, netAreaMm2=5000.0), fictional_rates(), "fikt-a", 2, 10, usage="net")
        self.assertAlmostEqual(ok["areaMm2PerPiece"], 5000 * 1.2)

    def test_markup_and_margin_differ(self):
        rates = fictional_rates()
        rates["general"]["marginPercent"] = value(10)
        margin = L.calculate(MANUAL, rates, "fikt-a", 2, 10, bends=2, commercial="margin")
        self.assertAlmostEqual(margin["totalEur"], 26.784 / 0.9 + 25)  # marža 10 % = predaj ÷ 0,9
        rates["general"]["marginPercent"] = value(100)
        self.assertEqual(L.calculate(MANUAL, rates, "fikt-a", 2, 10, commercial="margin")["missing"],
                         ["Cieľová marža (musí byť menej ako 100 %)"])

    def test_external_supplier_price(self):
        offer = {"supplier": "Fiktívny dodávateľ", "unitPriceEur": 2, "oneOffEur": 5, **FICTIONAL}
        r = L.calculate_external(offer, fictional_rates(), 10, bends=1)
        self.assertAlmostEqual(r["costEur"], 2 * 10 + 5 + 1 * 1 * 10)
        self.assertAlmostEqual(r["totalEur"], 35 * 1.1 + 10 + 15)
        self.assertEqual(L.calculate_external({**offer, "source": None}, fictional_rates(), 10)["missing"][0],
                         "Cena za kus – Fiktívny dodávateľ")

    def test_minimum_order_and_net_area_usage(self):
        r = L.calculate(MANUAL, fictional_rates(), "fikt-a", 2, 1)
        self.assertEqual(r["lines"][-1]["key"], "minimum")
        self.assertAlmostEqual(r["totalEur"], 30)
        net = L.calculate(MANUAL, fictional_rates(), "fikt-a", 2, 1, usage="net")
        self.assertAlmostEqual(net["areaMm2PerPiece"], 4800)

    def test_value_without_source_is_not_used(self):
        rates = fictional_rates()
        rates["general"]["machineRateEurPerMin"]["source"] = None
        rates["materials"][0]["thicknesses"][0]["source"] = None
        r = L.calculate(MANUAL, rates, "fikt-a", 2, 10)
        self.assertFalse(r["ok"])
        self.assertEqual(r["missing"], ["Rýchlosť rezu – Fiktívny materiál A 2 mm", "Čas prepichu – Fiktívny materiál A 2 mm",
                                        "Sadzba stroja"])
        rates["general"]["jobSetupEur"]["source"] = None  # chýbajúce obchodné sadzby sa ukážu naraz
        self.assertIn("Príprava zákazky", L.calculate(MANUAL, rates, "fikt-a", 2, 10)["missing"])
        self.assertEqual(L.calculate(MANUAL, rates, "fikt-a", 3, 1)["missing"], ["hrúbka 3 mm pre Fiktívny materiál A"])

    def test_rates_file_format(self):
        self.assertEqual(L.format_errors(fictional_rates()), [])
        bad = fictional_rates()
        bad["general"]["markupPercent"]["source"] = "X"
        bad["materials"][0]["thicknesses"].append(dict(bad["materials"][0]["thicknesses"][0]))
        self.assertTrue(any("markupPercent" in e for e in L.format_errors(bad)))
        bad["general"]["markupPercent"]["source"] = "P"
        self.assertEqual(L.format_errors(bad), ["materials/fikt-a: hrúbka sa opakuje"])


@unittest.skipIf(TestClient is None, "UI závislosti nie sú nainštalované (pip install -e .[ui])")
class LaserPageTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.intake = Path(self._tmp.name)
        self.client = TestClient(create_app(ROOT, self.intake, self.intake / "spravy"))
        self.rates = self.intake / "_eos" / "laser" / "sadzby.json"

    def tearDown(self):
        self._tmp.cleanup()

    def write_rates(self):
        self.rates.parent.mkdir(parents=True)
        self.rates.write_text(json.dumps(fictional_rates(), ensure_ascii=False), encoding="utf-8")

    def test_without_rates_page_explains_and_still_reads_geometry(self):
        self.assertIn("Sadzby ešte nie sú vyplnené", self.client.get("/laser").text)
        r = self.client.post("/laser", files={"subor": ("diel.dxf", dxf(PART).encode())}, data={"kusov": "1"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(f'value="{PART_LENGTH:.1f}"'.replace(".", ","), r.text)
        self.assertIn('class="laser-bed"', r.text)
        self.assertNotIn(str(self.intake), r.text)
        self.assertFalse(any(self.intake.rglob("*.dxf")))  # výkres sa neukladá

    def test_dxf_upload_prices_job_and_lists_sources(self):
        self.write_rates()
        r = self.client.post("/laser", files={"subor": ("diel.dxf", dxf(PART).encode())},
                             data={"material": "fikt-a", "hrubka": "2", "kusov": "10", "ohyby": "0", "spotreba": "bbox"})
        self.assertIn("Spolu bez DPH", r.text)
        self.assertIn("fiktívna testovacia hodnota", r.text)
        manual = self.client.post("/laser", data={"material": "fikt-a", "hrubka": "2", "kusov": "10", "ohyby": "2",
                                                  "dlzka": "1000", "prepichy": "4", "sirka": "100", "vyska": "50", "dielov": "1"})
        self.assertIn("54,46 €", manual.text)
        self.assertIn("návrh", manual.text)

    def test_bad_dxf_and_bad_number_are_reported(self):
        self.write_rates()
        r = self.client.post("/laser", files={"subor": ("x.dxf", b"nie je to vykres")}, data={"kusov": "1"})
        self.assertIn("nevyzerá ako DXF", r.text)
        r = self.client.post("/laser", data={"dlzka": "-5", "kusov": "1"})
        self.assertIn("nezáporné číslo", r.text)

    def test_profiles_save_new_versions_with_sources(self):
        r = self.client.post("/laser/sadzby/novy", data={"name": "Fiktívny stroj", "kind": "internal", "kto": "test"},
                             follow_redirects=False)
        self.assertEqual(r.headers["location"], "/laser/sadzby?profil=fiktivny-stroj")
        form = {f"g-{k}-value": "1" for k in L.GENERAL} | {f"g-{k}-source": "P" for k in L.GENERAL}
        form |= {"profil": "fiktivny-stroj", "kto": "test", "m-new-name": "Fiktívny materiál B",
                 "m-new-density-value": "7000,5", "m-new-density-source": "L", "m-new-price-value": "2",
                 "m-new-price-source": "V"}
        self.assertEqual(self.client.post("/laser/sadzby", data=form, follow_redirects=False).status_code, 303)
        folder = self.intake / "_eos" / "laser" / "profily" / "fiktivny-stroj"
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["v0001.json", "v0002.json"])
        saved = json.loads((folder / "v0002.json").read_text(encoding="utf-8"))
        self.assertEqual((saved["materials"][0]["id"], saved["materials"][0]["densityKgM3"]["value"], saved["profile"]["version"]),
                         ("fiktivny-material-b", 7000.5, 2))
        self.assertEqual(json.loads((folder / "v0001.json").read_text(encoding="utf-8"))["materials"], [])  # stará verzia ostala
        form |= {"m-0-name": "Fiktívny materiál B", "m-0-id": "fiktivny-material-b", "m-0-t-new-thickness": "3",
                 "m-0-t-new-speed": "0", "m-new-name": ""}
        r = self.client.post("/laser/sadzby", data=form)
        self.assertEqual(r.status_code, 422)
        self.assertIn("kladné čísla", r.text)
        self.assertEqual(len(list(folder.iterdir())), 2)

    def test_legacy_rates_file_becomes_first_profile_version(self):
        self.write_rates()
        self.assertIn("Predvolený profil", self.client.get("/laser/sadzby").text)
        self.assertTrue((self.intake / "_eos" / "laser" / "profily" / "predvoleny" / "v0001.json").is_file())


class JobTotalTests(unittest.TestCase):
    """Otázka 71: príprava a minimum raz za celú zákazku, rozložené do cien dielov (fiktívne čísla)."""

    @staticmethod
    def part(var, qty, setup=10.0, minimum=0.0):
        lines = [{"key": "laser", "eur": var}, {"key": "setup", "eur": setup}]
        return {"ok": True, "lines": lines, "quantity": qty, "setupEur": setup, "minimumEur": minimum,
                "totalEur": var + setup, "perPieceEur": (var + setup) / qty}

    def test_setup_once_and_spread_by_share(self):
        r = L.job_total({"a": self.part(30, 3), "b": self.part(10, 1), "c": None, "d": {"ok": False}})
        self.assertEqual((r["setupEur"], r["surchargeEur"], r["totalEur"], r["setupsDiffer"]), (10, 0, 50, False))
        self.assertAlmostEqual(r["parts"]["a"]["totalEur"], 37.5)
        self.assertAlmostEqual(r["parts"]["a"]["perPieceEur"], 12.5)
        self.assertAlmostEqual(r["parts"]["b"]["totalEur"], 12.5)
        self.assertNotIn("c", r["parts"])

    def test_minimum_once_and_highest_setup_when_profiles_differ(self):
        r = L.job_total({"a": self.part(5, 1, setup=10, minimum=40), "b": self.part(5, 1, setup=20, minimum=30)})
        self.assertEqual((r["setupEur"], r["minimumEur"], r["surchargeEur"], r["totalEur"]), (20, 40, 10, 40))
        self.assertTrue(r["setupsDiffer"])
        self.assertAlmostEqual(sum(x["totalEur"] for x in r["parts"].values()), 40)

    def test_no_priced_parts(self):
        self.assertEqual(L.job_total({"a": None})["ok"], False)
