"""© 2026 Coach Kamusona — independent exploratory ranking for places 3–5.

Score is a fixed heuristic, not a calibrated probability or betting return.
Market recognition is evidence of neglect, not sporting ability.
"""
from datetime import datetime, timezone
import math
import pandas as pd
from consensus import lire_pronos, calculer_consensus, course_avec_excuse
from scoring import regularite_places, en_progression, lire_musique
from radar_engine import analyze
from radar_schema import active, stamp, num
import pmu_live

def collect_live(day,reunion,course):
    c=next((x for x in pmu_live.program(day) if x["r"]==reunion and x["c"]==course),None)
    if c is None:raise ValueError("Course absente du programme PMU.")
    return pmu_live.participants(c)

def cote(v):
    x=num(v)
    return x if x is not None and x>1 else None

def rank_desc(v,k):
    return {n:1+sum(x>r[k] for x in (a[k] for a in v.values())) for n,r in v.items()}

def before_start(archive,depart):
    if not archive or not depart or not archive.get("avant_depart"):return False
    try:return stamp(archive["horodatage"])<depart
    except (ValueError,TypeError,KeyError):return False

def classer(partants,tech:pd.DataFrame,press="",snapshot=None,now=None,bases=()):
    """Return all evidence and up to three justified candidates. No forced fill."""
    now=now or datetime.now(timezone.utc)
    hs={int(p["num"]):p for p in partants if p.get("num") is not None and not p.get("non_partant")}
    rows={}
    for _,r in tech.iterrows():
        n=int(r["num"])
        if n not in hs:continue
        p5=num(r.get("p_top5"));p2=num(r.get("p_top2"))
        if p5 is None or p2 is None or not 0<=p2<=p5<=1:continue
        rows[n]={"p35":p5-p2,"p5":p5,"p2":p2,"history":0,"coverage":None,"features":{}}
    bases=set(bases) | set(sorted(rows,key=lambda n:(-rows[n]["p2"],n))[:2])
    valid=set(rows)
    if not valid or len(valid)<3:return {"rows":[],"candidates":[],"sources":0,"historical":False}
    historical=False
    if snapshot is not None:
        if not stamp(snapshot["as_of"])<=now<stamp(snapshot["start_at"]):
            raise ValueError("Instantané hors délai.")
        sh={int(h["num"]):h for h in active(snapshot)}
        if set(sh)!=valid or any(pmu_live.norm(hs[n].get("nom"))!=pmu_live.norm(sh[n].get("nom")) for n in valid):
            raise ValueError("Partants différents : actualise les données.")
        a=analyze(snapshot)
        historical=any(r["history_count"] for r in a["rows"])
        if historical:
            # One coherent model across all entries; missing history uses its neutral fallback.
            for r in a["rows"]:
                rows[r["num"]]={"p35":r["p_place3_5"],"p5":r["p_top5"],"p2":r["p_top2"],
                                "history":r["history_count"],"coverage":r["confidence"],"features":r["features"]}
    # Always use the current participant feed for odds; historical snapshot is sporting context.
    quotes={n:cote(hs[n].get("cote")) for n in valid}
    refs={n:cote(hs[n].get("cote_ref")) for n in valid}
    # Refuse unknown horse numbers; discard empty sources after removal of non-runners.
    raw=lire_pronos(press)
    known=set(hs)|{int(p["num"]) for p in partants if p.get("num") is not None and p.get("non_partant")}
    src=[(s,[n for n in ns if n in valid]) for s,ns in raw] if all(n in known for _,ns in raw for n in ns) else []
    src=[(s,ns) for s,ns in src if ns]
    press_ok=len(src)>=3
    ranked=calculer_consensus(src)
    pr={int(n):i+1 for i,n in enumerate(ranked["num"])} if press_ok else {}
    cites={int(n):int(c) for n,c in zip(ranked["num"],ranked["citations"])} if press_ok else {}
    market_ok=all(quotes[n] is not None for n in valid)
    mr={n:1+sum(v<quotes[n] for v in quotes.values()) for n in valid} if market_ok else {}
    tr=rank_desc(rows,"p35")
    uniform=min(3,len(valid)-2)/len(valid)
    out=[]
    for n,r in rows.items():
        music=hs[n].get("musique")
        reg=regularite_places(music)
        repeat=bool(reg and reg[0]>=3)
        progress=bool(en_progression(music))
        rebound=course_avec_excuse(music)
        feat=r["features"]
        context=[k for k in ("distance","hippodrome","terrain","couple","entraineur","classe","equipement","forme_cachee") if (feat.get(k) is not None and feat[k]>=.65)]
        sport_data=bool(lire_musique(music) or r["history"] or (num(hs[n].get("courses")) or 0)>0)
        technical=sport_data and r["p35"]>=uniform
        press_omitted=press_ok and (pr.get(n,len(valid)+1)>min(8,len(valid)) or cites.get(n,0)/len(src)<=.25)
        # Compare technical position and market rank, not absolute odds threshold.
        market_under=market_ok and mr[n]>max(2,tr[n]+1)
        odds_long=quotes[n] is not None and quotes[n]>=8
        evidence=press_omitted or market_under or (not market_ok and odds_long)
        # Strong sporting signs alone without verified neglect are observations, not classified outsiders.
        qualifies=bool(n not in bases and quotes[n] is not None and quotes[n]>=6 and evidence and (technical or repeat or progress or rebound or context))
        signs=[]
        if repeat:signs.append("🎯 Régularité 3–5")
        if progress:signs.append("📈 Progression")
        if rebound:signs.append("🩹 Rebond")
        if technical:signs.append("🤖 Places 3–5")
        if press_omitted:signs.append("🗳️ Peu cité")
        if market_under:signs.append("💎 Écart technique/marché")
        if context:signs.append("🏟️ "+" / ".join(context))
        if quotes[n] and refs[n] and quotes[n]/refs[n]<=.8:signs.append("💸 Cote en baisse")
        if not market_ok and odds_long:signs.append("💶 Cote élevée, rang inconnu")
        # No double market weighting; sporting evidence is priority.
        score=round(r["p35"]+(.03 if repeat else 0)+(.02 if progress or rebound else 0)+(.02 if context else 0),6)
        out.append({**r,"num":n,"nom":hs[n].get("nom"),"cote":quotes[n],"rang_tech":tr[n],"rang_cote":mr.get(n),
                    "rang_presse":pr.get(n),"presse_connue":press_ok,"cites":cites.get(n,0) if press_ok else None,
                    "signes":signs,"score":score,"qualifie":qualifies})
    out.sort(key=lambda r:(-r["score"],-r["p35"],r["num"]))
    picks=[r["num"] for r in out if r["qualifie"]][:3]
    k=len(picks)
    baseline=[r["num"] for r in sorted(out,key=lambda r:(-r["p35"],r["num"]))[:k]]
    return {"rows":out,"candidates":picks,"baseline":baseline,"sources":len(src),"historical":historical,"market_complete":market_ok}

def evaluation(nums,arrivee):
    """Counts for no-tie finish; not a payout calculation."""
    ns=set(nums);return {"top5":len(ns&set(arrivee[:5])),"places35":len(ns&set(arrivee[2:5])),
                         "gagnant":int(bool(arrivee and arrivee[0] in ns))}
