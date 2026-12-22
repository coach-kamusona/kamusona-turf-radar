"""Independent sporting features, all scores on [0,1], None = unavailable.
Heuristic V1 weights are not learned. Correlated observations grouped."""
from datetime import timezone
import math
import numpy as np
from radar_schema import num, stamp
from radar_music import parse_music

def clip(x):
    return float(np.clip(x,0,1))

def smoothed(values, prior=.5, strength=3):
    return None if not values else float((sum(values)+prior*strength)/(len(values)+strength))

def perf(rank, status, field=None):
    if status in {"dq","fall","stopped","unknown"}:
        return None
    if status=="unplaced":
        return .15
    if rank is None:
        return None
    return clip(1-(rank-1)/max(1,field-1)) if field and field>=rank and field>1 else clip((10-rank)/9)

def mean(vals):
    vals=[v for v in vals if v is not None]
    return None if not vals else float(np.mean(vals))

def features(h,race):
    d=race["discipline"]
    parsed,unknown=parse_music(h.get("musique"))
    runs=[p for p in parsed if p.discipline==d]
    hist=sorted((p for p in h.get("history",[]) if p.get("discipline")==d),key=lambda p:stamp(p["date"]),reverse=True)
    music_vals=[(perf(p.rank,p.status),.82**i) for i,p in enumerate(runs[:12]) if perf(p.rank,p.status) is not None]
    music_form=sum(v*w for v,w in music_vals)/sum(w for _,w in music_vals) if music_vals else None
    records=[(num(p.get("rank")),p["status"],num(p.get("field_size"))) for p in hist[:12]] if hist else [(p.rank,p.status,None) for p in runs[:12]]
    good=[perf(*r) for r in records]
    valid=[v for v in good if v is not None]
    recent=[(v,.82**i) for i,v in enumerate(good) if v is not None]
    form=sum(v*w for v,w in recent)/sum(w for _,w in recent) if recent else None
    places=[float(rank is not None and 3<=rank<=5) for rank,status,_ in records if status in {"ranked","unplaced"}]
    fails=[float(status in {"dq","fall","stopped"}) for _,status,_ in records if status!="unknown"]
    rebound=None
    if len(records)>=3 and good[0] is not None and good[0]<.35:
        prev=mean(good[1:5])
        rebound=prev if prev is not None else None
    trend=None
    if len(valid)>=4:
        trend=clip(.5+(mean(valid[:2])-mean(valid[2:]))/2)
    def matched(pred):
        values=[perf(num(p.get("rank")),p["status"],num(p.get("field_size"))) for p in hist if pred(p)]
        return smoothed([v for v in values if v is not None])
    dist=num(race.get("distance"))
    distance=matched(lambda p:dist is not None and num(p.get("distance")) is not None and abs(num(p["distance"])-dist)<=.1*dist)
    track=matched(lambda p:bool(race.get("track")) and p.get("track")==race.get("track_normalized",race["track"]))
    ground=matched(lambda p:bool(race.get("ground")) and p.get("ground")==race.get("ground_normalized",race["ground"]))
    driver=matched(lambda p:bool(h.get("driver")) and p.get("driver")==h["driver"])
    equipment=matched(lambda p:bool(h.get("equipment")) and p.get("equipment")==h["equipment"])
    trainer=matched(lambda p:bool(h.get("trainer")) and p.get("trainer")==h["trainer"])
    allocation=num(race.get("price"))
    category=matched(lambda p:(bool(race.get("category")) and p.get("category")==race["category"]) or
        (allocation is not None and allocation>0 and num(p.get("allocation")) is not None and .6*allocation<=num(p.get("allocation"))<=1.5*allocation))
    # Relative performance adjusted by documented beaten lengths only; no invented excuses.
    margins=[math.exp(-max(0,num(p["beaten_lengths"]))/5) for p in hist if num(p.get("beaten_lengths")) is not None and p["status"]=="ranked"]
    hidden=smoothed(margins)
    days=(stamp(race["as_of"])-stamp(hist[0]["date"])).total_seconds()/86400 if hist else None
    freshness=matched(lambda p:days is not None and num(p.get("days_since_previous")) is not None and abs(num(p["days_since_previous"])-days)<=10)
    # Optional source-supplied historical contextual rates: only explicitly point-in-time values.
    def rate(k):
        x=num(h.get(k))
        return x if x is not None and 0<=x<=1 else None
    risk=smoothed(fails,prior=.12,strength=5)
    features={"forme":form,"places_3_5":smoothed(places,prior=.2),"rebond":rebound,"progression":trend,
        "classe":category,"distance":distance,"hippodrome":track,"terrain":ground,
        "engagement":rate("engagement_score"),"equipement":equipment,"pilote":rate("driver_rate"),
        "couple":driver,"entraineur":mean([trainer,rate("trainer_rate")]),"fraicheur":freshness,
        "forme_cachee":hidden,"risque":risk}
    groups={"performance":mean([form,trend,rebound,hidden]),"places":features["places_3_5"],
            "conditions":mean([category,distance,track,ground,features["engagement"],equipment,freshness]),
            "entourage":mean([features["pilote"],driver,features["entraineur"]])}
    weights={"performance":.50,"places":.15,"conditions":.25,"entourage":.10}
    # Unavailable groups contribute neutral prior, not zero. Shrink sparse history.
    centered=sum(weights[k]*((v-.5) if v is not None else 0) for k,v in groups.items())
    group_members={"performance":[form,trend,rebound,hidden],"places":[features["places_3_5"]],
                   "conditions":[category,distance,track,ground,features["engagement"],equipment,freshness],
                   "entourage":[features["pilote"],driver,features["entraineur"]]}
    coverage=sum(weights[k]*sum(v is not None for v in group_members[k])/len(group_members[k]) for k in group_members)
    confidence=clip(coverage*min(1,len(records)/6))
    score=.5+centered*min(1,len(records)/5)
    return {"features":features,"groups":groups,"tech_score":score,"confidence":confidence,
            "risk":risk if risk is not None else .12,"risk_known":risk is not None,
            "music_form":music_form,"music_count":len(runs),"history_count":len(hist),"unknown_music":unknown,
            "days_since_last":days}
