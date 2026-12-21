"""KAMUSONA TURF RADAR — By Coach Kamusona.
Édition autonome pour déploiement mobile, moteur Hidden Horse 2.0.0.
Les modules Python d'origine sont embarqués dans une archive ZIP importable.
Source modulaire disponible séparément dans l'archive V2 PRO.
"""
import base64 as _b64
import hashlib as _hash
import sys as _sys
import tempfile as _tmp
from pathlib import Path as _Path
import os as _os

_RADAR_PACKAGE = (
    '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'
    'AAAAAAwADAAuAwAAFE0AAAAA'
)

def _install_embedded():
    blob=_b64.b64decode(_RADAR_PACKAGE)
    key=_hash.sha256(blob).hexdigest()
    folder=_Path(_tmp.gettempdir()) / ("kamusona-radar-"+key)
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=folder/"engine.zip"
    if not target.exists() or _hash.sha256(target.read_bytes()).hexdigest()!=key:
        with _tmp.NamedTemporaryFile(dir=folder,delete=False) as handle:
            handle.write(blob)
            name=handle.name
        _os.replace(name,target)
    if str(target) not in _sys.path:
        _sys.path.insert(0,str(target))

_install_embedded()

import os,json
from pathlib import Path
import pandas as pd
import streamlit as st
from hiddenhorse.engine import analyze,Config
from hiddenhorse.schema import loads_race,csv_race,validate_result
from hiddenhorse.music import parse_music
from hiddenhorse.demo import demo_race,demo_history
from hiddenhorse.collector import fetch
from hiddenhorse.storage import Archive
from hiddenhorse.backtest import evaluate,tune_temperature
from hiddenhorse.games import estimates,summarize,backtest_games
from hiddenhorse import pmu_live
from datetime import datetime,date,timezone
from hiddenhorse.schema import active,stamp

st.set_page_config(page_title="Kamusona Turf Radar",page_icon="🐎",layout="wide")
st.markdown("""<style>
.block-container {padding-top:2.4rem;max-width:1220px;}
[data-testid="stAppViewContainer"] {background:#091321;color:#f1f5f9}
[data-testid="stHeader"] {background:#091321;color:#f1f5f9}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] label {color:#f1f5f9}
[data-testid="stMain"] [data-testid="stCaptionContainer"] {color:#b4cbe0}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] > p {color:#e2ebf5}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] > p {color:inherit}
[data-testid="stExpander"] summary {color:#f1f5f9;background:#15263b}
[data-testid="stExpander"] details {border-color:#31465e}
[data-testid="stMarkdownContainer"] a {color:#55b7ff}
[data-testid="stSidebar"] {border-right:3px solid #E7B63B;}
[data-testid="stMetric"] {background:#162b43;border:1px solid #2c4864;padding:12px;border-radius:12px;min-height:90px}
[data-testid="stMetric"] * {color:#f1f5f9 !important}
[data-testid="stButton"] button {border-radius:8px;font-weight:600}
[data-testid="stButton"] button[kind="primary"] {background:#087ebf;color:white}
.radarhead {background:linear-gradient(115deg,#091321,#183650);border-radius:15px;padding:20px;margin-bottom:12px;border-left:5px solid #E7B63B;color:#ffffff}
.radarbrand {color:#E7B63B;font-size:clamp(22px,5vw,36px);font-weight:850;line-height:1.12}
.radarsub {color:#d5e5f5;font-size:13px;margin-top:8px}
@media (max-width:640px) {.block-container {padding:2rem .9rem 2rem} [data-testid="stMetric"] {min-height:76px;padding:7px}}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="radarhead"><div class="radarbrand">🐎 KAMUSONA TURF RADAR</div><div class="radarsub">By Coach Kamusona · Au-delà des favoris</div></div>',unsafe_allow_html=True)
if "race" not in st.session_state:
    st.session_state.race=None
    st.session_state.analysis=None
    st.session_state.demo_result=None
if "dataset" not in st.session_state: st.session_state.dataset=demo_history(40)
@st.cache_data(ttl=90,show_spinner=False)
def cached_program(day):
    return pmu_live.program(day)
def set_race(r):
    st.session_state.race=r
    st.session_state.analysis=None
    st.session_state.result=None
    st.session_state.demo_result=None

with st.sidebar:
    st.header("Réglages")
    if st.button("Réinitialiser les paramètres"):
        for k in ("sim","seed","threshold","sources","confidence","limit","temp"):
            st.session_state.pop(k,None)
        st.rerun()
    sims=st.slider("Simulations",1000,30000,10000,1000,key="sim")
    seed=st.number_input("Graine",0,1000000,42,key="seed")
    threshold=st.slider("Taux maximal de citations",0.,1.,.30,.05,key="threshold")
    sources=st.slider("Sources presse minimales",1,10,3,key="sources")
    confidence=st.slider("Couverture minimale",0.,1.,.35,.05,key="confidence")
    limit=st.slider("Maximum de profils",0,5,3,key="limit")
    temperature=st.slider("Température",.5,3.,1.,.25,key="temp")
    cfg=Config(int(sims),int(seed),float(temperature),int(sources),float(threshold),float(confidence),int(limit))
    if st.button("Activer le mode démonstration"):
        r,a=demo_race();set_race(r);st.session_state.demo_result=a
    st.caption("Paramètres exploratoires, à figer avant les tests.")

tab=st.selectbox("Navigation",["Courses","Radar Hidden Horse","Pronostics","Fiche cheval","Comparaison","Arrivées","Historique","Bilan","Backtesting","Calibration","Journal personnel","Documentation"],key="nav")
race=st.session_state.race
if race:
    if race.get("synthetic"):
        st.warning("DÉMONSTRATION — données fictives")
    else:
        st.caption("Actualisé : "+race["as_of"][:16].replace("T"," ")+" UTC · "+race.get("source","Import réel"))
    st.write(f"**{race['race_id']} · {race.get('track','—')}** · {race.get('name','')} · {race.get('distance','—')} m")
    ac=st.session_state.analysis
    c1,c2,c3=st.columns(3)
    c1.metric("Partants",len(active(race)))
    c2.metric("Profils radar",len(ac["candidates"]) if ac else "—")
    c3.metric("Couverture",f"{sum(r['confidence'] for r in ac['rows'])/len(ac['rows']):.0%}" if ac and ac["rows"] else "—")
if tab in ("Radar Hidden Horse","Pronostics","Fiche cheval","Comparaison","Arrivées") and not race:
    st.info("Charge d'abord une course réelle dans Courses, ou active la démonstration dans les réglages.")
    st.stop()
st.caption("Estimations non calibrées ; aucun résultat garanti.")
def error_action(call):
    try: return call()
    except Exception as e:
        st.error(f"{type(e).__name__} : {e}")
        return None

db_path=Path(os.environ.get("KAMUSONA_DB","data/archive_v2.sqlite"))
db_path.parent.mkdir(parents=True,exist_ok=True)
archive=Archive(db_path)
if tab=="Courses":
    st.subheader("Programme des courses")
    day=st.date_input("Date des courses",value=datetime.now(pmu_live.PARIS).date())
    filt=st.segmented_control("Programme",["Toutes","Quinté+","France","Étranger"],default="Toutes")
    if st.button("Actualiser le programme",type="primary"):
        cached_program.clear()
    with st.spinner("Chargement du programme PMU…"):
        courses=error_action(lambda:cached_program(day))
    if courses:
        subset=[c for c in courses if filt=="Toutes" or (filt=="Quinté+" and c["quinte"]) or (filt=="France" and c["country"]=="FRA") or (filt=="Étranger" and c["country"] not in ("FRA",""))]
        c1,c2,c3=st.columns(3)
        c1.metric("Réunions",len({c["r"] for c in courses}));c2.metric("Courses",len(courses));c3.metric("Quinté+",sum(c["quinte"] for c in courses))
        if subset:
            labels={c["race_id"]:c for c in subset}
            now=datetime.now(timezone.utc)
            future=lambda c:c.get("start_at") and stamp(c["start_at"])>now and c["status"]=="PROGRAMMEE"
            default=next((i for i,c in enumerate(subset) if c["quinte"] and future(c)),None)
            if default is None:default=next((i for i,c in enumerate(subset) if future(c)),0)
            selection=st.selectbox("Choisir une course",list(labels),index=default,format_func=lambda x:f"{'★ QUINTÉ+ · ' if labels[x]['quinte'] else ''}{labels[x]['hour']} · R{labels[x]['r']}C{labels[x]['c']} · {labels[x]['track']} ({labels[x]['country']})")
            course=labels[selection]
            st.write(f"**{course['name']}** · {pmu_live.LABEL.get(course['discipline'],'Non gérée')} · {course['distance']} m · {course['declared']} déclarés")
            if course["arrival_groups"]:
                st.write("Arrivée publiée :",course["arrival_groups"])
            if st.button("Charger et analyser la course",type="primary",disabled=not future(course)):
                def load_live():
                    r=pmu_live.participants(course)
                    a=analyze(r,cfg)
                    a["pronostics"]=estimates(r,a)
                    return r,a
                pair=error_action(load_live)
                if pair:
                    set_race(pair[0]);st.session_state.analysis=pair[1];st.rerun()
            with st.expander("Toutes les courses du filtre",expanded=True):
                st.dataframe(pd.DataFrame([{"R/C":f"R{c['r']}C{c['c']}","Heure":c["hour"],"Hippodrome":c["track"],"Pays":c["country"],"Course":c["name"],"Quinté":c["quinte"],"Statut":c["status"]} for c in subset]),hide_index=True)
        else:st.info("Aucune course pour ce filtre.")
    else:
        st.warning("Programme PMU indisponible. Réessaie ou importe une course. Aucune donnée fictive substituée.")
    if race:
        st.subheader("Partants de la course chargée")
        st.dataframe(pd.DataFrame([{k:h.get(k) for k in ("num","nom","musique","odds","driver","non_partant")} for h in race["runners"]]),hide_index=True)
        if st.session_state.analysis and st.session_state.analysis["rows"]:
            a=st.session_state.analysis
            st.subheader("Radar • synthèse")
            if a["candidates"]:
                for r in a["rows"]:
                    if r["num"] in a["candidates"]:
                        st.markdown(f"**N°{r['num']} — {r['nom']}** · {r['p_place3_5']:.1%} estimé 3e–5e")
            else:st.info("Aucun profil caché ne répond actuellement aux critères.")
            st.caption("Consulte Pronostics ou Radar Hidden Horse pour les détails.")
        if not race.get("synthetic"):
            with st.expander("Ajouter les pronostics de la presse (facultatif)"):
                raw=st.text_area("Une source par ligne : Source : numéros séparés par des espaces")
                if st.button("Ajouter et recalculer"):
                    def press_update():
                        import re,copy
                        r=copy.deepcopy(race);now=datetime.now(timezone.utc)
                        if now>=stamp(r["start_at"]):raise ValueError("Course déjà partie")
                        valid_nums={h["num"] for h in r["runners"]}
                        press=[]
                        for line in raw.splitlines():
                            if ":" not in line:continue
                            source,values=line.split(":",1)
                            nums=list(dict.fromkeys(int(n) for n in re.findall(r"\d+",values) if int(n) in valid_nums))
                            if source.strip() and nums:press.append({"source":source.strip(),"numbers":nums,"known_at":now.isoformat()})
                        if not press:raise ValueError("Aucune source lisible")
                        r["press"]=press;r["as_of"]=now.isoformat()
                        a=analyze(r,cfg);a["pronostics"]=estimates(r,a)
                        return r,a
                    pair=error_action(press_update)
                    if pair:set_race(pair[0]);st.session_state.analysis=pair[1];st.rerun()
    with st.expander("Import manuel JSON ou CSV / Démonstration"):
        mode=st.radio("Source",["JSON","CSV"])
        if mode=="JSON":
            f=st.file_uploader("Snapshot JSON",type="json")
            if st.button("Charger JSON") and f:
                r=error_action(lambda:loads_race(f.getvalue()))
                if r:set_race(r);st.rerun()
        else:
            f=st.file_uploader("Partants CSV",type="csv")
            meta=st.text_area("Métadonnées JSON",value=json.dumps({k:v for k,v in race.items() if k not in ("runners","press")},ensure_ascii=False,indent=2) if race else "{}")
            if st.button("Importer CSV") and f:
                r=error_action(lambda:csv_race(f.getvalue().decode("utf-8-sig"),json.loads(meta)))
                if r:set_race(r);st.rerun()
        if st.button("Ouvrir la démonstration"):
            r,result=demo_race();set_race(r);st.session_state.demo_result=result;st.rerun()
elif tab in ("Radar Hidden Horse","Fiche cheval","Comparaison"):
    if st.button("Analyser / recalculer",type="primary"):
        st.session_state.analysis=error_action(lambda:analyze(race,cfg))
    a=st.session_state.analysis
    if not a: st.warning("Lance l'analyse pour afficher les résultats.")
    else:
        if a["config"]!=cfg.__dict__: st.warning("Analyse antérieure aux réglages actuels : recalcule si nécessaire.")
        rows=a["rows"]; df=pd.DataFrame(rows)
        if not rows: st.warning("Aucun partant actif.")
        elif tab=="Radar Hidden Horse":
            st.header("Radar des profils négligés")
            c1,c2,c3=st.columns(3)
            c1.metric("Partants",len(rows));c2.metric("Sources",a["sources"]);c3.metric("Profils à étudier",len(a["candidates"]))
            st.write(a["message"])
            for n in a["candidates"]:
                r=next(r for r in rows if r["num"]==n)
                with st.expander(f"N°{n} — {r['nom']} | 3e–5e : {r['p_place3_5']:.1%}",expanded=True):
                    st.write("**Indices observés :**", "; ".join(r["positive"]))
                    st.write("**Risques :**", "; ".join(r["negative"]) or "Aucun signal détecté — ne signifie pas absence de risque")
                    st.write(f"Couverture sportive : {r['confidence']:.0%}")
            df["profil"]=df.apply(lambda r: "CHEVAL CACHÉ" if r["num"] in a["candidates"] else "RISQUÉ" if r["risk_known"] and r["risk"]>=.25 else "OUTSIDER" if r["neglected_market"] or r["neglected_press"] else "BASE TECHNIQUE" if r["rank_technical"]<=3 else "À ÉTUDIER",axis=1)
            cols=["num","nom","profil","musique","odds","odds_change","rank_press","rank_market","rank_technical","p_win","p_top5","p_place3_5","confidence","risk"]
            st.dataframe(df[cols].sort_values("p_place3_5",ascending=False),column_config={k:st.column_config.NumberColumn(format="percent") for k in ["p_win","p_top5","p_place3_5","confidence"]},hide_index=True)
            st.download_button("Exporter CSV",df[cols].to_csv(index=False),"analyse.csv","text/csv")
            st.download_button("Exporter JSON",json.dumps(a,ensure_ascii=False,indent=2,allow_nan=False),"analyse.json","application/json")
            if st.button("Enregistrer l'analyse avant départ"):
                ident=error_action(lambda:archive.save(race,a))
                if ident: st.success(f"Instantané enregistré : {ident[:12]}")
        elif tab=="Fiche cheval":
            n=st.selectbox("Cheval",list(df["num"]),format_func=lambda n:f"{n} — {df.loc[df.num==n,'nom'].iloc[0]}")
            r=next(r for r in rows if r["num"]==n)
            st.subheader(r["nom"])
            st.write("Musique :",r["musique"])
            runs,unknown=parse_music(r["musique"])
            st.dataframe(pd.DataFrame([x.__dict__ for x in runs]),hide_index=True)
            if unknown: st.warning(f"Symboles non compris : {unknown}")
            st.bar_chart(pd.DataFrame({"place":["1","2","3","4","5","Non classé"],"probabilité":[r["p_win"],r["p_top2"]-r["p_win"],r["p_place3"],r["p_place4"],r["p_place5"],r["p_non_classed"]]}).set_index("place"))
            st.write("**Indicateurs sportifs**")
            st.dataframe(pd.DataFrame([{"indicateur":k,"valeur":v} for k,v in r["features"].items()]),hide_index=True)
            st.write("Données manquantes :",r["missing"]);st.write("Signaux :",r["positive"]);st.write("Vigilance :",r["negative"])
            st.json(next(h for h in race["runners"] if int(h["num"])==n))
        else:
            st.header("Comparaison indépendante : probabilité de 3e–5e")
            st.dataframe(df[["num","nom","rank_press","rank_market","rank_technical","p3_5_music","p3_5_technical","p3_5_market","p3_5_press","p_place3_5","p3_5_combined"]],hide_index=True)
            st.caption("Un modèle indisponible reste vide, il n'est pas remplacé par un zéro.")
elif tab=="Pronostics":
    st.header("Pronostics • Généraliste / Hidden Horse")
    st.caption("Événements de classement simulés. Disponibilité effective des jeux, rapports et remboursements non calculés.")
    col1,col2=st.columns(2)
    multi=col1.selectbox("Multi — nombre de chevaux",[4,5,6,7],index=1)
    mini=col2.selectbox("Mini Multi — nombre de chevaux",[4,5,6],index=1)
    if st.button("Générer les estimations",type="primary"):
        def generate():
            a=analyze(race,cfg)
            a["pronostics"]=estimates(race,a,multi,mini)
            return a
        a=error_action(generate)
        if a: st.session_state.analysis=a
    a=st.session_state.analysis
    if not a or "pronostics" not in a:
        st.info("Génère les estimations pour comparer les deux stratégies.")
    else:
        if a["config"]!=cfg.__dict__:st.warning("Réglages modifiés : relance le calcul.")
        g=a["pronostics"]
        if (g.get("multi_size"),g.get("mini_size"))!=(multi,mini):st.warning("Tailles Multi modifiées : génère de nouvelles estimations.")
        if g["rows"]:
            choices=list(dict.fromkeys(r["jeu"] for r in g["rows"]))
            selected=st.selectbox("Filtrer par jeu",["Tous",*choices])
            rows=[r for r in g["rows"] if selected=="Tous" or r["jeu"]==selected]
            st.dataframe(pd.DataFrame([{"Jeu":r["jeu"],"Stratégie":r["strategie"],"Chevaux":" – ".join(map(str,r["selection"])),
                              "Radar":" – ".join(map(str,r["radar"])) or "—","Estimation":r["probabilite"],"Réalisations":r["succes_simules"],
                              "Tirages":r["simulations"]} for r in rows]),hide_index=True,
                              column_config={"Estimation":st.column_config.NumberColumn(format="percent")})
            st.caption("Les estimations sont des fréquences dans les tirages, pas des probabilités validées. Aucun profil Radar n'est forcé.")
            with st.expander("Détails et incertitude numérique"):
                st.json(rows)
            st.download_button("Exporter les pronostics JSON",json.dumps(g,ensure_ascii=False,indent=2),"pronostics.json","application/json")
            st.download_button("Exporter les pronostics CSV",pd.DataFrame(g["rows"]).drop(columns=["event"]).to_csv(index=False),"pronostics.csv","text/csv")
            if st.button("Archiver les estimations avant départ"):
                ident=error_action(lambda:archive.save(race,a))
                if ident:st.success(f"Instantané enregistré : {ident[:12]}")
        else: st.warning("Aucun événement compatible.")
        if g["unavailable"]:
            with st.expander("Événements non applicables à l'effectif"):
                st.dataframe(pd.DataFrame(g["unavailable"]),hide_index=True)
elif tab=="Arrivées":
    st.header("Arrivée séparée des prédictions")
    f=st.file_uploader("Arrivée officielle au format JSON",type="json")
    if st.button("Charger l'arrivée") and f:
        def load():
            obj=json.loads(f.getvalue());validate_result(race,obj);return obj
        r=error_action(load)
        if r: st.session_state.result=r
    if race.get("synthetic") and st.button("Charger l'arrivée fictive"):
        if st.session_state.get("demo_result"): st.session_state.result=st.session_state.demo_result
        else: st.warning("Pas d'arrivée de démonstration associée.")
    result=st.session_state.get("result")
    if result:
        st.json(result)
        if st.button("Archiver l'arrivée"):
            ident=error_action(lambda:archive.save_result(race,result))
            if ident: st.success("Arrivée archivée")
        if st.session_state.analysis:
            candidates=set(st.session_state.analysis["candidates"])
            st.write("Profils étudiés ayant fini 3e–5e :",sorted(candidates&set(result["order"][2:5])))
elif tab=="Historique":
    st.header("Archives append-only")
    for table in ("snapshots","results"):
        records=archive.list(table)
        st.subheader(table)
        st.dataframe(pd.DataFrame([{k:v for k,v in r.items() if k!="payload"} for r in records]),hide_index=True)
        st.download_button(f"Exporter {table}",json.dumps(records,ensure_ascii=False,indent=2),f"{table}.json","application/json")
elif tab=="Bilan":
    st.header("Bilan par jeu et stratégie")
    st.caption("Bilan statistique, sans mise ni gain. Une observation par course, jeu et stratégie ; démo et imports réels séparés.")
    mode=st.radio("Source du bilan",["Archives","Historique chargé"])
    if mode=="Archives":
        results={}
        for rec in reversed(archive.list("results")):
            results[rec["race_id"]]=rec["payload"]
        entries=[]
        for rec in reversed(archive.list("snapshots")):
            p=rec["payload"];r=p["race"]
            if r["race_id"] in results and p["analysis"].get("pronostics"):
                entries.append((r,p["analysis"],results[r["race_id"]]))
        rep=error_action(lambda:summarize(entries))
    else:
        if st.button("Tester les jeux sur l'historique",type="primary"):
            st.session_state.games_report=error_action(lambda:backtest_games(st.session_state.dataset,Config(simulations=min(1500,sims),seed=int(seed),temperature=temperature,min_sources=sources,neglected_share=threshold,min_confidence=confidence,max_candidates=limit)))
        rep=st.session_state.get("games_report")
    if rep:
        st.dataframe(pd.DataFrame(rep),hide_index=True,column_config={"taux":st.column_config.NumberColumn(format="percent")})
        st.download_button("Exporter bilan par stratégie",pd.DataFrame(rep).to_csv(index=False),"bilan_strategies.csv","text/csv")
    else:st.info("Aucune analyse associée à une arrivée, ou aucun test lancé.")
elif tab in ("Backtesting","Calibration"):
    st.header(tab+" — analyse chronologique")
    f=st.file_uploader("Historique JSON : couples race/result",type="json")
    if st.button("Charger l'historique") and f:
        data=error_action(lambda:json.loads(f.getvalue()))
        if isinstance(data,list):
            st.session_state.dataset=data;st.session_state.report=None;st.session_state.calib=None;st.session_state.games_report=None
        elif data is not None: st.error("Une liste JSON est requise.")
    if st.button("Historique fictif (40 courses)"):
        st.session_state.dataset=demo_history();st.session_state.report=None;st.session_state.calib=None;st.session_state.games_report=None
    data=st.session_state.dataset
    st.write(f"{len(data)} entrées chargées ; vérifier leur provenance.")
    if tab=="Backtesting":
        if st.button("Lancer le backtest"):
            st.session_state.report=error_action(lambda:evaluate(data,Config(simulations=min(3000,sims),seed=int(seed),temperature=temperature,min_sources=sources,neglected_share=threshold,min_confidence=confidence,max_candidates=limit)))
        rep=st.session_state.get("report")
        if rep:
            if rep["synthetic"]: st.warning("Résultats sur données fictives uniquement.")
            st.json({k:v for k,v in rep.items() if k not in ("models","common_sample","neglected_sample","segments","details","calibration")})
            for k in ("models","common_sample","neglected_sample","segments"):
                st.subheader(k);st.dataframe(pd.DataFrame(rep[k]),hide_index=True)
            if rep["calibration"]: st.line_chart(pd.DataFrame(rep["calibration"]).set_index("bin")[["prévision","observé"]])
            st.download_button("Exporter le rapport",json.dumps(rep,ensure_ascii=False,indent=2),"backtest.json","application/json")
    else:
        if st.button("Lancer la calibration exploratoire"):
            st.session_state.calib=error_action(lambda:tune_temperature(data,Config(simulations=min(2000,sims),seed=int(seed))))
        c=st.session_state.get("calib")
        if c:
            st.write("Température exploratoire :",c["temperature"],"| apprentissage :",c["train_count"],"| test :",c["test_count"])
            st.dataframe(pd.DataFrame(c["trials"]),hide_index=True)
            st.write("Test avant / après")
            st.dataframe(pd.DataFrame([{"version":k,**next(r for r in c[k]["models"] if r["modèle"]=="places")} for k in ("test_before","test_after")]),hide_index=True)
            st.download_button("Exporter calibration",json.dumps(c,ensure_ascii=False,indent=2),"calibration.json","application/json")
elif tab=="Journal personnel":
    st.subheader("Journal personnel — suivi manuel")
    st.caption("Aucune connexion au compte PMU, aucun pari automatique. Les données restent dans cette session ; exporte-les avant de fermer.")
    if "journal" not in st.session_state:st.session_state.journal=[]
    with st.form("journal_entry"):
        game=st.selectbox("Jeu",["Quinté+","Quarté+","Tiercé","Couplé","Simple","Trio","Multi","2sur4","Autre"])
        ref=st.text_input("Course",value=race.get("race_id","") if race else "")
        chosen=st.text_input("Chevaux effectivement joués (facultatif)")
        stake=st.number_input("Mise réelle déjà effectuée (€)",min_value=0.,value=0.,step=1.)
        settled=st.checkbox("Rapport connu")
        paid=st.number_input("Somme réellement reçue (€)",min_value=0.,value=0.,step=1.)
        if st.form_submit_button("Enregistrer dans mon journal"):
            if ref.strip() and stake>0:
                st.session_state.journal.append({"course":ref,"jeu":game,"chevaux":chosen,"mise":stake,"gain":paid if settled else None})
            else:st.warning("Renseigne la course et une mise déjà effectuée.")
    if st.session_state.journal:
        df=pd.DataFrame(st.session_state.journal)
        closed=df[df.gain.notna()]
        st.metric("Bilan des jeux clôturés",f"{(closed.gain.sum()-closed.mise.sum()):.2f} €")
        st.dataframe(df,hide_index=True)
        st.download_button("Exporter mon journal",df.to_csv(index=False),"journal_personnel.csv","text/csv")
else:
    doc=Path(__file__).with_name("README.md")
    st.markdown(doc.read_text(encoding="utf-8") if doc.exists() else "Kamusona Turf Radar — mode démonstration. Importer les données dans Courses ; les estimations ne sont pas calibrées.")
