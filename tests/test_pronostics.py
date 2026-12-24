"""Lecture des pronostics du PMU (Equidia + presse)."""
import datetime as dt
import requests
import pmu_client as pmu

class Rep:
    def __init__(self, data, code=200):
        self.data, self.status_code, self.content = data, code, b"x"
    def json(self):
        return self.data

DETAIL = {"commentaire": {"texte": "...", "source": "EQUIDIA"},
          "syntheses": [{"intitule": "Favoris", "classement": [{"numPmu": n, "nbFoisCite": 9} for n in (6, 3, 2, 7)]}],
          "cribles": [{"numPmu": n, "nom": "A", "commentaire": "."} for n in range(1, 9)],
          "avis": [{"societe": "Experts Equidia", "pronostics": [{"numPmu": n} for n in (12, 7, 3, 1)]},
                   {"societe": "Le Parisien", "journaliste": "X", "pronostics": [{"numPmu": n} for n in (6, 3, 2, 7)]}]}
SIMPLE = {"source": "EQUIDIA", "selection": [{"num_partant": n, "rang": r} for r, n in ((2, 7), (1, 3), (3, 6), (4, 1))]}
JOUR = dt.date(2026, 12, 23)

def test_lire_avis():
    assert pmu.lire_avis(DETAIL) == [("Experts Equidia", [12, 7, 3, 1]), ("Le Parisien", [6, 3, 2, 7])]
    assert pmu.lire_avis(SIMPLE) == [("EQUIDIA", [3, 7, 6, 1])]
    assert pmu.lire_avis({}) == [] and pmu.lire_avis(None) == []

def test_prefere_le_pronostic_equidia(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **k: Rep(DETAIL if "detailles" in url else SIMPLE))
    d = pmu.get_pronostics(JOUR, 1, 1)
    assert d["equidia"] == ("EQUIDIA", [3, 7, 6, 1]) and len(d["avis"]) == 3

def test_equidia_expert_a_defaut_et_pannes(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **k: Rep(DETAIL) if "detailles" in url else Rep({}, 404))
    assert pmu.get_pronostics(JOUR, 1, 1)["equidia"][0] == "Experts Equidia"
    def panne(*a, **k):
        raise requests.ConnectionError()
    monkeypatch.setattr(requests, "get", panne)
    d = pmu.get_pronostics(JOUR, 1, 1)
    assert d["equidia"] is None and d["avis"] == [] and "ConnectionError" in d["etat"]

def test_source_repetee_une_seule_fois(monkeypatch):
    double = {"avis": [{"societe": "DATAHIPPIQUE", "pronostics": [{"numPmu": n} for n in (12, 17, 6)]}] * 2}
    monkeypatch.setattr(requests, "get", lambda url, **k: Rep(double))
    assert pmu.get_pronostics(JOUR, 2, 8)["avis"] == [("DATAHIPPIQUE", [12, 17, 6])]
