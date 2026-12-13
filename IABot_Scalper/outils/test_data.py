"""Tests des regles d'heure (heure d'ete US avant/apres 2007, Londres, serveur Fusion = New York + 7 h)."""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import emu_csv  # noqa: E402


def utc(y, m, d, h=0, mi=0):
    return int(datetime(y, m, d, h, mi, tzinfo=timezone.utc).timestamp())


def test_us_dst_bounds_known_years():
    # debuts et fins officiels (2h locale) : 2005 et 2006 avec l'ancienne regle, 2007 et 2024 avec la nouvelle
    assert data.us_dst_utc_bounds(2005) == (utc(2005, 4, 3, 7), utc(2005, 10, 30, 6))
    assert data.us_dst_utc_bounds(2006) == (utc(2006, 4, 2, 7), utc(2006, 10, 29, 6))
    assert data.us_dst_utc_bounds(2007) == (utc(2007, 3, 11, 7), utc(2007, 11, 4, 6))
    assert data.us_dst_utc_bounds(2024) == (utc(2024, 3, 10, 7), utc(2024, 11, 3, 6))


def test_uk_dst_bounds():
    assert data.uk_dst_utc_bounds(2006) == (utc(2006, 3, 26, 1), utc(2006, 10, 29, 1))
    assert data.uk_dst_utc_bounds(2024) == (utc(2024, 3, 31, 1), utc(2024, 10, 27, 1))


def test_ny_offset_around_2006_change():
    # 2006-03-20 : l'ancienne regle laisse New York en heure d'hiver (UTC-5) ; 2006-10-31 : deja en hiver
    assert int(data.ny_offset([utc(2006, 3, 20, 15)])[0]) == -5 * 3600
    assert int(data.ny_offset([utc(2006, 4, 3, 15)])[0]) == -4 * 3600
    assert int(data.ny_offset([utc(2006, 10, 31, 15)])[0]) == -5 * 3600
    assert int(data.ny_offset([utc(2007, 3, 20, 15)])[0]) == -4 * 3600


def test_fusion_server_is_new_york_plus_7():
    t = [utc(2024, 1, 15, 22), utc(2024, 7, 15, 21)]   # 17:00 a New York en hiver et en ete
    srv = emu_csv.to_server(t)
    assert [(int(x) % 86400) // 3600 for x in srv] == [0, 0]   # minuit serveur = 17:00 New York


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)


def test_load_oanda_ne_lit_jamais_le_holdout(tmp_path, monkeypatch):
    import pandas as pd
    import pytest
    dossier = tmp_path / "bunqi__OANDA_TEST_TEST" / "1"
    dossier.mkdir(parents=True)
    mois = ["2025-10-01_to_2025-10-31", "2025-11-01_to_2025-11-30", "2025-12-01_to_2025-12-31",
            "2026-01-01_to_2026-01-31"]
    for m in mois:
        (dossier / f"OANDA_TEST_TEST_1_{m}.parquet").write_bytes(b"")
    lus = []

    def faux_parquet(path):
        lus.append(os.path.basename(path))
        debut = os.path.basename(path).split("_1_")[1][:10]
        t0 = data.ts(debut)
        t = [t0, t0 + 29 * 86400 + 23 * 3600 + 59 * 60]   # epoch : une barre au debut, une a la fin du mois
        return pd.DataFrame({"time": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1})

    monkeypatch.setattr(data, "HF", str(tmp_path))
    monkeypatch.setattr(data.pd, "read_parquet", faux_parquet)
    d = data.load_oanda("TEST_TEST")                                   # fin par defaut : debut du holdout
    assert lus == [f"OANDA_TEST_TEST_1_{m}.parquet" for m in mois[:2]]
    assert int(d["t"].max()) < data.ts(data.HOLDOUT_START)
    for fin in ("2026-01-01", None):                                   # holdout demande sans autorisation
        with pytest.raises(SystemExit):
            data.load_oanda("TEST_TEST", end=fin)
    lus.clear()
    d = data.load_oanda("TEST_TEST", end="2026-01-01", allow_holdout=True)
    assert len(lus) == 3 and int(d["t"].max()) < data.ts("2026-01-01")


def _mois_suivant(mois):
    a, m = int(mois[:4]), int(mois[5:7])
    return f"{a + m // 12}-{m % 12 + 1:02d}"


def test_load_bnq_ne_lit_jamais_le_holdout(tmp_path, monkeypatch):
    import pandas as pd
    import pytest
    dossier = tmp_path / "bnq-ii__MT5_TEST-Server_TEST" / "1m"
    dossier.mkdir(parents=True)
    mois = ["2025-10", "2025-11", "2025-12", "2026-01"]
    for m in mois:
        (dossier / f"{m}.parquet").write_bytes(b"")
    lus = []

    def faux_parquet(path):
        # fichiers mensuels en heure serveur : une barre a 00:00 le 1er du mois, une a 23:30 le dernier jour
        nom = os.path.basename(path)
        lus.append(nom)
        t = [data.ts(nom[:7]), data.ts(_mois_suivant(nom[:7])) - 30 * 60]
        return pd.DataFrame({"time": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0})

    monkeypatch.setattr(data, "HF", str(tmp_path))
    monkeypatch.setattr(data.pd, "read_parquet", faux_parquet)
    holdout = data.ts(data.HOLDOUT_START)
    # serveur en retard sur l'UTC (UTC-1 l'hiver US) : 23:30 serveur le 2025-11-30 = 00:30 UTC le 2025-12-01 (holdout),
    # ecartee par le filtre en UTC, y compris quand t est rendu en heure serveur (utc=False)
    d = data.load_bnq("TEST-Server", "TEST", winter=-1)                # fin par defaut : debut du holdout
    assert lus == ["2025-10.parquet", "2025-11.parquet"]
    assert len(d["t"]) == 3 and int(d["t"].max()) < holdout
    d = data.load_bnq("TEST-Server", "TEST", winter=-1, utc=False)
    assert len(d["t"]) == 3 and data.ts("2025-11-30 23:30") not in d["t"]
    # serveur en avance (UTC+2 l'hiver US) : le mois serveur 2025-12 commence le 2025-11-30 a 22:00 UTC, mais c'est
    # un mois du holdout : jamais lu sans autorisation
    lus.clear()
    d = data.load_bnq("TEST-Server", "TEST", winter=2)
    assert lus == ["2025-10.parquet", "2025-11.parquet"] and int(d["t"].max()) < holdout
    # hors holdout, le mois serveur suivant est lu s'il commence avant 'end' en UTC (aucune barre perdue)
    lus.clear()
    d = data.load_bnq("TEST-Server", "TEST", winter=2, end="2025-11-01")   # heure d'ete US : UTC+3
    assert lus == ["2025-10.parquet", "2025-11.parquet"]
    assert int(d["t"].max()) == data.ts("2025-10-31 21:00")                # 00:00 serveur le 2025-11-01
    for fin in ("2026-01-01", None):                                       # holdout demande sans autorisation
        with pytest.raises(SystemExit):
            data.load_bnq("TEST-Server", "TEST", end=fin)
    lus.clear()
    d = data.load_bnq("TEST-Server", "TEST", winter=-1, end=None, allow_holdout=True)
    assert lus == [f"{m}.parquet" for m in mois] and len(d["t"]) == 8     # tout, holdout compris
    assert int(d["t"].max()) == data.ts("2026-01-31 23:30") + 3600
    (dossier / "copie.parquet").write_bytes(b"")                           # periode illisible : refus
    with pytest.raises(SystemExit):
        data.load_bnq("TEST-Server", "TEST")


def test_load_binance_ne_lit_jamais_le_holdout(tmp_path, monkeypatch):
    import zipfile
    import pytest
    dossier = tmp_path / "data" / "binance" / "spot" / "TESTUSDT"
    dossier.mkdir(parents=True)
    mois = ["2025-10", "2025-11", "2025-12", "2026-01"]
    for m in mois:                                     # une kline a l'ouverture et une a la cloture du mois (ms)
        lignes = [data.ts(m) * 1000, (data.ts(_mois_suivant(m)) - 60) * 1000]
        with zipfile.ZipFile(dossier / f"TESTUSDT-1m-{m}.zip", "w") as z:
            z.writestr(f"TESTUSDT-1m-{m}.csv", "".join(f"{t},1,1,1,1,1,{t + 59999},1,1,1,1,0\n" for t in lignes))
    lus = []
    vrai_zip = zipfile.ZipFile

    def espion(chemin, *args, **kwargs):
        lus.append(os.path.basename(chemin))
        return vrai_zip(chemin, *args, **kwargs)

    monkeypatch.setattr(data, "ROOT", str(tmp_path))
    monkeypatch.setattr(data.zipfile, "ZipFile", espion)
    d = data.load_binance("TESTUSDT")                                  # fin par defaut : debut du holdout
    assert lus == [f"TESTUSDT-1m-{m}.zip" for m in mois[:2]]
    assert len(d["t"]) == 4 and int(d["t"].max()) == data.ts(data.HOLDOUT_START) - 60
    for fin in ("2026-01-01", None):                                   # holdout demande sans autorisation
        with pytest.raises(SystemExit):
            data.load_binance("TESTUSDT", end=fin)
    lus.clear()
    d = data.load_binance("TESTUSDT", end="2025-11-15")               # barres >= end ecartees du dernier mois lu
    assert lus == [f"TESTUSDT-1m-{m}.zip" for m in mois[:2]] and int(d["t"].max()) == data.ts("2025-11-01")
    lus.clear()
    d = data.load_binance("TESTUSDT", end=None, allow_holdout=True)
    assert lus == [f"TESTUSDT-1m-{m}.zip" for m in mois] and len(d["t"]) == 8     # tout, holdout compris
    assert int(d["t"].max()) == data.ts("2026-02-01") - 60
    (dossier / "TESTUSDT-1m-2025-11-30.zip").write_bytes(b"")         # fichier journalier : periode illisible
    with pytest.raises(SystemExit):
        data.load_binance("TESTUSDT")


def test_load_cache_refuse_un_cache_qui_touche_le_holdout(tmp_path, monkeypatch):
    import numpy as np
    import pytest
    monkeypatch.setattr(data, "CACHE", str(tmp_path))
    t = np.array([data.ts(j) for j in ("2025-10-01", "2025-11-15", "2025-11-30 23:59", "2025-12-01", "2026-01-05")])
    data.save_cache("avec_holdout", {"t": t, "c": np.arange(5.0)})
    data.save_cache("sans_holdout", {"t": t[:3], "c": np.arange(3.0)})
    for kw in ({}, {"end": "2025-11-01"}, {"end": "2026-01-01"}, {"end": None}):    # sans autorisation : refus
        with pytest.raises(SystemExit):
            data.load_cache("avec_holdout", **kw)
    assert list(data.load_cache("avec_holdout", end=None, allow_holdout=True)["c"]) == [0, 1, 2, 3, 4]
    assert list(data.load_cache("avec_holdout", end="2026-01-01", allow_holdout=True)["c"]) == [0, 1, 2, 3]
    assert list(data.load_cache("sans_holdout")["c"]) == [0, 1, 2]
    assert list(data.load_cache("sans_holdout", end="2025-11-15")["c"]) == [0]


def test_spread_profile_ne_lit_jamais_le_holdout(tmp_path, monkeypatch):
    import json
    import numpy as np
    import pandas as pd
    import pytest
    import spread_profile
    racine = tmp_path / "ticks"
    mois = {"2025-11": "2025-11-26", "2025-12": "2025-12-03", "2026-01": "2026-01-07"}   # un mercredi par mois
    for m in mois:
        dossier = racine / f"year={m[:4]}" / f"month={m[5:]}"
        dossier.mkdir(parents=True)
        (dossier / f"TEST-{m}-part0000.parquet").write_bytes(b"")
    lus = []

    def faux_parquet(path, columns=None):
        # un tick par minute du mercredi (spread 1), plus un tick egare le lundi 2025-12-01 a 16:07 UTC (spread 100)
        nom = os.path.basename(path)
        lus.append(nom)
        t = data.ts(mois[nom[5:12]]) + 60 * np.arange(1440)
        sp = np.ones(1440)
        if nom.startswith("TEST-2025-11"):
            t, sp = np.r_[t, data.ts("2025-12-01 16:07")], np.r_[sp, 100.0]
        return pd.DataFrame({"timestamp": pd.to_datetime(t, unit="s", utc=True), "bid_price": 1.0,
                             "ask_price": 1.0 + sp})

    monkeypatch.setattr(spread_profile.pd, "read_parquet", faux_parquet)
    monkeypatch.setattr(spread_profile, "PROFILS", str(tmp_path / "profils"))
    noms = sorted(os.path.relpath(str(f), str(racine)) for f in racine.rglob("*.parquet"))
    assert spread_profile.fichiers_ticks(str(racine)) == [str(racine / noms[0])]     # fin par defaut : holdout
    for fin in ("2026-01-01", None):                                                  # holdout sans autorisation
        with pytest.raises(SystemExit):
            spread_profile.fichiers_ticks(str(racine), end=fin)
    with pytest.raises(SystemExit):
        spread_profile.main([str(racine), "test", "--fin", "2026-01-01"])
    assert lus == []
    q50, _ = spread_profile.profile([str(racine / noms[0])])        # le tick du holdout est ecarte
    assert q50[11 * 60 + 7] == 1.0                                  # 16:07 UTC = 11:07 a New York (hiver)
    q50, _ = spread_profile.profile([str(racine / noms[0])], end=None)
    assert q50[11 * 60 + 7] == 50.5
    spread_profile.main([str(racine), "test"])
    with open(tmp_path / "profils" / "test.json") as f:
        assert json.load(f)["fichiers"] == noms[:1]
    lus.clear()
    spread_profile.main([str(racine), "test", "--autoriser-holdout"])   # garde levee : tous les fichiers
    with open(tmp_path / "profils" / "test.json") as f:
        assert json.load(f)["fichiers"] == noms
    assert len(lus) == 3
