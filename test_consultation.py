"""Régression : la consultation après départ n'est pas bloquée."""
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
from streamlit.testing.v1 import AppTest
import pmu_client as pmu
import radar_hidden
import pytest

@pytest.fixture(autouse=True)
def mock_history_default(monkeypatch):
    def unavailable(*a):
        raise OSError('PMU simulé indisponible')
    monkeypatch.setattr(radar_hidden,'collect_live',unavailable)
from demo import COURSE_DEMO, partants_demo

APP = str(Path(__file__).resolve().parents[1] / "app.py")

def ouvrir(monkeypatch, terminee):
    import streamlit as st
    st.cache_data.clear()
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
        t = next(t for t in at.toggle if label in t.label)
        t.set_value(True).run()
        assert not at.exception

def test_course_future(monkeypatch):
    at = ouvrir(monkeypatch, False)
    assert not any("ANALYSE RÉTROSPECTIVE" in w.value for w in at.warning)
    assert any("Garder ces pronostics avant le départ" in b.label for b in at.button)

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
    psel=next(x for x in at.selectbox if x.label=="Moteur des tickets")
    assert psel.value=="Performance"
    cards=[m.value for m in at.markdown if "Simple gagnant" in m.value and "ck-ticket" in m.value]
    assert cards and "Quinté+" not in cards[0]
    for family in psel.options:
        next(x for x in at.selectbox if x.label=="Moteur des tickets").select(family).run()
        assert not at.exception
    next(b for b in at.button if "Garder ces pronostics avant le départ" in b.label).click().run()
    assert not at.exception
    bank=at.session_state["archives"]
    a=next(iter(bank.values()))
    assert a["avant_depart"] and "Performance · Trio" in a["tickets"]
    assert "Performance · Quinté+" not in a["tickets"]

def test_performance_after_arrival(monkeypatch):
    at=ouvrir(monkeypatch,True)
    sel=next(x for x in at.selectbox if x.label=="Moteur des tickets")
    assert sel.value=="Performance"
    assert any("Simple placé" in m.value and "ck-ticket" in m.value for m in at.markdown)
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
    def collect(day,r,c):
        calls.append((r,c))
        return snapshot_fixture(day,r,c)
    monkeypatch.setattr(radar_hidden,"collect_live",collect)
    at=ouvrir(monkeypatch,False)
    assert calls==[(1,4)]
    assert any("9/9 chevaux" in x.value for x in at.success)
    assert any("historiques détaillés : 9/9" in x.value for x in at.caption)
    at.run()
    assert not at.exception and calls==[(1,4)]
    # Manual retry refreshes the same course exactly once.
    next(b for b in at.button if "Recharger les performances" in b.label).click().run()
    assert not at.exception and calls==[(1,4),(1,4)]

def test_auto_history_failure_then_manual_recovery(monkeypatch):
    calls=[]
    def collect(day,r,c):
        calls.append((r,c))
        if len(calls)==1: raise OSError("test réseau")
        return snapshot_fixture(day,r,c,count=3)
    monkeypatch.setattr(radar_hidden,"collect_live",collect)
    at=ouvrir(monkeypatch,False)
    assert len(calls)==1 and any("0/9" in w.value for w in at.warning)
    assert any("historiques détaillés : 0/9" in x.value for x in at.caption)
    at.run()
    assert len(calls)==1
    next(b for b in at.button if "Recharger les performances" in b.label).click().run()
    assert not at.exception and len(calls)==2
    assert any("3/9 chevaux" in w.value for w in at.warning)
    assert any("historiques détaillés : 3/9" in x.value for x in at.caption)

def test_auto_history_no_request_after_start(monkeypatch):
    calls=[]
    monkeypatch.setattr(radar_hidden,"collect_live",lambda *a: calls.append(a))
    at=ouvrir(monkeypatch,True)
    assert not calls and not any("Recharger les performances" in b.label for b in at.button)
    assert any("ANALYSE RÉTROSPECTIVE" in w.value for w in at.warning)

def test_auto_history_wrong_race_refused(monkeypatch):
    def collect(day,r,c):
        return snapshot_fixture(day,r,c+1)
    monkeypatch.setattr(radar_hidden,"collect_live",collect)
    at=ouvrir(monkeypatch,False)
    assert any("0/9" in w.value for w in at.warning)
    assert not at.session_state["hidden_snapshots"]
