"""By Coach Kamusona. Model estimates, not calibrated forecasts."""
from dataclasses import dataclass, asdict
import numpy as np
from radar_schema import validate, active, num, stamp, snapshot_hash
from radar_features import features

@dataclass(frozen=True)
class Config:
    simulations:int=10000
    seed:int=42
    temperature:float=1.
    min_sources:int=3
    neglected_share:float=.30
    min_confidence:float=.35
    max_candidates:int=3
    def __post_init__(self):
        if not 100<=self.simulations<=200000 or not .1<=self.temperature<=10 or self.seed<0:
            raise ValueError("Paramètres simulation invalides")
        if not 1<=self.min_sources<=100 or not 0<=self.neglected_share<=1 or not 0<=self.min_confidence<=1 or not 0<=self.max_candidates<=10:
            raise ValueError("Paramètres radar invalides")

def press_data(race,nums):
    sources={}
    for p in race.get("press",[]):
        key=" ".join(p["source"].casefold().split())
        values=list(dict.fromkeys(int(n) for n in p["numbers"] if int(n) in nums))
        if values and key not in sources:
            sources[key]=values[:8]
    counts={n:0 for n in nums}; scores={n:0. for n in nums}
    for values in sources.values():
        for i,n in enumerate(values):
            counts[n]+=1
            scores[n]+=(8-i)/8
    N=len(sources)
    return N,{n:counts[n]/N if N else None for n in nums},{n:scores[n]/N if N else None for n in nums}

def market_data(horses):
    raw={}
    for h in horses:
        o=num(h.get("odds"))
        raw[int(h["num"])]=o if o is not None and o>1 else None
    valid=[1/v for v in raw.values() if v is not None]
    complete=len(valid)==len(horses)
    # This is a relative win-market proxy, not a place probability.
    return raw, {n: (1/v/sum(valid) if v is not None and complete else None) for n,v in raw.items()}

def ranks(values, high=True):
    return {n:(1+sum((x>v if high else x<v) for x in values.values() if x is not None) if v is not None else None) for n,v in values.items()}

def draw_orders(logit, risks, cfg):
    """Yield joint finish orders as integer indices; -1 is a vacant position."""
    logit=np.asarray(logit,float)/cfg.temperature
    risks=np.asarray(risks,float)
    if len(logit)!=len(risks) or not np.isfinite(logit).all() or not np.isfinite(risks).all() or ((risks<0)|(risks>1)).any():
        raise ValueError("Paramètres de simulation invalides")
    n=len(logit)
    rng=np.random.default_rng(cfg.seed)
    for start in range(0,cfg.simulations,2048):
        batch=min(2048,cfg.simulations-start)
        removed=rng.random((batch,n))<risks
        scores=logit+rng.gumbel(size=(batch,n))
        scores[removed]=-np.inf
        order=np.argsort(-scores,axis=1,kind="stable")
        order=np.where(np.take_along_axis(removed,order,axis=1),-1,order)
        yield order,removed

def simulate(logit, risks, cfg):
    """Marginals from the same joint PL finish-order generator."""
    n=len(logit)
    counts=np.zeros((n,5),dtype=np.int64)
    nc=np.zeros(n,dtype=np.int64)
    for order,removed in draw_orders(logit,risks,cfg):
        for place in range(min(n,5)):
            col=order[:,place]
            kept=col>=0
            counts[:,place]+=np.bincount(col[kept],minlength=n)
        nc+=removed.sum(axis=0)
    return counts/cfg.simulations,nc/cfg.simulations

def analyze(race,cfg=Config()):
    validate(race)
    horses=active(race)
    if not horses:
        return {"rows":[],"candidates":[],"message":"Aucun partant actif","config":asdict(cfg),"race_id":race["race_id"],"as_of":race["as_of"],"snapshot_hash":snapshot_hash(race)}
    nums=[int(h["num"]) for h in horses]
    fs=[features(h,race) for h in horses]
    N, shares, press=press_data(race,nums)
    odds,market=market_data(horses)
    tech={n:f["tech_score"] for n,f in zip(nums,fs)}
    techr=ranks(tech); pressr=ranks(press); marketr=ranks(odds,False)
    t=np.array([5*(tech[n]-.5) for n in nums])
    # Market/press independent models; only run complete market or sufficiently supported press.
    m=None if any(market[n] is None for n in nums) else np.log([market[n] for n in nums])
    p=None if N<cfg.min_sources else np.log([.08+press[n] for n in nums])
    risk=[f["risk"] for f in fs]
    # Do not let market or press leak into the technical model.
    mat,nc=simulate(t,risk,cfg)
    # Separate place model uses technical score, plus specific regularity in 3–5
    # (heuristic; not a trained target). Increase relative uncertainty, not favoritism.
    place_logits=np.array([3*(tech[n]-.5)+1.2*((f["features"]["places_3_5"] if f["features"]["places_3_5"] is not None else .2)-.2) for n,f in zip(nums,fs)])
    placed,placed_nc=simulate(place_logits,risk,cfg)
    # Baseline models intentionally do not use technical risk.
    mr=simulate(m,[.12]*len(nums),cfg)[0] if m is not None else None
    pr=simulate(p,[.12]*len(nums),cfg)[0] if p is not None else None
    blend=t.copy(); weight=1.
    for model,w in ((m,.30),(p,.15)):
        if model is not None:
            blend+=w*(model-model.mean()); weight+=w
    combined,combined_nc=simulate(blend/weight,risk,cfg)
    music_logits=np.array([4*((f["music_form"] if f["music_form"] is not None else .5)-.5) for f in fs])
    music=simulate(music_logits,[.12]*len(nums),cfg)[0]
    rows=[]
    for i,(h,n,f) in enumerate(zip(horses,nums,fs)):
        out=placed[i]; cum=np.cumsum(out)
        share=shares[n] if N>=cfg.min_sources else None
        forgotten=share is not None and share<=cfg.neglected_share
        market_low=marketr[n] is not None and m is not None and marketr[n]>len(nums)/2
        music_low=f["music_form"] is not None and f["music_form"]<.4
        reason=[]
        if forgotten: reason.append("Peu cité par les sources disponibles")
        if market_low: reason.append("Moitié basse du classement des cotes")
        if music_low: reason.append("Forme brute récente faible")
        for k,v in f["features"].items():
            if k!="risque" and v is not None and v>=.65: reason.append(f"{k}: indicateur favorable ({v:.2f})")
        adverse=[f"{k}: indicateur faible ({v:.2f})" for k,v in f["features"].items() if k!="risque" and v is not None and v<=.3]
        if f["risk_known"] and f["risk"]>=.25: adverse.append("Fréquence de non-classement élevée")
        hist_odds=[num(q.get("odds")) for q in sorted(h.get("odds_history",[]),key=lambda q:stamp(q["known_at"]))]
        hist_odds=[v for v in hist_odds if v is not None and v>1]
        change=odds[n]/hist_odds[0]-1 if len(hist_odds)>=2 and odds[n] is not None else None
        r={"num":n,"nom":h.get("nom",str(n)),"musique":h.get("musique",""),"odds":odds[n],"odds_at":h.get("odds_at"),
           "odds_change":change,"rank_market":marketr[n] if m is not None else None,"rank_press":pressr[n] if p is not None else None,
           "press_share":share,"rank_technical":techr[n],"neglected_press":forgotten,"neglected_market":market_low,
           "weak_music":music_low,"p_win":float(cum[0]),"p_top2":float(cum[1]),"p_top3":float(cum[2]),
           "p_top4":float(cum[3]),"p_top5":float(cum[4]),"p_place3":float(out[2]),"p_place4":float(out[3]),
           "p_place5":float(out[4]),"p_place3_5":float(out[2:].sum()),"p_non_classed":float(placed_nc[i]),
           "p3_5_technical":float(mat[i,2:].sum()),"p3_5_market":None if mr is None else float(mr[i,2:].sum()),
           "p3_5_press":None if pr is None else float(pr[i,2:].sum()),"p3_5_combined":float(combined[i,2:].sum()),
           "p3_5_music":float(music[i,2:].sum()),"positive":reason,"negative":adverse,
           "missing":[k for k,v in f["features"].items() if v is None],**f}
        rows.append(r)
    # Research candidates, not bets: require genuine neglect evidence, sufficient history,
    # and above uniform 3–5 baseline. No forced number, no odds tie-break.
    base=max(0,min(5,len(nums))-2)/len(nums)
    pool=[r for r in rows if (r["neglected_press"] or r["neglected_market"] or r["weak_music"]) and
          r["confidence"]>=cfg.min_confidence and r["p_place3_5"]>base and
          r["tech_score"]>.5]
    pool.sort(key=lambda r:(-r["p_place3_5"],-r["confidence"],r["num"]))
    candidates=[r["num"] for r in pool[:cfg.max_candidates]]
    return {"rows":rows,"candidates":candidates,"sources":N,"market_complete":m is not None,
            "message":"Hypothèses à vérifier" if candidates else "Aucun profil répond aux critères de recherche",
            "config":asdict(cfg),"race_id":race["race_id"],"as_of":race["as_of"],"snapshot_hash":snapshot_hash(race),"model_status":"HEURISTIQUE NON CALIBRÉ"}
