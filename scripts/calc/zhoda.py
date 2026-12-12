"""Zhoda návrhu ceny z EOS so schválenou cenou ponuky (ADR-0040, spoločný dotazník otázka 4).

Čistá funkcia nad ponukami z ``scripts/prevadzka``. Schválená cena = súčet položiek ponuky, ktorú
človek odoslal alebo uzavrel. Ponuka bez pôvodného návrhu EOS sa počíta ako mimo rozmedzia.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

# Kritérium Marca (otázka 4): nie technické hodnoty, ale rozhodnutie, kedy EOS nahradí Excel.
PODIEL_MIN = 0.95
ODCHYLKA_MAX = 0.05
OBDOBIE_DNI = 90
SCHVALENE = ("sent", "accepted", "rejected")


def _den(text: str | None) -> date | None:
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).date()
    except ValueError:
        return None


def schvalena_cena(q: dict) -> float:
    return round(sum((i.get("qty") or 0) * (i.get("unitPrice") or 0) for i in q.get("items") or []), 2)


def vyhodnot(ponuky: list[dict], dnes: date | None = None) -> dict:
    dnes = dnes or date.today()
    od = dnes - timedelta(days=OBDOBIE_DNI)
    riadky = []
    for q in ponuky:
        den = _den(q.get("createdAt"))
        if q.get("status") not in SCHVALENE or den is None or den < od:
            continue
        schvalena = schvalena_cena(q)
        navrh = (q.get("eosProposal") or {}).get("totalEur")
        odchylka = None if navrh is None or schvalena <= 0 else (navrh - schvalena) / schvalena
        riadky.append({"id": q.get("id"), "number": q.get("number"), "den": den.isoformat(), "schvalena": schvalena,
                       "navrh": navrh, "odchylka": odchylka,
                       "vRozmedzi": odchylka is not None and abs(odchylka) <= ODCHYLKA_MAX + 1e-9})
    riadky.sort(key=lambda r: r["den"])
    v_rozmedzi = sum(r["vRozmedzi"] for r in riadky)
    podiel = v_rozmedzi / len(riadky) if riadky else None
    najstarsia = date.fromisoformat(riadky[0]["den"]) if riadky else None
    pokryte_dni = (dnes - najstarsia).days if najstarsia else 0
    return {"riadky": riadky, "pocet": len(riadky), "vRozmedzi": v_rozmedzi,
            "bezNavrhu": sum(r["navrh"] is None for r in riadky), "podiel": podiel, "pokryteDni": pokryte_dni,
            "splnene": podiel is not None and podiel >= PODIEL_MIN and pokryte_dni >= OBDOBIE_DNI,
            "kriterium": {"podielMin": PODIEL_MIN, "odchylkaMax": ODCHYLKA_MAX, "obdobieDni": OBDOBIE_DNI}}
