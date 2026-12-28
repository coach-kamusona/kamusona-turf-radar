"""Public programme reader adapted from Coach Kamusona's original Turf connector.
Unofficial endpoint, no login, no bets, no account requests.
"""
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from urllib.request import Request,urlopen
import json
from radar_schema import validate,num
from pmu_client import est_non_partant, statut_avant_depart

BASE="https://online.turfinfo.api.pmu.fr/rest/client/1/programme"
PARIS=ZoneInfo("Europe/Paris")
DISC={"ATTELE":"a","MONTE":"m","PLAT":"p","HAIE":"h","HAIES":"h","STEEPLECHASE":"s","STEEPLE":"s","CROSS":"c"}
LABEL={"a":"Attelé","m":"Monté","p":"Plat","h":"Haies","s":"Steeple","c":"Cross"}
def request_json(url):
    with urlopen(Request(url,headers={"Accept":"application/json","User-Agent":"Kamusona Turf Radar personal research"}),timeout=10) as r:
        raw=r.read(8_000_001)
    if len(raw)>8_000_000:raise ValueError("Réponse trop volumineuse")
    return json.loads(raw)
def dt_ms(ms):
    return datetime.fromtimestamp(float(ms)/1000,timezone.utc)
def program(day):
    raw=request_json(f"{BASE}/{day.strftime('%d%m%Y')}")
    return normalize_program(raw,day)
def normalize_program(raw,day):
    out=[]
    for r in raw.get("programme",{}).get("reunions",[]):
        hip=r.get("hippodrome") or {};pays=r.get("pays") or {}
        country=str(pays.get("code") or "")
        for c in r.get("courses",[]):
            rn=r.get("numOfficiel") or r.get("numExterne")
            cn=c.get("numOrdre") or c.get("numExterne")
            if not rn or not cn:continue
            disc=next((DISC[str(k).upper()] for k in (c.get("specialite"),c.get("discipline")) if str(k).upper() in DISC),None)
            start=c.get("heureDepart")
            types=[str(x.get("typePari","")) for x in c.get("paris") or []]
            groups=c.get("ordreArrivee") or []
            status=str(c.get("statut") or "")
            try: start_at=dt_ms(start).isoformat(); heure=dt_ms(start).astimezone(PARIS).strftime("%H:%M")
            except (TypeError,ValueError,OverflowError,OSError):start_at=None;heure="—"
            out.append({"race_id":f"{day.isoformat()}-R{rn}C{cn}","day":day.isoformat(),"r":int(rn),"c":int(cn),"track":hip.get("libelleLong") or hip.get("libelleCourt") or "—","track_code":hip.get("code"),"track_short":hip.get("libelleCourt"),
                        "country":country,"country_name":pays.get("libelle") or country or "Inconnu","name":c.get("libelle") or c.get("libelleCourt") or "Course",
                        "discipline":disc,"distance":c.get("distance"),"price":c.get("montantPrix"),"declared":c.get("nombreDeclaresPartants"),"hour":heure,"start_at":start_at,
                        "status":status,"status_category":str(c.get("categorieStatut") or ""),"quinte":any("QUINTE" in t.upper() for t in types),"arrival_groups":groups,"game_types":types,
                        "official":status.startswith("ARRIVEE_DEFINITIVE"),"finished":bool(groups) or status.startswith("FIN") or status.startswith("ARRIVEE"),"ground":(c.get("penetrometre") or {}).get("intitule"),"category":c.get("categorieParticularite")})
    return sorted(out,key=lambda x:(x["start_at"] or "9999",x["r"],x["c"]))
def participants(course):
    from datetime import date
    day=date.fromisoformat(course["day"])
    raw=request_json(f"{BASE}/{day.strftime('%d%m%Y')}/R{course['r']}/C{course['c']}/participants")
    history_error=None;history={}
    try:
        details=request_json(f"https://online.turfinfo.api.pmu.fr/rest/client/61/programme/{day.strftime('%d%m%Y')}/R{course['r']}/C{course['c']}/performances-detaillees/pretty")
        history=details
    except Exception as e:
        history_error=f"Historique détaillé indisponible : {type(e).__name__}"
    now=datetime.now(timezone.utc)
    snapshot=normalize_participants(raw,course,now)
    enrich_history(snapshot,history,now)
    snapshot["history_notice"]=history_error
    return validate(snapshot)
def normalize_participants(raw,course,now):
    if not course.get("start_at") or course.get("discipline") not in LABEL:
        raise ValueError("Heure ou discipline non prise en charge")
    if course["finished"] or not statut_avant_depart(course.get("status"),course.get("status_category")) or datetime.fromisoformat(course["start_at"])<=now:
        raise ValueError("Course non disponible pour une analyse avant départ")
    horses=[]
    for p in raw.get("participants") or []:
        n=num(p.get("numPmu"))
        if n is None or n<1 or n!=int(n):continue
        if p.get("ordreArrivee") not in (None,0,"0",""):
            raise ValueError("Données d'arrivée déjà présentes ; instantané refusé")
        h={"num":int(n),"nom":str(p.get("nom") or "?").title(),"musique":p.get("musique") or "",
           "non_partant":est_non_partant(p),
           "driver":p.get("driver") or p.get("jockey"),"trainer":p.get("entraineur"),
           "equipment":p.get("deferre") or p.get("oeilleres"),"age":p.get("age"),"sexe":p.get("sexe"),
           "course_count":p.get("nombreCourses"),"wins":p.get("nombreVictoires"),"places":p.get("nombrePlaces"),
           "observed_at":now.isoformat()}
        quotes=[]
        for kind in ("dernierRapportReference","dernierRapportDirect"):
            q=p.get(kind) or {}
            try:
                at=dt_ms(q["dateRapport"]);odds=num(q.get("rapport"))
                if odds is not None and odds>1 and at<=now and q.get("typePari")=="SIMPLE_GAGNANT":
                    quotes.append({"odds":odds,"known_at":at.isoformat(),"kind":kind})
            except (KeyError,ValueError,TypeError,OverflowError,OSError):pass
        if quotes:
            quotes.sort(key=lambda q:q["known_at"]);h["odds_history"]=quotes
            h["odds"]=quotes[-1]["odds"];h["odds_at"]=quotes[-1]["known_at"]
        horses.append(h)
    race={"race_id":course["race_id"],"start_at":course["start_at"],"as_of":now.isoformat(),"discipline":course["discipline"],
          "track":course["track"],"track_code":course.get("track_code"),"track_short":course.get("track_short"),"distance":course["distance"],"ground":course["ground"],"category":course["category"],"price":course.get("price"),"game_types":course.get("game_types",[]),
          "country":course["country"],"name":course["name"],"quinte":course["quinte"],"source":"PMU - programme public (interface non documentée)",
          "runners":horses,"press":[],"synthetic":False}
    return validate(race)

def norm(value):
    import unicodedata,re
    return re.sub(r"[^A-Z0-9]","",unicodedata.normalize("NFKD",str(value or "")).encode("ascii","ignore").decode().upper())

def tracknorm(v):
    n=norm(v)
    for prefix in ("HIPPODROMEDE","HIPPODROMEDU","HIPPODROME"): 
        if n.startswith(prefix):n=n[len(prefix):];break
    return {"DEAUVILLELATOUQUES":"DEAUVILLE","PARISVINCENNES":"VINCENNES"}.get(n,n)

def groundnorm(v):
    n=norm(v)
    return "PSF" if n.startswith("PSF") else n

def length_gap(obj):
    """Only explicit numeric lengths; never approximate heads/necks."""
    import re
    from fractions import Fraction
    if not isinstance(obj,dict):return None
    s=str(obj.get("rawValue","")).upper().strip()
    if not re.fullmatch(r"[0-9 /.,]+L(?:\s*[0-9 /.,]+)?",s):return None
    try:
        return float(sum(Fraction(x.replace(",",".")) for x in s.replace("L"," ").split()))
    except (ValueError,ZeroDivisionError):return None

def beaten_length(race,rank):
    if rank==1:return 0.
    ranked={int(p["place"]["place"]):p for p in race.get("participants",[]) if isinstance((p.get("place") or {}).get("place"),int) and p["place"]["place"]>0}
    total=0.
    for i in range(2,rank+1):
        gap=length_gap(ranked.get(i,{}).get("distanceAvecPrecedent"))
        if gap is None:return None
        total+=gap
    return total

def enrich_history(snapshot,payload,now):
    """Join by today's PMU number plus name, prior calendar days only."""
    group={int(x["numPmu"]):x for x in payload.get("participants",[]) if isinstance(x.get("numPmu"),int)}
    for h in snapshot["runners"]:
        data=group.get(h["num"],{})
        if norm(data.get("nomCheval"))!=norm(h["nom"]):continue
        hist=[]
        for old in data.get("coursesCourues",[]):
            try: when=dt_ms(old["date"])
            except (KeyError,ValueError,TypeError,OSError,OverflowError):continue
            if when.astimezone(PARIS).date()>=now.astimezone(PARIS).date():continue
            targets=[x for x in old.get("participants",[]) if x.get("itsHim") is True]
            if len(targets)!=1:continue
            p=targets[0];place=p.get("place") or {};rank=num(place.get("place"))
            status=str(place.get("statusArrivee") or "").upper()
            if "DISQUAL" in status: status="dq"
            elif "TOMB" in status:status="fall"
            elif "ARRET" in status or "ABAND" in status:status="stopped"
            elif rank is not None and rank>=1 and rank==int(rank):status="ranked"
            elif status=="NON_PLACE":status="unplaced"
            else:status="unknown"
            disc=DISC.get(str(old.get("discipline") or "").upper())
            if not disc:continue
            record={"date":when.isoformat(),"known_at":now.isoformat(),"discipline":disc,"status":status,
                    "rank":int(rank) if status=="ranked" else None,"field_size":old.get("nbParticipants"),
                    "distance":old.get("distance"),"track":tracknorm(old.get("hippodrome")) or None,
                    "ground":groundnorm(old.get("etatTerrain")) or None,
                    "driver":norm(p.get("nomJockey")) or None,"equipment":norm(p.get("oeillere") or p.get("deferre")) or None,
                    "trainer":norm(p.get("nomEntraineur")) or None,
                    "allocation":num(old.get("allocation")),"beaten_lengths":beaten_length(old,int(rank)) if status=="ranked" else None}
            hist.append(record)
        if hist:
            h["history"]=hist
            h["driver"]=norm(h.get("driver")) or None
            h["equipment"]=norm(h.get("equipment")) or None
            h["trainer"]=norm(h.get("trainer")) or None
    # Keep display label untouched; normalized matching in features.
    snapshot["track_normalized"]=tracknorm(snapshot.get("track_short") or snapshot.get("track"))
    snapshot["ground_normalized"]=groundnorm(snapshot.get("ground"))
    return snapshot

def official_arrival(course):
    if not course.get("official") or not course.get("arrival_groups"):return None
    groups=course["arrival_groups"]
    cleaned=[]
    for g in groups:
        seq=g if isinstance(g,list) else [g]
        if not seq or any(num(x) is None or num(x)<1 or num(x)!=int(num(x)) for x in seq):return None
        cleaned.append([int(x) for x in seq])
    flat=[x for g in cleaned for x in g]
    if len(flat)!=len(set(flat)):return None
    return {"race_id":course["race_id"],"groups":cleaned,"order":flat,"known_at":datetime.now(timezone.utc).isoformat(),"status":course["status"],"official":True}

def collect_loaded(day, course, partants):
    """Reuse the already-loaded programme/participants; one history endpoint only."""
    from datetime import datetime, time
    now=datetime.now(timezone.utc)
    h,m=map(int,course["heure"].split(":"))
    start=datetime.combine(day,time(h,m),tzinfo=PARIS)
    if now>=start or course.get("terminee") or course.get("arrivee") or not statut_avant_depart(course.get("statut_pmu"),course.get("categorie_statut_pmu")):
        raise ValueError("Course hors délai")
    disc=DISC.get(str(course.get("discipline","")).upper().replace("É","E").replace("È","E"))
    if not disc: raise ValueError("Discipline inconnue")
    r,c=int(course["reunion"]),int(course["course"])
    horses=[]
    for p in partants:
        if p.get("place") not in (None,0,"0",""):raise ValueError("Arrivée déjà renseignée")
        n=num(p.get("num"))
        if n is None or n<1 or n!=int(n):continue
        horses.append({"num":int(n),"nom":p.get("nom") or "?","musique":p.get("musique") or "",
                       "non_partant":bool(p.get("non_partant")),"driver":p.get("jockey"),"trainer":p.get("entraineur"),
                       "equipment":p.get("deferre") or ("OEILLERES" if p.get("oeilleres") else None),
                       "observed_at":now.isoformat()})
    race={"race_id":f"{day.isoformat()}-R{r}C{c}","start_at":start.isoformat(),"as_of":now.isoformat(),
          "discipline":disc,"track":course.get("hippodrome"),"distance":course.get("distance"),"ground":course.get("terrain"),
          "category":course.get("categorie"),"price":course.get("prix"),"runners":horses,"press":[]}
    raw=request_json(f"https://online.turfinfo.api.pmu.fr/rest/client/61/programme/{day.strftime('%d%m%Y')}/R{r}/C{c}/performances-detaillees/pretty")
    now=datetime.now(timezone.utc)
    race["as_of"]=now.isoformat()
    enrich_history(race,raw,now)
    return validate(race)

# A timeout releases the UI, not necessarily the underlying socket. Bound outstanding jobs.
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from threading import BoundedSemaphore
_HIST_POOL=ThreadPoolExecutor(max_workers=4,thread_name_prefix="pmu-hist")
_HIST_SLOTS=BoundedSemaphore(4)

def bounded_history(fn,*args,timeout=4.5):
    if not _HIST_SLOTS.acquire(blocking=False):
        raise TimeoutError("Chargements déjà en cours")
    try:
        job=_HIST_POOL.submit(fn,*args)
    except Exception:
        _HIST_SLOTS.release()
        raise
    job.add_done_callback(lambda _: _HIST_SLOTS.release())
    try:return job.result(timeout=timeout)
    except FutureTimeout:
        job.cancel()
        raise TimeoutError("Délai historiques dépassé")
