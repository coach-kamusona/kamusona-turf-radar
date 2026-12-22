from datetime import datetime, timedelta, timezone
import pytest
import pmu_client as pmu
import pmu_live as live

@pytest.mark.parametrize("statut,cat,expected",[
    ("PROGRAMMEE","A_PARTIR",True),("ROUGE_AUX_PARTANTS","A_PARTIR",True),
    ("ROUGE_AUX_PARTANTS","",True),("DEPART_CONFIRME","EN_COURS",False),
    ("ARRIVEE_DEFINITIVE_COMPLETE","A_PARTIR",False),("PROGRAMMEE","EN_COURS",False),
    ("ANNULEE","A_PARTIR",False),("INCONNU","",False),
])
def test_prestart(statut,cat,expected):
    assert pmu.statut_avant_depart(statut,cat)==expected

def test_adapter_rouge():
    now=datetime.now(timezone.utc)
    c={"race_id":"TEST","start_at":(now+timedelta(minutes=15)).isoformat(),"discipline":"p",
       "track":"Pau","distance":2400,"ground":"PSF","category":"","country":"FRA","name":"Fixture",
       "quinte":False,"status":"ROUGE_AUX_PARTANTS","status_category":"A_PARTIR","finished":False}
    raw={"participants":[{"numPmu":1,"nom":"Fixture","musique":"3p4p"}]}
    assert live.normalize_participants(raw,c,now)["runners"][0]["num"]==1
    with pytest.raises(ValueError): live.normalize_participants(raw,c,now+timedelta(minutes=20))
    c["status"]="DEPART_CONFIRME";c["status_category"]="EN_COURS"
    with pytest.raises(ValueError): live.normalize_participants(raw,c,now)

def test_programme_preserves_categorie():
    raw={"programme":{"reunions":[{"numOfficiel":3,"hippodrome":{"libelleCourt":"Pau"},"pays":{"code":"FRA"},
         "courses":[{"numOrdre":7,"statut":"ROUGE_AUX_PARTANTS","categorieStatut":"A_PARTIR",
             "heureDepart":1797949320000,"discipline":"PLAT","distance":2400}]}]}}
    a=pmu.lister_courses(raw["programme"]["reunions"])[0]
    b=live.normalize_program(raw,datetime(2026,12,22).date())[0]
    assert a["categorie_statut_pmu"]==b["status_category"]=="A_PARTIR"
