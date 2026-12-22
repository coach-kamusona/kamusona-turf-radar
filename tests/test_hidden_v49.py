from datetime import datetime, timedelta, timezone
import pandas as pd
import pytest
from radar_hidden import classer,before_start,evaluation
from consensus import tickets_caches

def fixtures():
    # synthetic only, separate from actual app data
    ps=[{"num":n,"nom":f"Fixture {n}","musique":"3a4a5a3a","cote":float(n+2),"non_partant":n==12} for n in range(1,13)]
    t=pd.DataFrame({"num":range(1,13),"p_top2":[.6]*2+[.05]*10,"p_top5":[.8]*2+[.4]*10})
    return ps,t

def test_three_hidden_quinte_and_unique():
    assert tickets_caches([16,7,2,5,13,14],[5,13,14])["Quinté+"]==[16,7,5,13,14]
    assert tickets_caches([1,1,2,3,4,5],[5,5,4,3])["Quinté+"]==[1,2,5,4,3]
    assert tickets_caches([1,2,3,4,5],[5])["Quinté+"]==[1,2,3,4,5]

def test_candidates_and_np():
    ps,t=fixtures()
    r=classer(ps,t,"A: 1 2 3 4 5 6 7 8\nB: 1 2 3 4 5 6 7 8\nC: 1 2 3 4 5 6 7 8")
    assert len(r["candidates"])==3 and 12 not in r["candidates"]
    assert len(r["baseline"])==len(r["candidates"])
    assert r["sources"]==3
    assert {x["num"] for x in r["rows"]}==set(range(1,12))

def test_no_forced_selection_missing():
    ps,t=fixtures()
    for p in ps:p["cote"]=None;p["musique"]=""
    r=classer(ps,t)
    assert r["candidates"]==[] and not r["market_complete"]

def test_press_validation_and_incomplete_market():
    ps,t=fixtures()
    for p in ps:p["cote"]=None
    r=classer(ps,t,"A: 1 2 3\nB: 1 2 3\nC: 99")
    assert not r["sources"] or all(x["cites"] is None for x in r["rows"])
    assert not r["candidates"]

def test_archive_and_target():
    now=datetime.now(timezone.utc)
    assert before_start({"avant_depart":True,"horodatage":now.isoformat()},now+timedelta(hours=1))
    assert not before_start({"avant_depart":True,"horodatage":now.isoformat()},now-timedelta(hours=1))
    assert evaluation([5,13,14],[14,2,3,9,1])=={"top5":1,"places35":0,"gagnant":1}

def test_live_snapshot_matching():
    ps,t=fixtures()
    now=datetime.now(timezone.utc)
    active=[{"num":p["num"],"nom":p["nom"],"musique":p["musique"],"non_partant":p["non_partant"]} for p in ps]
    active[0]["history"]=[{"date":(now-timedelta(days=5)).isoformat(),"known_at":now.isoformat(),"discipline":"a","status":"ranked","rank":3,"distance":2700,"field_size":12}]
    race={"race_id":"TEST","start_at":(now+timedelta(hours=1)).isoformat(),"as_of":now.isoformat(),"discipline":"a","distance":2700,"runners":active}
    assert classer(ps,t,snapshot=race)["historical"]
    with pytest.raises(ValueError):classer(ps,t,snapshot=race,now=now+timedelta(hours=2))
    race["runners"][0]["nom"]="wrong"
    with pytest.raises(ValueError):classer(ps,t,snapshot=race)


def test_hidden_excludes_favorites_unknown_and_explicit_bases():
    ps,t=fixtures()
    for p in ps:
        p["cote"]=20.0
    ps[8]["cote"]=5.9
    ps[9]["cote"]=None
    r=classer(ps,t,"A: 1 2 3\nB: 1 2 3\nC: 1 2 3",bases=(8,11))
    assert r["candidates"]
    assert not set(r["candidates"]) & {1,2,8,9,10,11,12}
    assert all(x["cote"]>=6 for x in r["rows"] if x["qualifie"])
