import pathlib
import re

from streamlit.testing.v1 import AppTest

from page_zeturf import est_page_zeturf, lire_page

RACINE = pathlib.Path(__file__).parents[1]
PAGE = (RACINE / "tests/exemples/zeturf_r10c6.txt").read_text()


def test_page_reelle():
    ch, info = lire_page(PAGE)
    d = {c["num"]: c for c in ch}
    assert sorted(d) == [1, 2, 3, 4, 5, 6, 7]
    assert [n for n in d if d[n]["non_partant"]] == [1, 3]
    assert {n: d[n]["cote"] for n in d} == {1: None, 2: 1.5, 3: None, 4: 12.1, 5: 7.0, 6: 8.7, 7: 3.9}
    assert d[6]["nom"] == "Tell It Like It Is" and d[6]["musique"] == "1p3p2p3p2p"
    assert d[7]["jockey"] == "Walter A. Rodriguez" and d[7]["entraineur"] == "Larry Rivelli"
    assert (info["r"], info["c"], info["hippodrome"], info["heure"], info["distance"], info["discipline"]) == \
        (10, 6, "Tampa Bay Downs", "21:01", 1200, "Plat")
    assert info["date"] == "24/12/2026"


def test_espaces_et_cotes_absentes():
    assert [c["cote"] for c in lire_page(PAGE.replace("\t", "  "))[0]] == [c["cote"] for c in lire_page(PAGE)[0]]
    sans = re.sub(r"\t\d+\.\d \n", "\t\n", PAGE)            # la corde ne doit jamais devenir une cote
    assert all(c["cote"] is None for c in lire_page(sans)[0]) and len(lire_page(sans)[0]) == 7


def test_trot_sans_corde():
    p = ("N°\tCheval\tS/A\tDist.\tMusique\tCotes\n1\t\nJAGUAR DU BOIS\nA. Dupont - B. Durand\nH/8\t2700 m\t1a Da (25) 12a 3a\t14\n"
         "2\t\nINES\nC. Petit - D. Grand\nF/7\t2700 m\t\t5.2\n")
    a, b = lire_page(p)[0]
    assert (a["musique"], a["cote"], b["musique"], b["cote"]) == ("1aDa0a3a", 14.0, "", 5.2)


def test_page_illisible_n_invente_rien():
    assert lire_page("3\n4\n5\n6\nZEturf CGU") == ([], {}) and est_page_zeturf("3\n4\nZEturf CGU")


def _coller(texte):
    at = AppTest.from_file(str(RACINE / "app.py"), default_timeout=120).run()
    at.text_area(key="liste_collee").set_value(texte)
    return at.button(key="btn_coller").click().run()


def test_onglet_complet():
    at = _coller(PAGE)
    assert not at.exception
    assert any("5 partants" in s.value and "(1, 3)" in s.value for s in at.success)
    assert any("R10<br>C6" in m.value and "Tampa Bay Downs" in m.value for m in at.markdown)
    cartes = [m.value for m in at.markdown if "Super 4" in m.value and "Couplé" in m.value and "<" in m.value]
    assert cartes
    for style in ("⚖️ Équilibré", "😲 Surprises", "🎲 Hasard pondéré", "👪 Pair / Impair", "👴 Gaby", "🏇 Performance"):
        if not any(style in x.options for x in at.radio):
            next(x for x in at.radio if "➕ Autres styles" in x.options).set_value("➕ Autres styles").run()
        next(x for x in at.radio if style in x.options).set_value(style).run()
        assert not at.exception, style
        if "Gaby" in style:                              # 5 partants : Gaby prévient
            assert any("peu adaptée" in m.value for m in at.markdown)


def test_onglet_page_cassee_et_ancienne_liste():
    at = _coller("3\n4\n5\nZEturf CGU")
    assert not at.exception and any("pas trouvé les chevaux" in w.value for w in at.warning)
    at = _coller("1 GONELLI 3p 1p 1p 6p 7p 7.2\n2 MACALLAN 7p 4p 3p 5p 1p 15.4\n3 TOTO 1p 2p 3.1")
    assert not at.exception and len(at.session_state["course_collee"][0]) == 3
