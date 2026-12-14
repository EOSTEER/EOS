"""ADR-0034: parametre a vzorce so zdrojom, prepočet kalkulácie, opravy, scenáre a presnosť.

Všetky hodnoty, vzorce a zdroje sú fiktívne. Testy overujú mechaniku, nie technické hodnoty.
"""
import tempfile
import unittest
from pathlib import Path

from scripts.calc import kalkulacia as K
from scripts.calc import parametre as PR
from scripts.calc import vzorce as V
from scripts.calc import zdrojovy_vypocet as Z
from tests.test_kalkulacia import fiktivna_kalkulacia

ZDROJ_A = {"trieda": "N", "citacia": "Fiktívna norma A"}
ZDROJ_B = {"trieda": "P", "citacia": "Fiktívna prax B"}


def fiktivne_parametre() -> dict:
    p = PR.prazdne()
    p = PR.pridaj_parameter(p, id_="koef", nazov="Fiktívny koeficient", jednotka="x", hodnota=2.0,
                            zdroj=ZDROJ_A, kto="robino")
    p = PR.pridaj_alternativu(p, "koef", 3.0, ZDROJ_B, kto="robino")
    p = PR.pridaj_vzorec(p, id_="obsah", nazov="Fiktívny obsah", vyraz="a * b * koef", jednotka="kg",
                         vstupy={"a": "rozmer A", "b": "rozmer B"}, zdroj=ZDROJ_A, kto="robino")
    p = PR.pridaj_vzorec(p, id_="cas_lin", nazov="Fiktívny čas", vyraz="1 + koef * a", jednotka="min",
                         vstupy={"a": "rozmer A"}, zdroj=ZDROJ_B, kto="robino")
    return p


def kalkulacia_so_vzorcami() -> dict:
    k = fiktivna_kalkulacia()
    k["material"][0]["vypocet"] = {"vzorec": "obsah", "vstupy": {"a": 2.0, "b": 2.5}, "nasobok": 1}
    k["operacie"][0]["vypocet"] = {"vzorec": "cas_lin", "vstupy": {"a": 10.0}}
    return Z.prepocitaj(k, fiktivne_parametre())[0]


class VzorceTests(unittest.TestCase):
    def test_evaluates_and_substitutes(self):
        self.assertEqual(V.vyhodnot("a * (b + 1) / 2", {"a": 4, "b": 2}), 6.0)
        self.assertEqual(V.vyhodnot("max(a, 1)", {"a": 0.5}), 1.0)
        self.assertEqual(V.premenne("pi / 4 * d ** 2 * l"), {"d", "l"})
        text, cisla = V.dosadene("1 + k * (a - b)", {"k": 0.5, "a": 3, "b": 1})
        self.assertEqual(text, "1 + k · (a − b)")
        self.assertEqual(cisla, "1 + 0,5 · (3 − 1)")

    def test_rejects_code_and_missing_values(self):
        for vyraz in ["__import__('os')", "a.b", "a[0]", "open('x')", "lambda: 1", "'text'", "a if b else c", ""]:
            with self.subTest(vyraz=vyraz), self.assertRaises(V.ChybaVzorca):
                V.vyhodnot(vyraz, {"a": 1, "b": 1, "c": 1})
        with self.assertRaises(V.ChybaVzorca):
            V.vyhodnot("a * b", {"a": 1})
        with self.assertRaises(V.ChybaVzorca):
            V.vyhodnot("a / b", {"a": 1, "b": 0})


class ParametreTests(unittest.TestCase):
    def test_valid_store_roundtrip_and_semantic_errors(self):
        p = fiktivne_parametre()
        self.assertEqual(PR.chyby(p), [])
        with tempfile.TemporaryDirectory() as d:
            cesta = Path(d) / "parametre.json"
            PR.uloz(cesta, p)
            self.assertEqual(PR.nacitaj(cesta), p)
        zly = fiktivne_parametre()
        zly["vzorce"][0]["vyraz"] = "a * nezname"
        self.assertTrue(any("nezname" in c for c in PR.chyby(zly)))
        zly = fiktivne_parametre()
        zly["parametre"][0]["zdroj"]["trieda"] = "X"
        self.assertTrue(PR.chyby(zly))

    def test_change_requires_reason_and_keeps_history(self):
        p = fiktivne_parametre()
        for kto, dovod in [("robino", ""), ("", "dôvod")]:
            with self.subTest(kto=kto, dovod=dovod), self.assertRaises(ValueError):
                PR.nastav(p, "koef", 5.0, kto=kto, dovod=dovod)
        n = PR.nastav(p, "koef", 5.0, kto="marco", dovod="nové meranie", zdroj=ZDROJ_B)
        posledna = PR.parameter(n, "koef")["historia"][-1]
        self.assertEqual((posledna["kto"], posledna["dovod"]), ("marco", "nové meranie"))
        self.assertEqual(posledna["povodne"]["hodnota"], 2.0)
        self.assertEqual(PR.parameter(p, "koef")["hodnota"], 2.0)  # pôvodný slovník bez zmeny

    def test_proposals_have_sources_and_formula_brings_its_parameters(self):
        """Návrhy z MET-001: každý so zdrojom, prevzatie zapíše históriu, vzorec si prevezme svoje hodnoty."""
        n = PR.navrhy()
        for x in n["parametre"] + n["vzorce"]:
            with self.subTest(x=x["id"]):
                self.assertIn(x["zdroj"]["trieda"], PR.TRIEDY)
                self.assertTrue(x["zdroj"]["citacia"].strip())
        p = PR.prevezmi_navrh(PR.prazdne(), "hmotnost_jakel_tepla", kto="robino")
        self.assertEqual(PR.chyby(p), [])
        self.assertTrue({"hustota_ocel", "jakel_10210_ro_koef", "jakel_10210_ri_koef"} <= {x["id"] for x in p["parametre"]})
        self.assertTrue(all(x["historia"] for x in p["parametre"] + p["vzorce"]))
        self.assertTrue(PR.je_odhad(p, "hmotnost_jakel_tepla"))
        self.assertIs(PR.prevezmi_navrh(p, "hustota_ocel", kto="robino"), p)      # už existuje, nič sa nemení
        with self.assertRaises(KeyError):
            PR.prevezmi_navrh(p, "nic", kto="robino")

    def test_switching_alternative_keeps_both_values(self):
        n = PR.pouzi_alternativu(fiktivne_parametre(), "koef", 0, kto="marco", dovod="platí prax")
        x = PR.parameter(n, "koef")
        self.assertEqual((x["hodnota"], x["zdroj"]), (3.0, ZDROJ_B))
        self.assertEqual(x["alternativy"], [{"hodnota": 2.0, "zdroj": ZDROJ_A}])


class ZdrojovyVypocetTests(unittest.TestCase):
    def test_rows_follow_formula_and_parameter_change(self):
        k = kalkulacia_so_vzorcami()
        self.assertEqual(k["material"][0]["kg"], 10.0)        # 2 · 2,5 · 2
        self.assertEqual(k["operacie"][0]["casNaKusMin"], 21.0)  # 1 + 2 · 10
        self.assertEqual(K.chyby_formatu(k), [])
        p = PR.nastav(fiktivne_parametre(), "koef", 3.0, kto="marco", dovod="test")
        n, chyby = Z.prepocitaj(k, p, zapis="parameter koef")
        self.assertEqual(chyby, [])
        self.assertEqual((n["material"][0]["kg"], n["operacie"][0]["casNaKusMin"]), (15.0, 31.0))
        self.assertEqual(len(n["zmeny"]), 2)

    def test_breakdown_shows_formula_values_and_sources(self):
        r = Z.rozpis(kalkulacia_so_vzorcami(), fiktivne_parametre())["material.M1"]["vzorec"]
        self.assertEqual(r["text"], "a · b · koef")
        self.assertEqual(r["cisla"], "2 · 2,5 · 2")
        self.assertEqual(r["hodnota"], 10.0)
        self.assertEqual([x["zdroj"] for x in r["parametre"]], [ZDROJ_A])

    def test_override_wins_until_cancelled(self):
        p = fiktivne_parametre()
        with self.assertRaises(ValueError):
            Z.oprav(kalkulacia_so_vzorcami(), "material", "M1", 12.0, dovod=" ", kto="marco")
        k = Z.oprav(kalkulacia_so_vzorcami(), "material", "M1", 12.0, dovod="iný polotovar", kto="marco")
        self.assertEqual(K.chyby_formatu(k), [])
        self.assertEqual(Z.prepocitaj(k, PR.nastav(p, "koef", 9.0, kto="marco", dovod="x"))[0]["material"][0]["kg"], 12.0)
        self.assertEqual(Z.zrus_opravu(k, p, "material", "M1")["material"][0]["kg"], 10.0)

    def test_scenarios_compare_alternative_values(self):
        s = Z.scenare(kalkulacia_so_vzorcami(), fiktivne_parametre())
        self.assertEqual([x["id"] for x in s], ["koef"])
        akt, alt = s[0]["moznosti"]
        self.assertTrue(akt["aktualna"])
        # koef 2 → 3: materiál +5 kg × 2 €/kg = +10 €, čas O1 +10 min × 2 ks × 30 €/h = +10 €
        self.assertEqual(alt["rozdiel"], 20.0)

    def test_job_choice_of_alternative_value(self):
        """Otázka 50: predvolene hodnota firmy (kniha/norma), pri zákazke voľba praxe s dôvodom, len pre túto zákazku."""
        k, p = kalkulacia_so_vzorcami(), fiktivne_parametre()
        zaklad = K.vypocitaj(Z.prepocitaj(k, p)[0])["spolu"]
        with self.assertRaises(ValueError):
            Z.zvol_hodnotu(k, p, "koef", 1, dovod="", kto="marco")
        with self.assertRaises(KeyError):
            Z.zvol_hodnotu(k, p, "koef", 5, dovod="x", kto="marco")
        z = Z.zvol_hodnotu(k, p, "koef", 1, dovod="fiktívna prax", kto="marco")
        self.assertEqual(K.chyby_formatu(z), [])
        self.assertEqual(z["volbyParametrov"]["koef"]["hodnota"], 3.0)
        self.assertEqual(K.vypocitaj(z)["spolu"], zaklad + 20.0)          # riadky so vzorcom prepočítané
        self.assertEqual(K.vypocitaj(Z.prepocitaj(z, p)[0])["spolu"], zaklad + 20.0)  # voľba platí aj po prepočte
        s = Z.scenare(z, p)[0]
        self.assertEqual([(m["predvolena"], m["aktualna"]) for m in s["moznosti"]], [(True, False), (False, True)])
        self.assertEqual(s["preZakazku"]["dovod"], "fiktívna prax")
        rozpis = next(r for r in Z.rozpis(z, p).values() if r.get("vzorec"))
        self.assertTrue(any(x["preZakazku"] and x["hodnota"] == 3.0 for x in rozpis["vzorec"]["parametre"]))
        spat = Z.zvol_hodnotu(z, p, "koef", 0, dovod="", kto="")
        self.assertNotIn("volbyParametrov", spat)
        self.assertEqual(K.vypocitaj(spat)["spolu"], zaklad)
        self.assertEqual([x["pole"] for x in spat["zmeny"] if x["pole"].startswith("volby")], ["volbyParametrov.koef"] * 2)
        self.assertEqual(Z.prepocitaj(k, p)[0]["material"][0]["kg"], k["material"][0]["kg"])  # iná zákazka bez zmeny

    def test_book_value_stays_proposal_until_compared_with_source(self):
        """Otázka 47: hodnota zo zdroja N alebo L je návrh, kým ju niekto neporovná so zdrojom; zmena hodnoty to zruší."""
        p = fiktivne_parametre()
        x = PR.parameter(p, "koef")
        x["zdroj"] = {"trieda": "L", "citacia": "fiktívna kniha"}
        self.assertTrue(PR.neoverena_hodnota(x))
        with self.assertRaises(ValueError):
            PR.nastav_overenie(p, "koef", "porovnané", kto="", dovod="x")
        o = PR.nastav_overenie(p, "koef", "porovnané s fiktívnou tabuľkou", kto="marco", dovod="overenie")
        self.assertFalse(PR.neoverena_hodnota(PR.parameter(o, "koef")))
        self.assertEqual(PR.chyby(o), [])
        rozpis = next(r for r in Z.rozpis(kalkulacia_so_vzorcami(), p).values() if r.get("vzorec"))
        self.assertTrue(any(y["navrh"] for y in rozpis["vzorec"]["parametre"]))
        zmenena = PR.nastav(o, "koef", 2.5, kto="marco", dovod="nová hodnota")
        self.assertTrue(PR.neoverena_hodnota(PR.parameter(zmenena, "koef")))

    def test_repeated_overrides_suggest_formula_change(self):
        p = fiktivne_parametre()
        kalk = [Z.oprav(kalkulacia_so_vzorcami(), "material", "M1", 12.0, dovod=f"dôvod {i}", kto="marco")
                for i in range(p["nastavenia"]["prahNavrhuVzorca"])]
        self.assertEqual(Z.navrhy_zmeny_vzorca(kalk[:-1], p), [])
        navrh = Z.navrhy_zmeny_vzorca(kalk, p)[0]
        self.assertEqual((navrh["vzorec"], navrh["pocet"]), ("obsah", len(kalk)))
        self.assertAlmostEqual(navrh["priemernyPomer"], 1.2)

    def test_actual_time_measures_formula_not_override(self):
        p = fiktivne_parametre()
        k = Z.zapis_skutocnost(kalkulacia_so_vzorcami(), "O1", 28.0)
        k = Z.oprav(k, "operacie", "O1", 30.0, dovod="skúsenosť", kto="marco")
        k = Z.zapis_skutocnost(k, "O2", 20.0)
        self.assertEqual(K.chyby_formatu(k), [])
        vysledok = {x["vzorec"]: x for x in Z.presnost([k], p)}
        self.assertAlmostEqual(vysledok["cas_lin"]["priemer"], (21 - 28) / 28)
        self.assertAlmostEqual(vysledok[""]["priemer"], (30 - 20) / 20)
        with self.assertRaises(ValueError):
            Z.zapis_skutocnost(k, "O1", -1.0)

    def test_impact_lists_changed_jobs_only(self):
        p = fiktivne_parametre()
        nove = PR.nastav(p, "koef", 3.0, kto="marco", dovod="x")
        bez = fiktivna_kalkulacia()
        bez["jobRef"] = "JOB-2026-9002"
        d = Z.dopad([kalkulacia_so_vzorcami(), bez], p, nove)
        self.assertEqual([(x["jobRef"], x["rozdiel"]) for x in d], [("JOB-2026-9001", 20.0)])


if __name__ == "__main__":
    unittest.main()
