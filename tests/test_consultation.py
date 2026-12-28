"""Régression : la consultation après départ n'est pas bloquée."""
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
from streamlit.testing.v1 import AppTest
import pmu_client as pmu
import radar_hidden
import pmu_live
import pytest

REAL_COLLECT_LOADED=pmu_live.collect_loaded

@pytest.fixture(autouse=True)
def mock_history_default(monkeypatch):
    def unavailable(*a):
        raise OSError('PMU simulé indisponible')
    monkeypatch.setattr(pmu_live,'collect_loaded',unavailable)
from demo import COURSE_DEMO, partants_demo

APP = str(Path(__file__).resolve().parents[1] / "app.py")

RIEN = {"equidia": None, "avis": [], "etat": "rien reçu"}
PRONOS_PMU = {"v": RIEN}

def ouvrir(monkeypatch, terminee, vider=True):
    import streamlit as st
    st.cache_data.clear()
    if vider:
        st.cache_resource.clear()
    maintenant = dt.datetime.now(ZoneInfo("Europe/Paris"))
    heure = "00:00" if terminee else "23:59"
    c = dict(COURSE_DEMO, heure=heure, terminee=terminee,
             statut_pmu="ARRIVEE_DEFINITIVE_COMPLETE" if terminee else "ROUGE_AUX_PARTANTS",
             categorie_statut_pmu="TERMINEE" if terminee else "A_PARTIR",
             arrivee=[1, 2, 3, 4, 5] if terminee else [],
             arrivee_officielle=terminee)
    ps = partants_demo()
    if terminee:
        ps[0]["place"] = 1
    monkeypatch.setattr(pmu, "get_pronostics", lambda *a: PRONOS_PMU["v"])
    monkeypatch.setattr(pmu, "get_programme", lambda *a: [])
    monkeypatch.setattr(pmu, "lister_courses", lambda *a: [c])
    monkeypatch.setattr(pmu, "get_partants", lambda *a: ps)
    at = AppTest.from_file(APP, default_timeout=45).run()
    assert not at.exception
    at.button(key="btn_quinte").click().run()
    assert not at.exception
    return at

def test_course_terminee(monkeypatch):
    at = ouvrir(monkeypatch, True)
    assert any("ANALYSE RÉTROSPECTIVE" in w.value for w in at.warning)
    assert not any("Garder ces pronostics avant le départ" in b.label for b in at.button)
    for label in ("Ticket Kamusona mix", "Tickets chevaux cachés", "Méthode du grand frère"):
        assert not any(label in t.label for t in at.toggle)      # doublons supprimés
    assert any("Recalculé après le départ" in c.value for c in at.caption)

def test_course_future(monkeypatch):
    at = ouvrir(monkeypatch, False)
    assert not any("ANALYSE RÉTROSPECTIVE" in w.value for w in at.warning)
    assert at.session_state["archives"]

def test_performance_on_normal_course_and_archive(monkeypatch):
    import streamlit as st
    st.cache_data.clear()
    c=dict(COURSE_DEMO,heure="23:59",quinte=False,paris=["SIMPLE","COUPLE","TRIO"],
           statut_pmu="ROUGE_AUX_PARTANTS",categorie_statut_pmu="A_PARTIR")
    ps=partants_demo()
    monkeypatch.setattr(pmu,"get_programme",lambda *a: [])
    monkeypatch.setattr(pmu,"lister_courses",lambda *a:[c])
    monkeypatch.setattr(pmu,"get_partants",lambda *a:ps)
    at=AppTest.from_file(APP,default_timeout=45).run()
    at.button(key="ouvrir_R1C4").click().run()
    assert not at.exception
    psel=next(x for x in at.radio if x.label=="Style")
    psel.set_value("🏇 Performance").run()
    cards=[m.value for m in at.markdown if '"n">Simple' in m.value and 'class="ck-ticket"' in m.value]
    assert cards and "Quinté+" not in cards[0]
    for family in psel.options:
        _style(at, family)
        assert not at.exception
    assert not at.exception
    bank=at.session_state["archives"]
    a=next(iter(bank.values()))
    assert a["avant_depart"] and "Performance · Trio" in a["tickets"]
    assert "Performance · Quinté+" not in a["tickets"]

def test_performance_after_arrival(monkeypatch):
    at=ouvrir(monkeypatch,True)
    next(x for x in at.radio if x.label=="Style").set_value("🏇 Performance").run()
    assert not at.exception
    assert any('"n">Simple' in m.value and 'class="ck-ticket"' in m.value for m in at.markdown)
    assert not any("Garder ces pronostics avant le départ" in b.label for b in at.button)

def test_arrival_archived_performance_comparison(monkeypatch):
    at=ouvrir(monkeypatch,True)
    day=dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    capture=dt.datetime.combine(day,dt.time(0,0),tzinfo=ZoneInfo("Europe/Paris"))-dt.timedelta(minutes=5)
    key=f"{day:%d/%m/%Y} R1C4"
    at.session_state["archives"]={key:{"heure_capture":"23:55","horodatage":capture.isoformat(),
       "avant_depart":True,"heure_depart":"00:00","Course":key,"hippodrome":"Démo",
       "tickets":{"Performance · 2 sur 4":[2,4],"Hidden Horse · 2 sur 4":[4,8]}}}
    at.run()
    assert not at.exception
    b=at.button(key="det_save")
    assert not b.disabled
    b.click().run()
    assert not at.exception
    hist=at.session_state["historique_test"]
    assert len(hist)==2 and all(r["Prospectif"] for r in hist)
    assert {r["Sélection"]:r["Complet"] for r in hist}=={"📌 Performance · 2 sur 4":True,"📌 Hidden Horse · 2 sur 4":False}

def snapshot_fixture(day, r, c, count=9):
    ps=[p for p in partants_demo() if not p["non_partant"]]
    now=dt.datetime.now(ZoneInfo("Europe/Paris"))
    start=dt.datetime.combine(day,dt.time(23,59),tzinfo=ZoneInfo("Europe/Paris"))
    horses=[{"num":p["num"],"nom":p["nom"],"non_partant":False,"musique":p["musique"]} for p in ps]
    for h in horses[:count]:
        h["history"]=[{"date":(now-dt.timedelta(days=7)).isoformat(),"known_at":now.isoformat(),
                       "status":"ranked","rank":3,"discipline":"a","distance":2700,"field_size":12}]
    return {"race_id":f"{day.isoformat()}-R{r}C{c}","start_at":start.isoformat(),"as_of":now.isoformat(),
            "discipline":"a","distance":2700,"runners":horses}

def test_auto_history_success_no_repeat(monkeypatch):
    calls=[]
    def collect(day,course,partants):
        r,c=course["reunion"],course["course"]
        calls.append((r,c))
        return snapshot_fixture(day,r,c)
    monkeypatch.setattr(pmu_live,"collect_loaded",collect)
    at=ouvrir(monkeypatch,False)
    assert calls==[(1,4)]
    assert any("9/9 · chargés" in x.value for x in at.success)
    next(x for x in at.radio if x.label=="Style").set_value("🏇 Performance").run()
    assert any("historiques détaillés : 9/9" in x.value for x in at.caption)
    at.run()
    assert not at.exception and calls==[(1,4)]
    # Manual retry refreshes the same course exactly once.
    next(b for b in at.button if b.key and b.key.startswith("hh_")).click().run()
    assert not at.exception and calls==[(1,4),(1,4)]
    attempts=at.session_state["hidden_attempts"]
    next(iter(attempts.values()))["at"]-=dt.timedelta(minutes=11)
    at.run()
    assert not at.exception and calls==[(1,4),(1,4),(1,4)]

def test_auto_history_failure_then_manual_recovery(monkeypatch):
    calls=[]
    def collect(day,course,partants):
        r,c=course["reunion"],course["course"]
        calls.append((r,c))
        if len(calls)==1: raise OSError("test réseau")
        return snapshot_fixture(day,r,c,count=3)
    monkeypatch.setattr(pmu_live,"collect_loaded",collect)
    at=ouvrir(monkeypatch,False)
    assert len(calls)==1 and any("0/9" in w.value for w in at.warning)
    next(x for x in at.radio if x.label=="Style").set_value("🏇 Performance").run()
    assert any("historiques détaillés : 0/9" in x.value for x in at.caption)
    at.run()
    assert len(calls)==1
    next(b for b in at.button if b.key and b.key.startswith("hh_")).click().run()
    assert not at.exception and len(calls)==2
    assert any("3/9 · chargés" in w.value for w in at.warning)
    assert any("historiques détaillés : 3/9" in x.value for x in at.caption)

def test_auto_history_no_request_after_start(monkeypatch):
    calls=[]
    monkeypatch.setattr(pmu_live,"collect_loaded",lambda *a: calls.append(a))
    at=ouvrir(monkeypatch,True)
    assert not calls and not any(b.key and b.key.startswith("hh_") for b in at.button)
    assert any("ANALYSE RÉTROSPECTIVE" in w.value for w in at.warning)

def test_auto_history_wrong_race_refused(monkeypatch):
    def collect(day,course,partants):
        return snapshot_fixture(day,course["reunion"],course["course"]+1)
    monkeypatch.setattr(pmu_live,"collect_loaded",collect)
    at=ouvrir(monkeypatch,False)
    assert any("0/9" in w.value for w in at.warning)
    assert not at.session_state["hidden_snapshots"]

def test_late_nonrunner_auto_refresh_and_archive_freeze(monkeypatch):
    import streamlit as st
    calls=[]
    def collect(day,course,partants):
        active=[p["num"] for p in partants if not p["non_partant"]]
        calls.append(active)
        s=snapshot_fixture(day,course["reunion"],course["course"])
        s["runners"]=[h for h in s["runners"] if h["num"] in active]
        return s
    monkeypatch.setattr(pmu_live,"collect_loaded",collect)
    at=ouvrir(monkeypatch,False)
    key=next(iter(at.session_state["archives"]))
    a=at.session_state["archives"][key]
    assert len(calls)==1
    ps=partants_demo()
    ps[0]["non_partant"]=True
    monkeypatch.setattr(pmu,"get_partants",lambda *a:ps)
    st.cache_data.clear()
    at.run()
    assert not at.exception and len(calls)==2 and 1 not in calls[-1]
    assert any("8/8 · chargés" in x.value for x in at.success)
    assert all(1 not in nums for nums in at.session_state["archives"][key]["tickets"].values())
    assert at.session_state["archives"][key] is not a
    at.button(key="retour_liste").click().run()
    at.button(key="btn_quinte").click().run()
    assert not at.exception and len(calls)==2
    latest=at.session_state["archives"][key].copy()
    c=dict(COURSE_DEMO,heure="00:00",terminee=True,statut_pmu="ARRIVEE_DEFINITIVE_COMPLETE",
           categorie_statut_pmu="TERMINEE",arrivee=[2,3,4,5,6],arrivee_officielle=True)
    monkeypatch.setattr(pmu,"lister_courses",lambda *a:[c])
    st.cache_data.clear()
    at.run()
    assert not at.exception and at.session_state["archives"][key]==latest

def test_bounded_history_timeout():
    import time
    from threading import Event
    gate=Event()
    start=time.monotonic()
    try:
        with pytest.raises(TimeoutError):
            pmu_live.bounded_history(gate.wait,timeout=.03)
        assert time.monotonic()-start<.5
    finally:
        gate.set()

def test_collect_loaded_reuses_existing_program_and_partants(monkeypatch):
    calls=[]
    def request(url):
        calls.append(url)
        return {"participants":[]}
    monkeypatch.setattr(pmu_live,"request_json",request)
    day=dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    c=dict(COURSE_DEMO,heure="23:59",statut_pmu="ROUGE_AUX_PARTANTS",categorie_statut_pmu="A_PARTIR")
    r=REAL_COLLECT_LOADED(day,c,partants_demo())
    assert len(calls)==1 and calls[0].endswith("/performances-detaillees/pretty")
    assert len(r["runners"])==10 and r["race_id"].endswith("R1C4")


# ---------------------------------------------------------------- 7 boutons identiques, tickets figés
GABY = "Gaby: 1 2 3 5\nZEturf : 1 6 2\nEquidia : 6 1 2\nJournal : 2 1 6"

def _style(at, nom):
    devant = next(x for x in at.radio if x.label == "Style")
    if nom in devant.options:
        devant.set_value(nom).run()
    else:                                                # rangé derrière « ➕ Autres styles »
        devant.set_value("➕ Autres styles").run()
        next(x for x in at.radio if x.label == "Autres styles").set_value(nom).run()
    assert not at.exception

STYLES7 = ["👍 Logique", "🏇 Performance", "😲 Surprises", "👴 Gaby", "⚖️ Équilibré", "👪 Pair / Impair", "🎲 Hasard pondéré"]

def _cartes(at):
    import re
    blocs = [m.value for m in at.markdown if 'class="ck-ticket"' in m.value and "par ordre de musique" not in m.value and "Groupe" not in m.value and "🏁 Arrivée" not in m.value]
    return [re.findall(r'class="n">([^<]+)<.*?class="e">.*?</div>((?:<span class="ck-num"[^>]*>\d+</span>)+)', b) for b in blocs]

def _nums(cartes):
    import re
    return {n: [int(x) for x in re.findall(r">(\d+)<", h)] for bloc in cartes for n, h in bloc}

def _partir(monkeypatch, at):
    import streamlit as st
    c = dict(COURSE_DEMO, heure="00:00", terminee=True, statut_pmu="ARRIVEE_DEFINITIVE_COMPLETE",
             categorie_statut_pmu="TERMINEE", arrivee=[2, 3, 4, 5, 6], arrivee_officielle=True)
    ps = partants_demo()
    for p in ps:
        p["cote"], p["musique"] = 60.0 - 5 * p["num"], "1a1a1a" if p["num"] > 7 else "0a0a0a"   # données changées après
    monkeypatch.setattr(pmu, "lister_courses", lambda *a: [c])
    monkeypatch.setattr(pmu, "get_partants", lambda *a: ps)
    st.cache_data.clear()
    # la capture a été faite avant le départ (ici : hier soir, pour un départ à 00:00)
    a = next(iter(at.session_state["archives"].values()))
    jour = dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    a["horodatage"] = (dt.datetime.combine(jour, dt.time(0, 0), tzinfo=ZoneInfo("Europe/Paris")) - dt.timedelta(minutes=9)).isoformat()
    at.run()
    assert not at.exception

def test_sept_boutons_meme_presentation(monkeypatch):
    at = ouvrir(monkeypatch, False)
    next(t for t in at.text_area if t.label.startswith("Pronostics")).set_value(GABY).run()
    assert next(x for x in at.radio if x.label == "Style").options == ["🧭 Déduction", "👨‍🍳 Recette du Coach", "🟠 ZE4", "👍 Logique", "🏇 Performance", "👪 Pair / Impair", "👴 Gaby", "😲 Surprises", "➕ Autres styles"]
    styles = ["🧭 Déduction"] + STYLES7
    for s in styles:
        _style(at, s)
        cartes = _cartes(at)
        assert len(cartes) == 2 and len(cartes[0]) == 3 and cartes[1], s
        assert [n for n, _ in cartes[0]] == ["Quinté+", "Quarté+", "Tiercé"], s
        assert not any("Explication indisponible" in c.value for c in at.caption), s

def test_tickets_figes_apres_depart(monkeypatch):
    at = ouvrir(monkeypatch, False)
    next(t for t in at.text_area if t.label.startswith("Pronostics")).set_value(GABY).run()
    _style(at, "🎲 Hasard pondéré")
    for _ in range(3):
        next(b for b in at.button if b.label == "🎲 Nouveau tirage").click().run()
    avant = {}
    styles = ["🧭 Déduction"] + STYLES7
    for s in styles:
        _style(at, s); avant[s] = _nums(_cartes(at))
    _style(at, "👪 Pair / Impair")
    next(x for x in at.radio if x.label.startswith("Version")).set_value("🅱️ Mixte").run()
    mixte = _nums(_cartes(at))
    radar = next(m.value for m in at.markdown if "Radar Hidden Horse :" in m.value).split(":**")[1]
    _partir(monkeypatch, at)
    assert _nums(_cartes(at)) == mixte
    next(x for x in at.radio if x.label.startswith("Version")).set_value("🅰️ Strict").run()
    for s in styles:
        _style(at, s)
        assert _nums(_cartes(at)) == avant[s], s
        assert any("Ticket figé" in c.value for c in at.caption)
        assert not any(b.label == "🎲 Nouveau tirage" for b in at.button)
    assert next(m.value for m in at.markdown if "Radar figé" in m.value).split(":**")[1] == radar

def test_course_avec_trio_seulement(monkeypatch):
    monkeypatch.setitem(COURSE_DEMO, "paris", ["TRIO", "COUPLE", "SIMPLE"])
    at = ouvrir(monkeypatch, False)
    for s in ("👍 Logique", "😲 Surprises", "👪 Pair / Impair"):
        _style(at, s)
        assert [n for n, _ in _cartes(at)[0]][:2] == ["Trio", "Couplé"], s

def test_gaby_automatique_puis_collee(monkeypatch):
    at = ouvrir(monkeypatch, False)
    _style(at, "👴 Gaby")
    assert any("Automatique, rien à coller" in c.value for c in at.caption)
    auto = _nums(_cartes(at))
    assert len(auto["Quinté+"]) == 5 and any("Pas de liste Equidia ici" in m.value and "peu adaptée" not in m.value for m in at.markdown)
    a = next(iter(at.session_state["archives"].values()))
    assert "Gaby auto · Quinté+" in a["tickets"] and "Gaby · Quinté+" not in a["tickets"]
    next(t for t in at.text_area if t.label.startswith("Pronostics")).set_value(GABY).run()
    assert not at.exception and not any("Automatique, rien à coller" in c.value for c in at.caption)
    a = next(iter(at.session_state["archives"].values()))
    assert "Gaby · Quinté+" in a["tickets"] and "Gaby auto · Quinté+" not in a["tickets"]
    next(t for t in at.text_area if t.label.startswith("Pronostics")).set_value("").run()
    assert _nums(_cartes(at)) == auto
    _partir(monkeypatch, at)
    assert _nums(_cartes(at)) == auto


def _zone(at):
    return next(t for t in at.text_area if t.label.startswith("Pronostics"))

def test_liste_collee_reste(monkeypatch):
    at = ouvrir(monkeypatch, False)
    _zone(at).set_value(GABY).run()
    poids = next(x for x in at.radio if x.label.startswith("Qui choisit"))
    assert poids.value == 100 and not any(s.key == "cons_poids" for s in at.slider)
    for v in (0, 50, 100):
        next(x for x in at.radio if x.label.startswith("Qui choisit")).set_value(v).run()
        assert not at.exception and _zone(at).value == GABY
        assert any("Sources lues" in m.value for m in at.markdown)      # le résultat reste aussi
    next(x for x in at.radio if x.label.startswith("Qui choisit")).set_value(50).run()
    next(b for b in at.button if "Retour" in b.label).click().run()
    assert not any(t.label.startswith("Pronostics") for t in at.text_area)
    at.button(key="btn_quinte").click().run()
    assert not at.exception and _zone(at).value == GABY
    assert next(x for x in at.radio if x.label.startswith("Qui choisit")).value == 50
    _style(at, "👴 Gaby")
    assert any("Ta liste collée est utilisée" in c.value for c in at.caption)
    # nouvelle session (autre téléphone, page rechargée)
    at2 = ouvrir(monkeypatch, False, vider=False)
    assert _zone(at2).value == GABY
    next(b for b in at2.button if "Effacer la liste" in b.label).click().run()
    assert not at2.exception and _zone(at2).value == ""
    assert _zone(ouvrir(monkeypatch, False, vider=False)).value == ""

def test_liste_autre_course_signalee(monkeypatch):
    at = ouvrir(monkeypatch, False)
    _zone(at).set_value("Gaby: 1 2 3 29").run()
    _style(at, "👴 Gaby")
    assert any("N°29 ne court pas ici" in c.value for c in at.caption)

def test_equidia_chargee_toute_seule(monkeypatch):
    avis = [("Equidia", [1, 2, 3, 5]), ("Le Parisien", [6, 1, 2, 3]), ("Europe 1", [2, 6, 1, 4]), ("Paris-Turf", [1, 6, 2, 5])]
    monkeypatch.setitem(PRONOS_PMU, "v", {"equidia": avis[0], "avis": avis, "etat": "Equidia trouvé"})
    at = ouvrir(monkeypatch, False)
    _style(at, "👴 Gaby")
    assert any("Liste d'Equidia chargée toute seule" in c.value for c in at.caption)
    assert any("La liste d'Equidia" in m.value and "1 · 2 · 3 · 5" in m.value for m in at.markdown)
    seule = _nums(_cartes(at))["Couplé"]
    assert not set(seule) & {1, 2, 3, 5}
    assert "Gaby · Quinté+" in next(iter(at.session_state["archives"].values()))["tickets"]
    # une liste collée passe devant ; même liste collée = mêmes oubliés
    _zone(at).set_value("Gaby: 1 2 3 5").run()
    assert any("Ta liste collée est utilisée" in c.value for c in at.caption)
    assert _nums(_cartes(at))["Couplé"] == seule
    next(b for b in at.button if "Effacer la liste" in b.label).click().run()
    next(b for b in at.button if "Remplir avec la presse du PMU (4)" in b.label).click().run()
    assert not at.exception and "Gaby" not in _zone(at).value and _zone(at).value.startswith("Equidia : 1 2 3 5")
    assert _zone(at).value.count("1 2 3 5") == 1 and "Europe 1 : 2 6 1 4" in _zone(at).value
    assert _nums(_cartes(at))["Couplé"] == seule                         # même référence, mêmes oubliés
    ligne = [m.value for m in at.markdown if "Oubliés par" in m.value]
    assert len(ligne) == 1 and "Oubliés par Equidia" in ligne[0]
    _partir(monkeypatch, at)                                             # après le départ : la même ligne, figée
    assert [m.value for m in at.markdown if "Oubliés par" in m.value] == ligne
    assert any("Sources lues : 4" in m.value for m in at.markdown)

def test_equidia_autre_course_ignoree(monkeypatch):
    monkeypatch.setitem(PRONOS_PMU, "v", {"equidia": ("Equidia", [1, 2, 28]), "avis": [("Equidia", [1, 2, 28])], "etat": "x"})
    at = ouvrir(monkeypatch, False)
    _style(at, "👴 Gaby")
    assert any("Automatique, rien à coller" in c.value for c in at.caption)

def test_captures_survivent_a_une_page_rechargee(monkeypatch):
    at = ouvrir(monkeypatch, False)
    cle, a = next(iter(at.session_state["archives"].items()))
    at2 = ouvrir(monkeypatch, True, vider=False)          # nouvelle session, course finie
    assert at2.session_state["archives"][cle]["horodatage"] == a["horodatage"]

def test_quand_recharger():
    import ast, datetime as d
    src = APP if isinstance(APP, str) else str(APP)
    arbre = ast.parse(open(src, encoding="utf-8").read())
    ns = {"dt": d}
    noms = ("etat_course", "doit_recharger")
    exec(compile(ast.Module([n for n in arbre.body if getattr(n, "name", "") in noms], []), src, "exec"), ns)
    f, dep = ns["doit_recharger"], d.datetime(2026, 12, 23, 15, 57)
    apres = dep + d.timedelta(minutes=10)
    vide, prov, offi = ((), False), {"arrivee": [5, 12, 4]}, {"arrivee": [5, 12, 4], "arrivee_officielle": True}
    assert not f(vide, True, None, dep, dep - d.timedelta(seconds=5)) and f(vide, True, None, dep, dep)
    assert not f(vide, False, None, dep, apres) and not f(vide, False, {"arrivee": []}, dep, apres)
    assert f(vide, False, prov, dep, apres)
    assert not f(((5, 12, 4), False), False, prov, dep, apres) and f(((5, 12, 4), False), False, offi, dep, apres)


def test_deduction_reponse_unique_et_figee(monkeypatch):
    base = partants_demo()                                # 13 partants : assez pour un oublié
    plus = [dict(p, num=len(base) + i + 1, nom=f"EXTRA {i}", cote=12.0 + 4 * i, cote_ref=12.0 + 4 * i)
            for i, p in enumerate(base[-4:])]
    monkeypatch.setitem(globals(), "partants_demo", lambda: base + plus)
    at = ouvrir(monkeypatch, False)
    assert next(x for x in at.radio if x.label == "Style").value == "🧭 Déduction"      # ouvert dessus
    fiche = [m.value for m in at.markdown if "Solides :" in m.value]
    assert len(fiche) == 1 and "/6)" in fiche[0] and "L'oublié à glisser" in fiche[0]
    tickets = _nums(_cartes(at))
    import re
    oublie = int(re.search(r"glisser : \*\*(\d+)", fiche[0])[1])
    assert tickets["Quinté+"][-1] == oublie and len(set(tickets["Quinté+"])) == 5
    solides = [int(x) for x in re.findall(r"\*\*(\d+)\*\* \(", fiche[0].split("\n")[0])]
    assert tickets["Quinté+"][:min(4, len(solides))] == solides[:4]
    a = next(iter(at.session_state["archives"].values()))
    assert a["tickets"]["Déduction · Quinté+"] == tickets["Quinté+"]
    autre = [m.value for m in at.markdown if "La version avec l'oublié" in m.value]
    assert len(autre) == 1
    for pari, k in (("Tiercé", 3), ("Quarté+", 4)):
        t = a["tickets"][f"Déduction oublié · {pari}"]
        assert len(set(t)) == k and t[-1] == oublie and t[:-1] == [n for n in tickets["Quinté+"] if n != oublie][:k - 1]
        assert " · ".join(map(str, t)) in autre[0]
    _style(at, "👨‍🍳 Recette du Coach")
    recette = _nums(_cartes(at))
    assert set(recette) <= {"Quinté+", "Quarté+", "Tiercé", "Trio", "Super 4", "Multi en 4"} and len(recette["Quinté+"]) == 5
    assert all(t[-1] == oublie and len(set(t)) == len(t) and t[0] == solides[0] for t in recette.values())
    assert a["tickets"]["Recette · Quinté+"] == recette["Quinté+"]
    _style(at, "🧭 Déduction")
    assert "Déduction oublié · Couplé placé" not in a["tickets"] and "Déduction oublié · Quinté+" not in a["tickets"]
    _partir(monkeypatch, at)
    assert [m.value for m in at.markdown if "Solides :" in m.value] == fiche and _nums(_cartes(at)) == tickets
    assert [m.value for m in at.markdown if "La version avec l'oublié" in m.value] == autre


def test_cuisiner():
    import ast
    src = open(APP, encoding="utf-8").read()
    noeuds = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "cuisiner"
              or isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "RECETTE"]
    ns = {}
    exec(compile(ast.Module(noeuds, []), "app", "exec"), ns)
    f = ns["cuisiner"]
    d = {"solides": [4, 9], "discuter": [10, 5, 6], "oublie": 6, "ordre": [4, 9, 10, 5, 6, 1, 2]}
    assert (f(d, 3), f(d, 4), f(d, 5)) == ([4, 10, 6], [4, 9, 10, 6], [4, 9, 10, 5, 6])
    assert f({**d, "discuter": [6]}, 3) == [4, 9, 6]                 # rien à discuter : le suivant dans les votes
    assert f({**d, "solides": []}, 3) == [] == f({**d, "oublie": None}, 3) == f({}, 3) == f(d, 2)


def test_recette_petite_course_et_message(monkeypatch):
    import re
    base = partants_demo()
    monkeypatch.setitem(COURSE_DEMO, "paris", ["SIMPLE", "COUPLE", "TRIO", "SUPER_QUATRE"])
    actifs = [p for p in base if not p.get("non_partant")]
    monkeypatch.setitem(globals(), "partants_demo", lambda: [dict(p) for p in actifs[:6]])
    at = ouvrir(monkeypatch, False)
    _style(at, "👨‍🍳 Recette du Coach")
    texte = [m.value for m in at.markdown if "3 forts + 1 à choisir" in m.value]
    assert len(texte) == 1 and not any("Solides :" in m.value for m in at.markdown)
    l = [[int(x) for x in re.findall(r"\d+", g)] for g in re.findall(r": \*\*([\d · ]+)\*\*", texte[0])]
    assert [len(x) for x in l] == [2, 3, 4, 4] and l[0] == l[2][:2] and l[1] == l[2][:3] == l[3][:3] and l[2][3] != l[3][3]
    a = next(iter(at.session_state["archives"].values()))
    assert a["tickets"]["Recette petite · Trio"] == l[1] and not any(k.startswith("Recette · ") for k in a["tickets"])
    cartes = _nums(_cartes(at))
    assert cartes["Super 4"] == l[2]
    _partir(monkeypatch, at)
    assert [m.value for m in at.markdown if "3 forts + 1 à choisir" in m.value] == texte
    fin = _nums(_cartes(at)[:1])                          # la zone Mon ticket seulement
    assert fin == {k: cartes[k] for k in fin} and set(fin) == {"Couplé", "Trio", "Super 4"}
    # 4 partants : on dit pourquoi
    monkeypatch.setitem(globals(), "partants_demo", lambda: [dict(p) for p in actifs[:4]])
    at = ouvrir(monkeypatch, False)
    _style(at, "👨‍🍳 Recette du Coach")
    assert any("4 partants, il en faut au moins 5" in m.value for m in at.markdown)


def test_ze4_places_et_capture(monkeypatch):
    def ze4(at):
        import re
        m = [m.value for m in at.markdown if '"n">ZE4<' in m.value]
        assert len(m) == 1
        return [int(x) for x in re.findall(r'ck-num">(\d+)<', m[0])], m[0]
    base = [p for p in partants_demo() if not p.get("non_partant")]
    monkeypatch.setitem(globals(), "partants_demo", lambda: [dict(p) for p in base[:7]])
    at = ouvrir(monkeypatch, False)
    _style(at, "🟠 ZE4")
    (a, b, c, d), html = ze4(at)
    assert "ordre exact" in html
    clic = lambda debut: next(x for x in at.button if x.label.startswith(debut)).click().run()
    clic("3e : "); assert ze4(at)[0] == [a, c, b, d]
    clic("1er : "); assert ze4(at)[0] == [c, b, d, a]
    vus = set()
    for _ in range(4):
        clic("🔁"); t = ze4(at)[0]; assert t[:3] == [c, b, d] and len(set(t)) == 4; vus.add(t[3])
    assert len(vus) == 4 and t == [c, b, d, a]                       # les 4 autres chevaux, puis retour
    clic("🔁"); choisi = ze4(at)[0]
    _style(at, "👴 Gaby"); _style(at, "🟠 ZE4")
    assert ze4(at)[0] == choisi                                      # gardé en changeant de bouton
    assert next(iter(at.session_state["archives"].values()))["tickets"]["ZE4 · Super 4"] == choisi
    _partir(monkeypatch, at)
    assert ze4(at)[0] == choisi and not any(x.label.startswith("🔁") for x in at.button)


def test_ze4_sans_ordre_et_remise_au_depart(monkeypatch):
    base = partants_demo()
    monkeypatch.setitem(globals(), "partants_demo", lambda: base + [dict(base[-1], num=len(base) + i, nom=f"X{i}") for i in (1, 2)])
    at = ouvrir(monkeypatch, False)
    _style(at, "🟠 ZE4")
    avant = [m.value for m in at.markdown if '"n">ZE4<' in m.value]
    assert "peu importe l'ordre" in avant[0]
    next(x for x in at.button if x.label.startswith("2e : ")).click().run()
    assert [m.value for m in at.markdown if '"n">ZE4<' in m.value] != avant
    next(x for x in at.button if x.label.startswith("↩️")).click().run()
    assert not at.exception and [m.value for m in at.markdown if '"n">ZE4<' in m.value] == avant
