"""Collecte du soir : bon jour après minuit, rattrapage des soirs ratés."""
import datetime as dt
import collect

def test_jour_du_soir():
    assert collect.jour_du_soir(dt.datetime(2026, 12, 23, 0, 12)) == dt.date(2026, 12, 22)
    assert collect.jour_du_soir(dt.datetime(2026, 12, 22, 23, 50)) == dt.date(2026, 12, 22)

def test_rattrapage(tmp_path, monkeypatch):
    monkeypatch.setattr(collect, "DOSSIER", tmp_path)
    monkeypatch.setattr(collect.time, "sleep", lambda *_: None)
    for j in ("2026-12-19", "2026-12-20", "2026-12-21"):
        (tmp_path / f"{j}_matin.csv").write_text("date\n")
    (tmp_path / "2026-12-19_soir.csv").write_text("date,arrivee\n2026-12-19,1-2-3\n")
    (tmp_path / "2026-12-21_soir.csv").write_text("date,arrivee\n2026-12-21,\n")
    vus = []
    monkeypatch.setattr(collect.pmu, "get_programme", lambda j: vus.append(j.isoformat()) or {})
    monkeypatch.setattr(collect.pmu, "lister_courses", lambda _: [{"reunion": 1, "course": 1, "arrivee": [4, 2, 1]}])
    monkeypatch.setattr(collect.pmu, "get_partants", lambda *_: [{"num": 4, "nom": "A"}])
    collect.rattraper(dt.date(2026, 12, 22))
    assert vus == ["2026-12-21", "2026-12-20"]
    assert not collect.soir_vide("2026-12-21") and not collect.soir_vide("2026-12-20")
    assert (tmp_path / "2026-12-19_soir.csv").read_text().endswith("1-2-3\n")

def test_echec_garde_ancien_fichier(tmp_path, monkeypatch):
    monkeypatch.setattr(collect, "DOSSIER", tmp_path)
    (tmp_path / "2026-12-20_matin.csv").write_text("date\n")
    def panne(_):
        raise collect.pmu.PMUError("panne")
    monkeypatch.setattr(collect.pmu, "get_programme", panne)
    collect.rattraper(dt.date(2026, 12, 22))
    assert not (tmp_path / "2026-12-20_soir.csv").exists()
