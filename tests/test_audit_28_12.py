"""Audit du 28/12 : un test par correction (et un pour la proposition refusée). © 2026 Coach Kamusona."""
import ast
import pathlib
from unittest.mock import patch

from scipy.optimize import OptimizeResult
from streamlit.testing.v1 import AppTest

import calibrate
import pmu_live
from demo import partants_demo
from radar_features import features
from scoring import lire_musique_detail, note_forme

RACINE = pathlib.Path(__file__).parents[1]


def test_1_musique_deux_chiffres():
    assert lire_musique_detail("11p 12p 13p") == [(0, "p")] * 3
    assert lire_musique_detail("1a10a9aDa(25)0a") == [(1, "a"), (0, "a"), (9, "a"), ("D", "a"), (0, "a")]
    assert note_forme("11p12p13p") == note_forme("0p0p0p") < note_forme("7p8p9p") < note_forme("1p2p3p")


def test_2_place_nulle_dans_l_historique():
    course = {"participants": [{"place": None}, {}, {"place": {"place": 1}},
                               {"place": {"place": 2}, "distanceAvecPrecedent": None}]}
    assert pmu_live.beaten_length(course, 1) == 0
    assert pmu_live.beaten_length(course, 2) is None                 # écart inconnu, mais aucun plantage


def test_3_consensus_avec_non_partants_sur_page_collee():
    at = AppTest.from_file(str(RACINE / "app.py"), default_timeout=120).run()
    at.text_area(key="liste_collee").set_value((RACINE / "tests/exemples/zeturf_r10c6.txt").read_text())
    at.button(key="btn_coller").click().run()
    zone = next(x for x in at.text_area if x.label.startswith("Pronostics"))
    zone.set_value("Journal A : 2 7 5 6\nJournal B : 7 2 4 5").run()
    assert not at.exception
    assert any("Sources lues : 2" in m.value and "avis de l'IA" in m.value for m in at.markdown)
    assert not any("ne correspondent pas" in e.value for e in at.error)
    zone = next(x for x in at.text_area if x.label.startswith("Pronostics"))
    zone.set_value("Journal A : 2 7 5 15\nJournal B : 7 2 4 5").run()       # le 15 n'existe pas : toujours bloqué
    assert any("ne correspondent pas" in e.value and "15" in e.value for e in at.error)


def test_4_refuse_une_disqualification_ne_donne_pas_de_bonus():
    course = dict(discipline="a", distance=2700, track="V", ground=None, price=None, category=None,
                  as_of="2026-12-28T12:00:00+01:00")
    note = lambda m: features(dict(musique=m, num=1, nom="X"), course)["tech_score"]
    assert note("Da1a2a1a2a") < note("1a1a2a1a2a")                   # jamais devant un cheval qui vient de gagner


def test_5_calibration_sur_une_seule_journee():
    partants = [p for p in partants_demo() if not p.get("non_partant")]
    courses = [("2026-12-19", partants, int(partants[i % 5]["num"]), "Attelé") for i in range(12)]
    r = calibrate.executer_calibration(courses)
    assert not r["succes"] and "2 journées" in r["message"] and r["parametres"] is None
    # avec 2 journées, un vrai échec de l'optimiseur est toujours signalé
    faux = OptimizeResult(x=[30, 20, 15, 15, 15], fun=2.0, success=False, message="simulé")
    with patch("calibrate.minimize", return_value=faux):
        r = calibrate.executer_calibration([(f"2026-12-{19 + i % 2}", *c[1:]) for i, c in enumerate(courses)])
    assert "Échec de l'optimisation : simulé" in r["message"]


def test_6_plus_de_variable_js_oubliee():
    arbre = ast.parse((RACINE / "app.py").read_text())
    html = next(n.value.value for n in arbre.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PROCHAINS_HTML")
    assert "__AVANT__" not in html and "getElementById('bq')" not in html
    assert "__CARTES__" in html and html.count("<script>") == html.count("</script>") == 1
