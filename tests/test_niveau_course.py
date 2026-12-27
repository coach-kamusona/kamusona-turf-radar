import ast
import pathlib

import pandas as pd
import pytest

from test_consultation import _cartes, _style, mock_history_default, ouvrir  # noqa: F401

SRC = (pathlib.Path(__file__).parents[1] / "app.py").read_text()


def niveau(p3, faute=None, cote=5.0):
    f = [n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name in ("niveau_course", "chevaux_reguliers")]
    ns = {"pd": pd}
    exec(compile(ast.Module(f, []), "app", "exec"), ns)
    n = len(p3)
    return ns["niveau_course"](pd.DataFrame({"num": range(1, n + 1), "p_top3": p3, "risque_faute": faute or [0.1] * n,
                                             "cote": [cote] * n}))


@pytest.mark.parametrize("p3,mot", [([.6, .5, .46, .3, .3, .3, .3, .2], "Course sûre** : 3 chevaux réguliers (1 · 2 · 3)"),
                                    ([.6, .5, .4, .3, .3, .3, .3, .2], "2 chevaux réguliers (1 · 2)"),
                                    ([.6, .4, .4, .3, .3, .3, .3, .2], "1 seul cheval régulier (1)"),
                                    ([.4] * 8, "Course floue")])
def test_trois_niveaux(p3, mot):
    assert mot in niveau(p3)


def test_faute_cotes_absentes_et_petite_course():
    assert "Course floue" in niveau([.6] * 8, [0.3] * 8)
    assert niveau([.6] * 8, cote=None) == "" and niveau([.6] * 7) == ""


def _lignes(at):
    return [m.value for m in at.markdown if any(x in m.value for x in ("**Course sûre**", "**Course moyenne**", "**Course floue**"))]


def test_a_l_ecran_sous_logique_seulement(monkeypatch):
    at = ouvrir(monkeypatch, False)
    _style(at, "👍 Logique")
    assert len(_lignes(at)) == 1 and _cartes(at)
    _style(at, "👴 Gaby")
    assert not _lignes(at)
    at = ouvrir(monkeypatch, True)
    _style(at, "👍 Logique")
    assert not _lignes(at)                               # course partie : pas de recalcul


def _conseil(p3, pg, p2):
    noms = ("conseil_petite_course", "chevaux_reguliers", "est_petite", "ordre_par")
    f = [n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name in noms]
    sortie = []

    class St:
        def markdown(self, t, **_k): sortie.append(t)
        def expander(self, *_a, **_k): return self
        def __enter__(self): return self
        def __exit__(self, *_a): return False
    ns = {"pd": pd, "st": St(), "PETITE_COURSE": 8}
    exec(compile(ast.Module(f, []), "app", "exec"), ns)
    n = len(p3)
    ns["conseil_petite_course"]({}, pd.DataFrame({"num": range(1, n + 1), "p_top3": p3, "p_gagne": pg, "p_top2": p2,
                                                  "risque_faute": [0.1] * n}))
    return sortie[0]


def test_super4_accorde_avec_la_ligne():
    pg, p2 = [.35, .3, .1, .08, .06, .05, .04, .02], [.6, .55, .25, .2, .15, .1, .1, .05]
    sure, moyenne = _conseil([.8, .75, .5, .3, .2, .2, .15, .1], pg, p2), _conseil([.8, .75, .4, .3, .25, .2, .2, .1], pg, p2)
    assert "⭐ Super 4" in sure and "conseillé" in sure
    assert "⭐" not in moyenne and "risqué : pas assez de chevaux réguliers" in moyenne and moyenne.count("ck-num") >= 9
