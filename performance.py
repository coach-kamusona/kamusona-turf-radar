"""© 2026 Coach Kamusona — laboratoire sportif, sans cote ni presse.
Hypothèses non calibrées ; les objectifs de classement ne sont pas des rapports PMU.
"""
from collections import Counter
from itertools import combinations
import numpy as np
from scoring import (note_forme, note_aptitude, note_reussite, lire_musique,
                     taux_faute, convertir_booleen, regularite_places)
from radar_schema import num, validate, active, stamp
from radar_features import features
from radar_engine import Config, draw_orders
from pmu_live import norm
from methode_frere import selection_musique, composer, filtre_parite

VERSION = "Performance 1.0"
# Neutral prior for missing factors, rather than a zero or an arbitrary bonus.
PROFILES = {
    "plat": {"forme": .22, "aptitude": .13, "carriere": .12, "distance": .15, "terrain": .15, "hippodrome": .08, "classe": .08, "entourage": .07},
    "trot": {"forme": .23, "aptitude": .13, "carriere": .13, "distance": .15, "hippodrome": .08, "equipement": .10, "entourage": .12, "classe": .06},
    "obstacle": {"forme": .20, "aptitude": .20, "carriere": .10, "distance": .14, "terrain": .14, "hippodrome": .07, "entourage": .08, "classe": .07},
    "general": {"forme": .35, "aptitude": .25, "carriere": .15, "distance": .10, "terrain": .05, "hippodrome": .05, "entourage": .05},
}
# code PMU, libellé, taille, objectif top k, ordre exact
GAMES = (
    ("SIMPLE","Simple gagnant",1,1,True),
    ("SIMPLE","Simple placé",1,3,False),
    ("COUPLE","Couplé gagnant",2,2,False),
    ("COUPLE","Couplé placé",2,3,False),
    ("DEUX_SUR_QUATRE","2 sur 4",2,4,False),
    ("TRIO","Trio",3,3,False),
    ("TIERCE","Tiercé",3,3,False),
    ("SUPER_QUATRE","Super 4",4,4,True),
    ("QUARTE","Quarté+",4,4,False),
    ("MULTI","Multi en 4",4,4,False),
    ("QUINTE","Quinté+",5,5,False),
)
SPECS={g[1]:g for g in GAMES}
FAMILIES=("Performance","Logique","Équilibré","Surprises","Hasard","Pair/Impair strict","Pair/Impair mixte","Gaby","Gaby auto",
          "Déduction","Déduction oublié","Recette","Recette petite","ZE4","Hidden Horse","Family strict","Family mixte","Mix Performance")

OCCASIONNELLES={"Gaby","Gaby auto","Déduction","Déduction oublié","Recette","Recette petite","ZE4"}

def profile(discipline):
    s=norm(discipline)
    if s=="PLAT": return "plat"
    if s in {"ATTELE","MONTE","TROT","TROTATTELE","TROTMONTE"}: return "trot"
    if s in {"HAIES","STEEPLE","STEEPLECHASE","CROSS","CROSSCOUNTRY","OBSTACLE"}: return "obstacle"
    return "general"

def available_games(course, n):
    allowed=set(course.get("paris") or [])
    # For local manually entered courses, these are explicitly simulated goals.
    if not allowed and course.get("reunion")=="P": allowed={g[0] for g in GAMES}
    out=[]
    raw={str(x).upper() for x in course.get("types_paris",[]) if x}
    for code,label,k,top,ordered in GAMES:
        if code not in allowed: continue
        if raw and code in {"SIMPLE","COUPLE"}:
            sub=[x for x in raw if x.startswith(code)]
            variant="PLACE" if "placé" in label else "GAGNANT"
            if sub and not any(x==code or variant in x for x in sub): continue
        if label=="Simple placé" or label=="Couplé placé":
            top=3 if n>=8 else 2
        if n>=max(k,top) and n>=2:
            out.append((code,label,k,top,ordered))
    return out

def _mean(values):
    xs=[v for v in values if v is not None]
    return float(np.mean(xs)) if xs else None

def _scale(value):
    return None if value is None else float(value)/100

def _snapshot(course, horses, snapshot, day, now):
    if snapshot is None: return {}
    try:
        validate(snapshot)
        expected=f"{day}-R{course.get('reunion')}C{course.get('course')}"
        if snapshot["race_id"]!=expected or not stamp(snapshot["as_of"])<=now<stamp(snapshot["start_at"]):
            return {}
        indexed={int(h["num"]):h for h in active(snapshot)}
        if set(indexed)!=set(horses) or any(norm(horses[n].get("nom"))!=norm(indexed[n].get("nom")) for n in indexed):
            return {}
        return {n:features(h,snapshot) for n,h in indexed.items() if h.get("history")}
    except (ValueError,TypeError,KeyError):
        return {}

def score_runners(course, partants, snapshot=None, day=None, now=None):
    from datetime import datetime, timezone
    now=now or datetime.now(timezone.utc)
    hs={}
    for p in partants:
        n=num(p.get("num"))
        if n is not None and n>=1 and n==int(n) and not convertir_booleen(p.get("non_partant")):
            if int(n) in hs: raise ValueError("Numéro dupliqué")
            hs[int(n)]=p
    detailed=_snapshot(course,hs,snapshot,day,now)
    prof=profile(course.get("discipline"))
    weights=PROFILES[prof]
    rows=[]
    for n,p in sorted(hs.items()):
        music=p.get("musique")
        m=lire_musique(music)
        disc=course.get("discipline")
        nc,nv,np_= (num(p.get(k)) for k in ("courses","victoires","places"))
        f=detailed.get(n,{}).get("features",{})
        vals={"forme":_scale(note_forme(music)), "aptitude":_scale(note_aptitude(music,disc)),
              "carriere":_scale(note_reussite(nc,nv,np_)),
              "distance":f.get("distance"),"terrain":f.get("terrain"),
              "hippodrome":f.get("hippodrome"),"classe":f.get("classe"),
              "equipement":f.get("equipement"),"entourage":_mean([f.get("couple"),f.get("entraineur")])}
        if f.get("forme") is not None: vals["forme"]=f["forme"]
        cov=sum(w for key,w in weights.items() if vals.get(key) is not None)
        score=.5+sum(w*(vals[key]-.5) for key,w in weights.items() if vals.get(key) is not None)
        risk=f.get("risque") if f.get("risque") is not None else (taux_faute(music) if m else .12)
        rows.append({"num":n,"nom":str(p.get("nom") or n),"score":score,"coverage":cov,
                     "risk":risk,"history":detailed.get(n,{}).get("history_count",0),"factors":vals,
                     "places35":regularite_places(music)})
    return rows,prof

def _counts(orders, game):
    _,_,k,top,ordered=game
    counts=Counter()
    for order in orders:
        valid=[int(n) for n in order[:top] if n>0]
        if len(valid)<k: continue
        if ordered: counts[tuple(valid[:k])]+=1
        else:
            for seq in combinations(sorted(valid),k): counts[seq]+=1
    return counts

def _rank_marginals(rows):
    """Deterministic quadrature of the exponential race with independent withdrawals.
    Conditional on horse i surviving and its exponential finish time t, the number
    of rivals ahead follows a Poisson-binomial distribution. No sampling noise.
    """
    nodes,weights=np.polynomial.laguerre.laggauss(64)
    logits=np.array([5*(r["score"]-.5) for r in rows])
    rates=np.exp(logits-logits.max())
    alive=1-np.array([r["risk"] for r in rows])
    for i,r in enumerate(rows):
        dp=np.zeros((len(nodes),5));dp[:,0]=1.
        for j in range(len(rows)):
            if i==j: continue
            q=alive[j]*(-np.expm1(-nodes*rates[j]/rates[i]))
            new=dp*(1-q[:,None])
            new[:,1:]+=dp[:,:-1]*q[:,None]
            dp=new
        cumul=np.cumsum(dp,axis=1)
        for k in range(1,6):
            r[f"top{k}"]=float(np.clip(alive[i]*np.dot(weights,cumul[:,k-1]),0,1))

def _choose(rows, game, required=None, min_hidden=0):
    _,_,k,top,ordered=game
    priority=sorted(rows,key=lambda r:(-r[f"top{top}"],-r["top1"],r["num"]))
    picks=[r for r in priority if r["num"] in (required or set())][:min_hidden]
    if len(picks)<min_hidden: return []
    chosen={r["num"] for r in picks}
    picks=(picks+[r for r in priority if r["num"] not in chosen])[:k]
    if ordered: picks.sort(key=lambda r:(-r["top1"],r["num"]))
    else: picks.sort(key=lambda r:(-r[f"top{top}"],-r["top1"],r["num"]))
    return [r["num"] for r in picks]

def analyse(course, partants, hidden=(), snapshot=None, day=None, now=None, simulations=10000, seed=42):
    rows,prof=score_runners(course,partants,snapshot,day,now)
    nums=[r["num"] for r in rows]
    if len(nums)<2 or not any(r["coverage"]>0 for r in rows):
        return {"rows":rows,"profile":prof,"games":[],"tickets":{},"weights":PROFILES[prof],"simulations":0}
    _rank_marginals(rows)
    # Independent simulation is for displaying the empirical joint frequency only.
    cfg=Config(simulations=simulations,seed=seed)
    batches=[]
    a=np.asarray(nums)
    for indices,_ in draw_orders([5*(r["score"]-.5) for r in rows],[r["risk"] for r in rows],cfg):
        batches.append(np.where(indices>=0,a[np.maximum(indices,0)],-1))
    orders=np.concatenate(batches)
    priority=[r["num"] for r in sorted(rows,key=lambda x:(-x["top1"],-x["score"],x["num"]))]
    rows.sort(key=lambda r:priority.index(r["num"]))
    games=available_games(course,len(nums))
    sel=selection_musique([p for p in partants if num(p.get("num")) in nums and lire_musique(p.get("musique")) and not convertir_booleen(p.get("non_partant"))])
    # Original family algorithm, kept verbatim for its native games.
    family=composer(sel) if len(sel)>=4 else {}
    hidden=set(hidden)&set(nums)
    tickets={}
    frequencies={}
    p_rank={n:i for i,n in enumerate(priority)}
    family_order=filtre_parite(sel)+[n for n in sel if n not in filtre_parite(sel)] if family else []
    # Equal-sized rank contributions; no pressure to force a hidden horse into Mix.
    def mix_key(n):
        base=(len(nums)-p_rank[n])/len(nums)
        fam=(len(family_order)-family_order.index(n))/len(family_order) if n in family_order else 0
        return (-(base+fam+(1 if n in hidden else 0)),p_rank[n])
    mix=sorted(nums,key=mix_key)
    for game in games:
        _,label,k,top,ordered=game
        counts=_counts(orders,game)
        picks=_choose(rows,game)
        if picks: tickets[f"Performance · {label}"]=picks
        if hidden:
            quota=min(len(hidden),3 if k==5 else 2 if k==4 else 1,k)
            picks=_choose(rows,game,hidden,quota)
            if picks: tickets[f"Hidden Horse · {label}"]=picks
        for variant in ("strict","mixte"):
            if not family: continue
            original=dict(family[variant])
            fallback=list(dict.fromkeys(original.get("Quinté+",[])+sel))
            picks=original.get(label,fallback[:k])
            if len(picks)==k and len(set(picks))==k:
                tickets[f"Family {variant} · {label}"]=picks
        if family or hidden: tickets[f"Mix Performance · {label}"]=mix[:k]
        for name,seq in tickets.items():
            if name.endswith(" · "+label):
                key=tuple(seq) if ordered else tuple(sorted(seq))
                frequencies[name]=counts.get(key,0)/simulations
    return {"rows":rows,"profile":prof,"weights":PROFILES[prof],"games":games,"tickets":tickets,
            "frequencies":frequencies,"simulations":simulations}

def evaluate(label, picks, arrival, field_size):
    """Same sporting objective as displayed; None = insufficient or invalid result."""
    if " · " not in label: return None
    family,game=label.split(" · ",1)
    if family not in FAMILIES or game not in SPECS: return None
    _,_,k,top,ordered=SPECS[game]
    if game in {"Simple placé","Couplé placé"}: top=3 if field_size>=8 else 2
    if len(picks)!=k or len(set(picks))!=k or len(arrival)<top or len(set(arrival[:top]))!=top: return None
    hits=len(set(picks)&set(arrival[:top]))
    complete=list(picks)==list(arrival[:k]) if ordered else hits==k
    return {"hits":hits,"complete":complete,"top":top,"ordered":ordered}

def comparable_summary(records):
    """Only identical race sets within each game; ignore legacy and non-prospective records."""
    by_game={}
    for r in records:
        if str(r.get("Prospectif")).lower() not in {"true","1","oui"}: continue
        label=str(r.get("Sélection","")).removeprefix("📌 ")
        if " · " not in label: continue
        method,game=label.split(" · ",1)
        if method not in FAMILIES or game not in SPECS: continue
        if not r.get("Course"): continue
        val=str(r.get("Complet")).lower()
        if val not in {"true","false","1","0","oui","non"}: continue
        by_game.setdefault(game,{}).setdefault(method,{})[r["Course"]]=val in {"true","1","oui"}
    out=[]
    for game,methods in by_game.items():
        if len(methods)<2: continue
        # Méthodes absentes de certaines courses (Gaby OU Gaby auto…) : comptées à part, sans vider le tableau.
        core={m:d for m,d in methods.items() if m not in OCCASIONNELLES} or methods
        common=set.intersection(*(set(data) for data in core.values()))
        if not common: continue
        for method,data in methods.items():
            races=common & set(data)
            if not races: continue
            out.append({"Jeu":game,"Moteur":method,"Courses communes":len(races),
                        "Objectifs complets (%)":round(100*sum(data[c] for c in races)/len(races),1)})
    return sorted(out,key=lambda r:(r["Jeu"],r["Moteur"]))
