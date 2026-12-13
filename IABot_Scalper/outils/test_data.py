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
