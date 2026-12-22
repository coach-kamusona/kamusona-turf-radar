"""Strict point-in-time input contract. Absence is not a negative result."""
from datetime import datetime, timezone
from math import isfinite
import json
import hashlib
import csv
from io import StringIO

def stamp(value):
    if not isinstance(value, str):
        raise ValueError("Horodatage ISO 8601 requis")
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("Fuseau horaire obligatoire")
    return d.astimezone(timezone.utc)

def num(value):
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        x = float(str(value).replace(",", "."))
        return x if isfinite(x) else None
    except (ValueError, TypeError):
        return None

def integer(x, name):
    v = num(x)
    if v is None or v != int(v) or v < 1:
        raise ValueError(f"{name}: entier positif requis")
    return int(v)

DISCIPLINES = {"a", "m", "p", "h", "s", "c"}

def validate(race):
    if not isinstance(race, dict):
        raise ValueError("Course JSON attendue")
    for k in ("race_id", "start_at", "as_of", "discipline", "runners"):
        if k not in race:
            raise ValueError(f"Champ requis : {k}")
    start, asof = stamp(race["start_at"]), stamp(race["as_of"])
    if asof >= start:
        raise ValueError("Instantané après départ ou à l'heure du départ")
    if not str(race["race_id"]).strip() or race["discipline"] not in DISCIPLINES:
        raise ValueError("Identifiant ou discipline invalide")
    if not isinstance(race["runners"], list) or not race["runners"]:
        raise ValueError("Liste de partants vide")
    seen = set()
    for h in race["runners"]:
        n = integer(h.get("num"), "num")
        if n in seen:
            raise ValueError("Numéro dupliqué")
        seen.add(n)
        if not isinstance(h.get("non_partant", False), bool):
            raise ValueError("non_partant doit être booléen")
        for key in ("position", "finish", "result", "arrival", "final_odds"):
            if key in h:
                raise ValueError(f"Information cible interdite dans les entrées : {key}")
        for p in h.get("history", []):
            if stamp(p["date"]) >= asof or stamp(p["known_at"]) > asof:
                raise ValueError("Historique futur ou publié tardivement")
            if p.get("status") not in {"ranked", "unplaced", "dq", "fall", "stopped", "unknown"}:
                raise ValueError("Statut historique inconnu")
            if p["status"] == "ranked":
                integer(p.get("rank"), "rank")
        for quote in h.get("odds_history", []):
            if stamp(quote["known_at"]) > asof:
                raise ValueError("Cote future")
        if h.get("odds") is not None:
            if stamp(h.get("odds_at")) > asof:
                raise ValueError("Cote future")
        if h.get("observed_at") and stamp(h["observed_at"]) > asof:
            raise ValueError("Données de partant futures")
    for p in race.get("press", []):
        if stamp(p["known_at"]) > asof:
            raise ValueError("Pronostic futur")
        if not str(p.get("source","")).strip() or not isinstance(p.get("numbers"), list):
            raise ValueError("Source presse invalide")
        nums = [integer(n,"pronostic") for n in p["numbers"]]
        if not set(nums) <= seen:
            raise ValueError("Pronostic : numéro absent")
    if any(k in race for k in ("results", "arrival", "finish", "final_odds")):
        raise ValueError("Arrivée interdite dans le snapshot")
    return race

def snapshot_hash(race):
    return hashlib.sha256(json.dumps(race,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def active(race):
    return [h for h in race["runners"] if not h.get("non_partant", False)]

def loads_race(raw):
    return validate(json.loads(raw))

def csv_race(raw, metadata):
    """CSV plat : num,nom,musique,odds,odds_at,non_partant,history_json,odds_history_json."""
    horses = []
    for row in csv.DictReader(StringIO(raw)):
        h = {k:v for k,v in row.items() if v not in ("",None)}
        h["num"] = integer(h.get("num"),"num")
        flag = str(h.get("non_partant","false")).lower()
        if flag not in {"true","false","1","0","oui","non"}:
            raise ValueError("non_partant CSV invalide")
        h["non_partant"] = flag in {"true","1","oui"}
        for k in ("history","odds_history"):
            if k+"_json" in h:
                h[k] = json.loads(h.pop(k+"_json"))
        horses.append(h)
    return validate({**metadata, "runners":horses})

def validate_result(race, result):
    if str(result["race_id"]) != str(race["race_id"]):
        raise ValueError("Arrivée d'une autre course")
    if stamp(result["known_at"]) < stamp(race["start_at"]):
        raise ValueError("Arrivée antérieure au départ")
    if not isinstance(result.get("order"), list) or not isinstance(result.get("non_classed", []), list):
        raise ValueError("Arrivée invalide")
    if result.get("dead_heat"):
        raise ValueError("Ex æquo non pris en charge en V1")
    order = [integer(n,"arrivée") for n in result["order"]]
    nc = [integer(n,"non classé") for n in result.get("non_classed",[])]
    declared = [integer(n,"non partant tardif") for n in result.get("late_non_partants",[])]
    alln = order+nc+declared
    expected = {int(h["num"]) for h in active(race)}
    if not order or len(alln)!=len(set(alln)) or set(alln)!=expected:
        raise ValueError("Arrivée complète requise : classés, non classés et NP tardifs, sans doublons")
    return order, nc, declared
