"""Bezpečné vyhodnotenie vzorcov uložených ako údaje (ADR-0034, MET-001).

Vzorec je text, napr. ``t * s * d * hustota_ocel / 1000000``. Kód ho neobsahuje, iba vyhodnotí:
povolené sú čísla, premenné, + − × ÷ a mocnina, zátvorky, funkcie min/max a konštanta ``pi``.
Nič iné (volania, atribúty, indexy) neprejde, takže vzorec zo súboru nemôže spustiť kód.
"""

from __future__ import annotations

import ast
import math
import operator

KONSTANTY = {"pi": math.pi}  # matematická konštanta, nie technická hodnota
FUNKCIE = {"min": min, "max": max}
_BINARNE = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
            ast.Div: operator.truediv, ast.Pow: operator.pow}
_ZNAKY = {ast.Add: "+", ast.Sub: "−", ast.Mult: "·", ast.Div: "/", ast.Pow: "^"}
_PRIORITA = {ast.Add: 1, ast.Sub: 1, ast.Mult: 2, ast.Div: 2, ast.Pow: 3}


class ChybaVzorca(ValueError):
    """Vzorec sa nedá prečítať alebo mu chýba hodnota premennej."""


def _strom(vyraz: str) -> ast.expr:
    if not isinstance(vyraz, str) or not vyraz.strip() or len(vyraz) > 500:
        raise ChybaVzorca("Vzorec je prázdny alebo príliš dlhý.")
    try:
        strom = ast.parse(vyraz.strip(), mode="eval").body
    except SyntaxError as e:
        raise ChybaVzorca(f"Vzorec sa nedá prečítať: {e.msg}") from None
    for uzol in ast.walk(strom):
        if isinstance(uzol, ast.Call):
            if not (isinstance(uzol.func, ast.Name) and uzol.func.id in FUNKCIE) or uzol.keywords:
                raise ChybaVzorca("Povolené sú iba funkcie min a max.")
        elif isinstance(uzol, ast.Constant):
            if isinstance(uzol.value, bool) or not isinstance(uzol.value, (int, float)):
                raise ChybaVzorca("Vo vzorci môžu byť iba čísla.")
        elif not isinstance(uzol, (ast.BinOp, ast.UnaryOp, ast.Name, ast.Load, ast.USub, ast.UAdd,
                                   *_BINARNE)):
            raise ChybaVzorca(f"Nepovolená časť vzorca: {type(uzol).__name__}")
    return strom


def premenne(vyraz: str) -> set[str]:
    """Mená premenných vo vzorci (bez pi a funkcií)."""
    strom = _strom(vyraz)
    volane = {u.func.id for u in ast.walk(strom) if isinstance(u, ast.Call)}
    return {u.id for u in ast.walk(strom) if isinstance(u, ast.Name)} - set(KONSTANTY) - volane


def vyhodnot(vyraz: str, hodnoty: dict[str, float]) -> float:
    strom = _strom(vyraz)

    def hod(u):
        if isinstance(u, ast.Constant):
            return float(u.value)
        if isinstance(u, ast.Name):
            if u.id in KONSTANTY:
                return KONSTANTY[u.id]
            if u.id not in hodnoty or hodnoty[u.id] is None:
                raise ChybaVzorca(f"Chýba hodnota „{u.id}“.")
            return float(hodnoty[u.id])
        if isinstance(u, ast.UnaryOp):
            v = hod(u.operand)
            return -v if isinstance(u.op, ast.USub) else v
        if isinstance(u, ast.Call):
            return FUNKCIE[u.func.id](*(hod(a) for a in u.args))
        try:
            return _BINARNE[type(u.op)](hod(u.left), hod(u.right))
        except ZeroDivisionError:
            raise ChybaVzorca("Delenie nulou.") from None

    return hod(strom)


def _cislo(v: float) -> str:
    if float(v).is_integer() and abs(v) < 1e15:
        return str(int(v))
    return (f"{v:.6g}" if abs(v) >= 1e-4 else f"{v:.3e}").replace(".", ",")


def dosadene(vyraz: str, hodnoty: dict[str, float]) -> tuple[str, str]:
    """Vzorec na čítanie (· a ^) a ten istý vzorec s dosadenými číslami."""
    strom = _strom(vyraz)

    def text(u, s_cislami: bool, rodic: int = 0) -> str:
        if isinstance(u, ast.Constant):
            return _cislo(float(u.value))
        if isinstance(u, ast.Name):
            if u.id == "pi":
                return "π"
            return _cislo(float(hodnoty[u.id])) if s_cislami and hodnoty.get(u.id) is not None else u.id
        if isinstance(u, ast.UnaryOp):
            return ("−" if isinstance(u.op, ast.USub) else "") + text(u.operand, s_cislami, 4)
        if isinstance(u, ast.Call):
            return f"{u.func.id}(" + "; ".join(text(a, s_cislami) for a in u.args) + ")"
        p = _PRIORITA[type(u.op)]
        out = f"{text(u.left, s_cislami, p)} {_ZNAKY[type(u.op)]} {text(u.right, s_cislami, p + 1)}"
        return f"({out})" if p < rodic else out

    return text(strom, False), text(strom, True)
