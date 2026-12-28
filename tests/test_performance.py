import copy
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import pytest
import performance as p
from demo import COURSE_DEMO, partants_demo
from pmu_client import normaliser_partant
from simulation import probabilites

def sample(discipline="Attelé"):
    return dict(COURSE_DEMO,discipline=discipline),partants_demo()

def test_weights_and_profiles():
    assert all(abs(sum(v.values())-1)<1e-10 for v in p.PROFILES.values())
    assert [p.profile(d) for d in ("Plat","Attelé","Monté","Haies","Steeple","Inconnue")]==["plat","trot","trot","obstacle","obstacle","general"]

def test_independent_market_and_result():
    c,ps=sample()
    a=p.analyse(c,ps,simulations=600)
    other=copy.deepcopy(ps)
    for x in other:
        x.update(cote=999-x["num"],cote_ref=2,place=x["num"],avis=10)
    b=p.analyse(c,other,simulations=600)
    assert a==b
    assert a["tickets"]
    assert all(7 not in seq and len(seq)==len(set(seq)) for seq in a["tickets"].values())
    assert all(0<=r["top1"]<=r["top2"]<=r["top3"]<=r["top4"]<=r["top5"]<=1 for r in a["rows"])

def test_games_small_and_subtypes():
    c,ps=sample()
    c.update(paris=["SIMPLE","COUPLE","QUINTE"],types_paris=["SIMPLE_PLACE","COUPLE_GAGNANT","QUINTE_PLUS"])
    r=p.analyse(c,ps[:4],simulations=300)
    assert {g[1] for g in r["games"]}=={"Simple placé","Couplé gagnant"}
    assert all("Quinté" not in k for k in r["tickets"])
    c["paris"]=[]
    assert not p.analyse(c,ps,simulations=300)["tickets"]

def test_no_data_no_tickets():
    c,_=sample()
    assert not p.analyse(c,[{"num":1},{"num":2}],simulations=300)["tickets"]

def test_hidden_quota_and_family():
    c,ps=sample()
    r=p.analyse(c,ps,hidden=[3,4,8],simulations=10000)
    t=r["tickets"]
    assert {3,4,8}<=set(t["Hidden Horse · Quinté+"])
    assert "Family strict · Trio" in t and "Mix Performance · Simple placé" in t
    assert not any(k.startswith("Hidden Horse") for k in p.analyse(c,ps,simulations=300)["tickets"])

def test_snapshot_context_and_expiry():
    c,ps=sample()
    now=datetime.now(timezone.utc)
    day=now.date().isoformat()
    horses=[{"num":x["num"],"nom":x["nom"],"non_partant":x["non_partant"],"musique":x["musique"]} for x in ps]
    horses[0]["history"]=[{"date":(now-timedelta(days=5)).isoformat(),"known_at":now.isoformat(),
       "discipline":"a","status":"ranked","rank":2,"field_size":12,"distance":2700}]
    s={"race_id":f"{day}-R{c['reunion']}C{c['course']}","start_at":(now+timedelta(hours=1)).isoformat(),
       "as_of":now.isoformat(),"discipline":"a","distance":2700,"runners":horses}
    rows,_=p.score_runners(c,ps,s,day,now)
    assert rows[0]["history"]==1 and rows[0]["factors"]["distance"] is not None
    expired,_=p.score_runners(c,ps,s,day,now+timedelta(hours=2))
    assert expired[0]["history"]==0 and expired[0]["factors"]["distance"] is None
    wrong,_=p.score_runners(c,ps,s,"2000-01-01",now)
    assert wrong[0]["history"]==0

def test_objective_evaluation():
    assert p.evaluate("Performance · 2 sur 4",[2,4],[1,2,3,4,5],12)["complete"]
    assert not p.evaluate("Performance · Super 4",[2,1,3,4],[1,2,3,4,5],12)["complete"]
    assert p.evaluate("Performance · Simple placé",[3],[1,2,3],12)["complete"]
    assert not p.evaluate("Performance · Simple placé",[3],[1,2,3],6)["complete"]
    assert p.evaluate("Performance · Quinté+",[1,2,3,4,5],[1,2],12) is None

def test_missing_market_and_career():
    x=normaliser_partant({"numPmu":1})
    assert all(x[k] is None for k in ("courses","victoires","places","gains_carriere"))
    d=pd.DataFrame({"score":[70,50],"cote":[2,None]})
    assert np.allclose(probabilites(d,.5),probabilites(d,0)) == False

def test_comparison_same_races_only():
    def row(method,course,ok,prospectif=True):
        return {"Sélection":f"📌 {method} · Trio","Course":course,"Complet":ok,"Prospectif":prospectif}
    rows=[row("Performance","A",True),row("Performance","B",True),
          row("Hidden Horse","A",False),row("Hidden Horse","B",True,False)]
    result=p.comparable_summary(rows)
    assert len(result)==2 and all(r["Courses communes"]==1 for r in result)
    assert {r["Moteur"]:r["Objectifs complets (%)"] for r in result}=={"Performance":100,"Hidden Horse":0}

def test_performance_seventeen_runners_ten_seeds():
    c,ps=sample()
    ps=[dict(ps[i%len(ps)],num=i+1,nom=f"Test {i+1}",non_partant=False) for i in range(17)]
    tickets=[p.analyse(c,ps,simulations=10000,seed=i)["tickets"]["Performance · Quinté+"] for i in range(10)]
    assert all(t==tickets[0] for t in tickets)

def test_partial_odds_keep_market_and_majority_missing_ignores():
    df=pd.DataFrame({"score":[50,50,50,50,50],"cote":[2.,4.,8.,16.,None]})
    probs=probabilites(df,1)
    assert probs[0]>probs[1]>probs[2]>probs[3]
    assert probs[3]==probs[4]
    df.loc[[1,2],"cote"]=None
    assert np.allclose(probabilites(df,1),probabilites(df,0))


def test_bilan_non_vide_avec_gaby_et_gaby_auto():
    from performance import comparable_summary
    r = lambda c, m, ok: {"Prospectif": True, "Course": c, "Sélection": f"📌 {m} · Trio", "Complet": ok}
    lignes = comparable_summary([r("A", "Logique", True), r("A", "Performance", False), r("A", "Gaby", True),
                                 r("B", "Logique", False), r("B", "Performance", False), r("B", "Gaby auto", False),
                                 r("B", "Déduction oublié", True)])
    d = {x["Moteur"]: (x["Courses communes"], x["Objectifs complets (%)"]) for x in lignes}
    assert d == {"Logique": (2, 50.0), "Performance": (2, 0.0), "Gaby": (1, 100.0), "Gaby auto": (1, 0.0),
                 "Déduction oublié": (1, 100.0)}
