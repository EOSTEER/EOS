"""Čítanie rezných obrysov z ASCII DXF iba štandardnou knižnicou (ADR-0036).

Výstup je geometria jedného výkresu: dĺžka rezu, kontúry (prepichy), diely a diery,
netto plocha a rozmery. Žiadne technické hodnoty: iba geometria zo súboru.
Dĺžky oblúkov a kružníc sa počítajú presne; body oblúkov slúžia na plochu a náhľad.
"""

from __future__ import annotations

import math

# $INSUNITS → mm. 0 alebo chýba = jednotky neuvedené, predpokladajú sa mm.
UNITS_TO_MM = {1: 25.4, 2: 304.8, 4: 1.0, 5: 10.0, 6: 1000.0}
JOIN_TOLERANCE_MM = 0.05
SEGMENTS_PER_TURN = 96
PARSER_VERSION = "0.2.0"
MAX_CHECK_SEGMENTS = 150000  # nad tento počet sa kontrola prienikov preskočí (výkon), s upozornením
IGNORED = {"POINT", "VIEWPORT", "SEQEND", "VERTEX"}  # ticho preskočené
NOT_CUT = {"TEXT", "MTEXT", "DIMENSION", "HATCH", "LEADER", "MLEADER", "ATTRIB", "ATTDEF", "SOLID", "INSERT"}


class DxfError(ValueError):
    """Súbor sa nedá čítať ako ASCII DXF."""


def _pairs(text: str) -> list[tuple[int, str]]:
    lines = text.splitlines()
    out = []
    for i in range(0, len(lines) - 1, 2):
        try:
            out.append((int(lines[i].strip()), lines[i + 1].strip()))
        except ValueError:
            continue
    return out


def _entities(pairs: list[tuple[int, str]]) -> tuple[list[dict], int]:
    units, section, ents, cur = 0, None, [], None
    for i, (code, val) in enumerate(pairs):
        if code == 9 and val == "$INSUNITS" and i + 1 < len(pairs):
            try:
                units = int(float(pairs[i + 1][1]))
            except ValueError:
                pass
        if code == 0 and val == "SECTION" and i + 1 < len(pairs) and pairs[i + 1][0] == 2:
            section = pairs[i + 1][1]
            continue
        if code == 0 and val == "ENDSEC":
            section, cur = None, None
            continue
        if section != "ENTITIES":
            continue
        if code == 0:
            cur = {"type": val, "codes": []}
            ents.append(cur)
        elif cur is not None:
            cur["codes"].append((code, val))
    return ents, units


def _num(ent: dict, code: int, default: float = 0.0) -> float:
    for c, v in ent["codes"]:
        if c == code:
            try:
                return float(v)
            except ValueError:
                return default
    return default


def _all(ent: dict, code: int) -> list[float]:
    out = []
    for c, v in ent["codes"]:
        if c == code:
            try:
                out.append(float(v))
            except ValueError:
                pass
    return out


def _arc_points(cx, cy, r, start, sweep):
    n = max(8, math.ceil(abs(sweep) / (2 * math.pi) * SEGMENTS_PER_TURN))
    return [(cx + r * math.cos(start + sweep * i / n), cy + r * math.sin(start + sweep * i / n)) for i in range(n + 1)]


def _polyline(vertices: list[tuple[float, float, float]], closed: bool) -> dict:
    """Body a dĺžka polyline; bulge = tan(stredový uhol / 4), kladný proti smeru hodín."""
    if not vertices:
        return {"points": [], "length": 0.0, "closed": closed}
    pts, length = [vertices[0][:2]], 0.0
    n = len(vertices)
    for i in range(n if closed else n - 1):
        (ax, ay, bulge), (bx, by, _) = vertices[i], vertices[(i + 1) % n]
        chord = math.hypot(bx - ax, by - ay)
        if not bulge or chord < 1e-12:
            pts.append((bx, by))
            length += chord
            continue
        theta = 4 * math.atan(bulge)
        h = (chord / 2) / math.tan(theta / 2)
        cx = (ax + bx) / 2 - h * (by - ay) / chord
        cy = (ay + by) / 2 + h * (bx - ax) / chord
        r = math.hypot(ax - cx, ay - cy)
        pts.extend(_arc_points(cx, cy, r, math.atan2(ay - cy, ax - cx), theta)[1:])
        length += abs(theta) * r
    return {"points": pts, "length": length, "closed": closed}


def _path_length(pts) -> float:
    return sum(math.dist(pts[i - 1], pts[i]) for i in range(1, len(pts)))


def _spline(ent: dict) -> list[tuple[float, float]]:
    degree = int(_num(ent, 71, 3))
    knots, xs, ys, ws = _all(ent, 40), _all(ent, 10), _all(ent, 20), _all(ent, 41)
    fx, fy = _all(ent, 11), _all(ent, 21)
    n = len(xs)
    if n <= degree or len(knots) != n + degree + 1 or len(ys) != n:
        if len(fx) > 1 and len(fx) == len(fy):
            return list(zip(fx, fy))
        return list(zip(xs, ys))
    w = ws if len(ws) == n else [1.0] * n
    a, b, steps, out = knots[degree], knots[n], max(40, n * 16), []
    for s in range(steps + 1):
        t = a + (b - a) * s / steps if s < steps else b - 1e-9
        k = degree
        while k < n - 1 and t >= knots[k + 1]:
            k += 1
        d = [[xs[k - degree + j] * w[k - degree + j], ys[k - degree + j] * w[k - degree + j], w[k - degree + j]]
             for j in range(degree + 1)]
        for r in range(1, degree + 1):
            for j in range(degree, r - 1, -1):
                i = k - degree + j
                den = knots[i + degree - r + 1] - knots[i]
                al = (t - knots[i]) / den if den else 0.0
                d[j] = [(1 - al) * d[j - 1][m] + al * d[j][m] for m in range(3)]
        out.append((d[degree][0] / d[degree][2], d[degree][1] / d[degree][2]))
    return out


def _layer(ent: dict) -> str:
    return next((v.strip() for c, v in ent["codes"] if c == 8), "0")


def _layer_role(layer: str, layers: dict | None) -> str:
    """Úloha vrstvy podľa nastavenia firmy (otázka 68): rez, ohyb alebo ignorovať. Bez nastavenia sa reže všetko."""
    if not layers:
        return "cut"
    name = layer.casefold()
    if name in {x.casefold() for x in layers.get("ohyb") or []}:
        return "bend"
    cut = {x.casefold() for x in layers.get("rez") or []}
    return "cut" if not cut or name in cut else "ignore"


def read_paths(text: str, layers: dict | None = None) -> dict:
    """Rozloží DXF na jednotlivé dráhy (body, dĺžka, uzavretosť) v mm.

    ``layers`` = {"rez": [...], "ohyb": [...]} z nastavení firmy: dráhy na vrstvách ohybu sa nerežú, iba spočítajú;
    keď je zoznam vrstiev rezu vyplnený, ostatné vrstvy sa ignorujú."""
    if text.startswith("AutoCAD Binary DXF"):
        raise DxfError("Binárny DXF nie je podporovaný. Uložte výkres ako ASCII DXF.")
    pairs = _pairs(text)
    if not any(c == 0 and v == "SECTION" for c, v in pairs):
        raise DxfError("Súbor nevyzerá ako DXF (chýba sekcia SECTION).")
    ents, units = _entities(pairs)
    paths, skipped, bend_lines, ignored_layers = [], {}, 0, {}
    k = 0
    while k < len(ents):
        e, t = ents[k], ents[k]["type"]
        role = _layer_role(_layer(e), layers) if t not in IGNORED else "cut"
        if role != "cut":
            if role == "bend" and t not in NOT_CUT:
                bend_lines += 1
            elif role == "ignore":
                ignored_layers[_layer(e)] = ignored_layers.get(_layer(e), 0) + 1
            if t == "POLYLINE":
                while k + 1 < len(ents) and ents[k + 1]["type"] in ("VERTEX", "SEQEND"):
                    k += 1
            k += 1
            continue
        if t == "LINE":
            a, b = (_num(e, 10), _num(e, 20)), (_num(e, 11), _num(e, 21))
            paths.append({"points": [a, b], "length": math.dist(a, b), "closed": False})
        elif t == "CIRCLE":
            r = _num(e, 40)
            paths.append({"points": _arc_points(_num(e, 10), _num(e, 20), r, 0, 2 * math.pi),
                          "length": 2 * math.pi * r, "closed": True})
        elif t == "ARC":
            r, a0, a1 = _num(e, 40), math.radians(_num(e, 50)), math.radians(_num(e, 51))
            if a1 <= a0:
                a1 += 2 * math.pi
            paths.append({"points": _arc_points(_num(e, 10), _num(e, 20), r, a0, a1 - a0),
                          "length": r * (a1 - a0), "closed": False})
        elif t == "LWPOLYLINE":
            verts, v = [], None
            for c, val in e["codes"]:
                if c == 10:
                    v = [float(val), 0.0, 0.0]
                    verts.append(v)
                elif v is not None and c == 20:
                    v[1] = float(val)
                elif v is not None and c == 42:
                    v[2] = float(val)
            paths.append(_polyline([tuple(x) for x in verts], int(_num(e, 70)) & 1 == 1))
        elif t == "POLYLINE":
            verts, j = [], k + 1
            while j < len(ents) and ents[j]["type"] == "VERTEX":
                verts.append((_num(ents[j], 10), _num(ents[j], 20), _num(ents[j], 42)))
                j += 1
            k = j - 1
            paths.append(_polyline(verts, int(_num(e, 70)) & 1 == 1))
        elif t == "ELLIPSE":
            cx, cy, mx, my, q = _num(e, 10), _num(e, 20), _num(e, 11), _num(e, 21), _num(e, 40, 1.0)
            u0, u1 = _num(e, 41), _num(e, 42, 2 * math.pi)
            if u1 <= u0:
                u1 += 2 * math.pi
            n = max(16, math.ceil((u1 - u0) / (2 * math.pi) * 160))
            pts = [(cx + math.cos(u) * mx - math.sin(u) * q * my, cy + math.cos(u) * my + math.sin(u) * q * mx)
                   for u in (u0 + (u1 - u0) * i / n for i in range(n + 1))]
            paths.append({"points": pts, "length": _path_length(pts), "closed": abs(u1 - u0 - 2 * math.pi) < 1e-6})
        elif t == "SPLINE":
            pts = _spline(e)
            if len(pts) > 1:
                closed = int(_num(e, 70)) & 1 == 1 or math.dist(pts[0], pts[-1]) < 1e-6
                paths.append({"points": pts, "length": _path_length(pts), "closed": closed})
        elif t not in IGNORED:
            skipped[t] = skipped.get(t, 0) + 1
        k += 1
    scale = UNITS_TO_MM.get(units, 1.0)
    for p in paths:
        p["points"] = [(x * scale, y * scale) for x, y in p["points"]]
        p["length"] *= scale
    return {"paths": [p for p in paths if len(p["points"]) > 1], "skipped": skipped, "units": units,
            "bendLines": bend_lines, "ignoredLayers": ignored_layers}


def _chain(paths: list[dict], tol: float) -> list[dict]:
    done = [dict(p) for p in paths if p["closed"]]
    open_ = [p for p in paths if not p["closed"]]
    while open_:
        cur = open_.pop()
        pts, length = list(cur["points"]), cur["length"]
        grew = True
        while grew and math.dist(pts[0], pts[-1]) > tol:
            grew = False
            for i, other in enumerate(open_):
                q = other["points"]
                if math.dist(pts[-1], q[0]) <= tol:
                    pts += q[1:]
                elif math.dist(pts[-1], q[-1]) <= tol:
                    pts += q[-2::-1]
                elif math.dist(pts[0], q[-1]) <= tol:
                    pts = q[:-1] + pts
                elif math.dist(pts[0], q[0]) <= tol:
                    pts = q[:0:-1] + pts
                else:
                    continue
                length += other["length"]
                del open_[i]
                grew = True
                break
        done.append({"points": pts, "length": length, "closed": math.dist(pts[0], pts[-1]) <= tol})
    return done


def _area(pts) -> float:
    s = 0.0
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i - 1], pts[i]
        s += (x1 + x2) * (y1 - y2)
    return abs(s) / 2


def _inside(pt, poly) -> bool:
    x, y, inside = pt[0], pt[1], False
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[i - 1]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return inside


def _bbox(pts) -> dict:
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return {"x0": min(xs), "y0": min(ys), "x1": max(xs), "y1": max(ys), "w": max(xs) - min(xs), "h": max(ys) - min(ys)}


def analyse(text: str, tol: float = JOIN_TOLERANCE_MM, layers: dict | None = None) -> dict:
    """Geometria výkresu pre kalkuláciu rezania. Hodí DxfError, keď v súbore nie sú obrysy.

    ``layers``: vrstvy rezu a ohybu z nastavení firmy (otázka 68)."""
    raw = read_paths(text, layers)
    if not raw["paths"]:
        raise DxfError("V sekcii ENTITIES nie sú žiadne rezné obrysy. Rozložte bloky a uložte ako ASCII DXF.")
    paths, duplicates = _dedupe(raw["paths"])
    contours = _chain(paths, tol)
    closed = [c for c in contours if c["closed"]]
    for c in closed:
        c["area"], c["bbox"] = _area(c["points"]), _bbox(c["points"])
    for c in closed:
        b = c["bbox"]
        c["depth"] = sum(1 for o in closed if o is not c and o["area"] > c["area"]
                         and o["bbox"]["x0"] <= b["x0"] and o["bbox"]["x1"] >= b["x1"]
                         and o["bbox"]["y0"] <= b["y0"] and o["bbox"]["y1"] >= b["y1"]
                         and _inside(c["points"][0], o["points"]))
    parts = [c for c in closed if c["depth"] % 2 == 0]
    rects = [(c["bbox"]["w"], c["bbox"]["h"]) for c in parts]
    warnings = []
    open_count = len(contours) - len(closed)
    if open_count:
        warnings.append(f"{open_count} kontúr nie je uzavretých – skontrolujte výkres (v náhľade žlté prerušované).")
    skipped_msg = None
    if raw["skipped"]:
        names = ", ".join(f"{t} ×{n}" for t, n in sorted(raw["skipped"].items()))
        hint = " Bloky (INSERT) treba v CAD rozložiť." if "INSERT" in raw["skipped"] else ""
        skipped_msg = f"Ignorované entity: {names}.{hint}"
        warnings.append(skipped_msg)
    if not raw["units"]:
        warnings.append("Jednotky nie sú v súbore uvedené, predpokladajú sa mm.")
    if raw["ignoredLayers"]:
        warnings.append("Nerežú sa vrstvy mimo nastavenia firmy: "
                        + ", ".join(f"{n} ×{c}" for n, c in sorted(raw["ignoredLayers"].items())) + ".")
    if raw["bendLines"]:
        warnings.append(f"Ohybové čiary na vrstve ohybu: {raw['bendLines']} (nerežú sa).")
    issues = []
    if open_count:
        issues.append(_issue("open-contour", "error", f"{open_count} neuzavretých kontúr."))
    if duplicates:
        issues.append(_issue("duplicate", "error", f"{duplicates} duplicitných entít (rezali by sa dvakrát); do dĺžky rezu sa nepočítajú."))
    zero = sum(1 for c in contours if c["length"] < 1e-6 or (c["closed"] and c.get("area", 0) < 1e-9))
    if zero:
        issues.append(_issue("zero-size", "error", f"{zero} kontúr s nulovou dĺžkou alebo plochou."))
    issues += _crossings(contours)
    if skipped_msg:
        issues.append(_issue("unsupported", "error" if "INSERT" in raw["skipped"] else "warning", skipped_msg))
    if not raw["units"]:
        issues.append(_issue("units-missing", "warning", "Jednotky nie sú v súbore uvedené, predpokladajú sa mm."))
    holes = [c for c in closed if c["depth"] % 2]
    return {
        "parserVersion": PARSER_VERSION,
        "issues": issues,
        "duplicates": duplicates,
        "featureSizesMm": sorted(min(c["bbox"]["w"], c["bbox"]["h"]) for c in holes),
        "cutLengthMm": sum(c["length"] for c in contours),
        "pierces": len(contours),
        "openContours": open_count,
        "parts": max(1, len(parts)),
        "holes": len(closed) - len(parts),
        "netAreaMm2": sum(-c["area"] if c["depth"] % 2 else c["area"] for c in closed),
        "partRects": rects,
        "bbox": _bbox([p for c in contours for p in c["points"]]),
        "bendLines": raw["bendLines"],
        "contours": contours,
        "warnings": warnings,
    }


def _issue(code: str, severity: str, message: str) -> dict:
    return {"code": code, "severity": severity, "message": message}


def _dedupe(paths: list[dict]) -> tuple[list[dict], int]:
    """Odstráni entity, ktoré ležia presne na inej entite (rovnaká dĺžka a rovnaké body)."""
    seen, out, dup = set(), [], 0
    for p in paths:
        pts = [(round(x, 3), round(y, 3)) for x, y in p["points"]]
        key = (round(p["length"], 3), frozenset(pts))
        if key in seen:
            dup += 1
            continue
        seen.add(key)
        out.append(p)
    return out, dup


def _orient(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _segments_touch(p1, p2, q1, q2, eps=1e-9) -> bool:
    d1, d2, d3, d4 = _orient(q1, q2, p1), _orient(q1, q2, p2), _orient(p1, p2, q1), _orient(p1, p2, q2)
    if ((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps)) and ((d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps)):
        return True

    def on(a, b, c):
        return (abs(_orient(a, b, c)) <= eps and min(a[0], b[0]) - eps <= c[0] <= max(a[0], b[0]) + eps
                and min(a[1], b[1]) - eps <= c[1] <= max(a[1], b[1]) + eps)
    return on(q1, q2, p1) or on(q1, q2, p2) or on(p1, p2, q1) or on(p1, p2, q2)


def _crossings(contours: list[dict]) -> list[dict]:
    """Samoprienik kontúry a dotyk alebo prienik dvoch kontúr (mriežka na zrýchlenie, iba štandardná knižnica)."""
    segs = []
    for ci, c in enumerate(contours):
        pts = c["points"]
        for i in range(1, len(pts)):
            if pts[i - 1] != pts[i]:
                segs.append((ci, i, pts[i - 1], pts[i]))
    if len(segs) > MAX_CHECK_SEGMENTS:
        return [_issue("check-skipped", "warning", "Výkres je veľký, kontrola prienikov kontúr sa preskočila.")]
    if not segs:
        return []
    xs = [p[0] for s in segs for p in s[2:]]
    ys = [p[1] for s in segs for p in s[2:]]
    lengths = sorted(math.dist(a, b) for _, _, a, b in segs)
    extent = max(max(xs) - min(xs), max(ys) - min(ys))
    size = max(extent / 512, 3 * lengths[len(lengths) // 2]) or 1.0
    x0, y0, grid = min(xs), min(ys), {}
    for k, (_, _, a, b) in enumerate(segs):
        for gx in range(int((min(a[0], b[0]) - x0) // size), int((max(a[0], b[0]) - x0) // size) + 1):
            for gy in range(int((min(a[1], b[1]) - y0) // size), int((max(a[1], b[1]) - y0) // size) + 1):
                grid.setdefault((gx, gy), []).append(k)
    last = {ci: len(c["points"]) - 1 for ci, c in enumerate(contours)}
    self_hit, pair_hit, checked = set(), set(), set()
    for cell in grid.values():
        for ia in range(len(cell)):
            for ib in range(ia + 1, len(cell)):
                a, b = segs[cell[ia]], segs[cell[ib]]
                key = (cell[ia], cell[ib])
                if key in checked:
                    continue
                checked.add(key)
                if (max(a[2][0], a[3][0]) < min(b[2][0], b[3][0]) or max(b[2][0], b[3][0]) < min(a[2][0], a[3][0])
                        or max(a[2][1], a[3][1]) < min(b[2][1], b[3][1]) or max(b[2][1], b[3][1]) < min(a[2][1], a[3][1])):
                    continue
                if a[0] == b[0]:
                    gap = abs(a[1] - b[1])
                    wrap = contours[a[0]]["closed"] and {a[1], b[1]} == {1, last[a[0]]}
                    if gap <= 1 or wrap or a[0] in self_hit:
                        continue
                    if _segments_touch(a[2], a[3], b[2], b[3]):
                        self_hit.add(a[0])
                elif tuple(sorted((a[0], b[0]))) not in pair_hit and _segments_touch(a[2], a[3], b[2], b[3]):
                    pair_hit.add(tuple(sorted((a[0], b[0]))))
    out = []
    if self_hit:
        out.append(_issue("self-intersection", "error", f"{len(self_hit)} kontúr pretína samu seba."))
    if pair_hit:
        out.append(_issue("contour-overlap", "error", f"{len(pair_hit)} dvojíc kontúr sa dotýka alebo pretína."))
    return out


def svg_paths(geometry: dict, max_points: int = 4000) -> list[dict]:
    """Dráhy pre náhľad v SVG (os y otočená). Pri veľkom výkrese sa body preriedia."""
    total = sum(len(c["points"]) for c in geometry["contours"]) or 1
    step = max(1, math.ceil(total / max_points))
    out = []
    for c in geometry["contours"]:
        pts = c["points"][::step]
        if pts[-1] != c["points"][-1]:
            pts.append(c["points"][-1])
        d = "M" + "L".join(f"{x:.2f} {-y:.2f}" for x, y in pts) + ("Z" if c["closed"] else "")
        out.append({"d": d, "closed": c["closed"]})
    return out
