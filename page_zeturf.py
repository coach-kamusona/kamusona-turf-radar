"""Lit une page de course ZEturf copiée en entier (Ctrl + A, Ctrl + C). Aucun accès internet.

© 2026 Coach Kamusona — Tous droits réservés.
"""
from __future__ import annotations

import re

_DETAIL = re.compile(r"^[A-Z]{1,2}/\d{1,2}(?=\s|$)")                 # « F/2  53 kg  1p 2p … »
_PERF = r"(?:(?:\d{1,2}|[DTARN])[a-z]|\(\d{2,4}\))+"                    # 1p, Da, 5p2p, (25)
_NOMBRE = re.compile(r"\d+(?:[.,]\d+)?")
_NP = re.compile(r"\(\s*NP\s*\)|\bNP\b", re.I)
_DISCIPLINES = [("mont", "Monté"), ("attel", "Attelé"), ("steeple", "Steeple"), ("haies", "Haies"),
                ("cross", "Cross"), ("plat", "Plat")]


def est_page_zeturf(texte: str) -> bool:
    t = (texte or "").lower()
    return "zeturf" in t and ("sélectionnez votre pari" in t or "non surtaxé" in t or "cgu" in t or "warm up" in t)


def _cheval(num: int, milieu: list[str], detail: str, corde: bool) -> dict | None:
    if not milieu:
        return None
    nom, np_ = milieu[0], bool(_NP.search(milieu[0]) or _NP.search(detail))
    nom = _NP.sub("", nom).strip()
    if not re.search(r"[A-Za-zÀ-ÿ]", nom):
        return None
    gens = milieu[1].split(" - ", 1) if len(milieu) > 1 else [""]
    toks = _DETAIL.sub("", detail).split()
    rangs = [i for i, t in enumerate(toks) if re.fullmatch(_PERF, t)]
    musique = []
    for i in rangs:
        for place, disc in re.findall(r"(\d{1,2}|[DTARN])([a-z])", re.sub(r"\(\d+\)", "", toks[i])):
            musique.append(("0" if place.isdigit() and int(place) >= 10 else place) + disc)
    # après la musique : la corde (si la colonne existe) puis la cote
    cote = None
    suite = [t for t in toks[rangs[-1] + 1:] if _NOMBRE.fullmatch(t)] if rangs else []
    if not rangs and toks and re.fullmatch(r"\d+[.,]\d+", toks[-1]):    # débutant sans musique
        cote = toks[-1]
    elif len(suite) >= 2:
        cote = suite[1] if corde else suite[-1]
    elif suite and (not corde or re.search(r"[.,]", suite[0])):
        cote = suite[0]
    return {"num": num, "nom": nom.title(), "jockey": gens[0].strip(), "entraineur": gens[1].strip() if len(gens) > 1 else "",
            "musique": "".join(musique), "cote": None if np_ or cote is None else float(cote.replace(",", ".")),
            "non_partant": np_}


def lire_page(texte: str) -> tuple[list[dict], dict]:
    """Renvoie (chevaux, infos de la course). Liste vide si la page n'est pas reconnue."""
    lignes = [re.sub(r"[ \t\u00a0\u202f]+", " ", x).strip() for x in (texte or "").splitlines()]
    lignes = [x for x in lignes if x]
    entete = next((i for i, x in enumerate(lignes) if re.search(r"\bCheval\b.*\bMusique\b", x)), None)
    corde = entete is None or "Corde" in lignes[entete]
    debut = 0 if entete is None else entete + 1
    chevaux: dict[int, dict] = {}
    dernier = debut - 1
    for i in range(debut, len(lignes)):
        if not _DETAIL.match(lignes[i]):
            continue
        for j in range(i - 1, max(dernier, i - 5), -1):                 # on remonte jusqu'au numéro
            m = re.fullmatch(r"(\d{1,2})(?: (.+))?", lignes[j])
            if m:
                milieu = ([m[2]] if m[2] else []) + lignes[j + 1:i]
                c = _cheval(int(m[1]), milieu, lignes[i], corde)
                if c:
                    chevaux.setdefault(c["num"], c)
                break
        dernier = i
    return list(chevaux.values()), _infos(lignes[:debut] if debut else lignes)


def _infos(lignes: list[str]) -> dict:
    infos: dict = {}
    for i, x in enumerate(lignes):
        m = re.fullmatch(r"(.+?) (\d{2}/\d{2}/\d{4})", x)
        if m and "hippodrome" not in infos:
            infos["hippodrome"], infos["date"] = m[1].title(), m[2]
            avant = " ".join(lignes[max(0, i - 2):i])
            rc = re.search(r"\bR(\d{1,2}) ?C(\d{1,2})$", avant)
            if rc:
                infos["r"], infos["c"] = int(rc[1]), int(rc[2])
        m = re.fullmatch(r"(\d{1,2})h(\d{2}) (.+)", x)
        if m and "hippodrome" in infos and "heure" not in infos:
            infos["heure"], infos["nom"] = f"{int(m[1]):02d}:{m[2]}", m[3]
        m = re.search(r"- ?(\d[\d ]{2,5}) ?m\b", x)
        if m and "distance" not in infos:
            infos["distance"] = int(m[1].replace(" ", ""))
            infos["discipline"] = next((d for cle, d in _DISCIPLINES if cle in x.lower()), None)
        m = re.fullmatch(r"Terrain ?: ?(.+)", x)
        if m:
            infos.setdefault("terrain", m[1])
        if re.fullmatch(r"Corde à (gauche|droite)", x):
            infos.setdefault("corde", x)
    return infos
