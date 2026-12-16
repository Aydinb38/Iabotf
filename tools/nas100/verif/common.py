# En-tête commun des scripts de vérification : aucune écriture dans le dépôt, période de réserve jamais chargée.
import os, sys, tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
# Dossier de travail (caches, sorties) : hors du dépôt. Variable NAS100_VERIF_TMP pour le choisir.
S = os.environ.get("NAS100_VERIF_TMP") or os.path.join(tempfile.gettempdir(), "nas100_verif")
os.makedirs(S, exist_ok=True)
os.environ["NUMBA_CACHE_DIR"] = os.path.join(S, "numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True
REPO = os.path.dirname(os.path.dirname(os.path.dirname(ICI)))
sys.path.insert(0, os.path.join(REPO, "tools", "nas100"))
import numpy as np
import pandas as pd
HOLD = pd.Timestamp("2025-07-01")
LIMIT = HOLD - pd.Timedelta(hours=6)       # même borne que nasdata.load_bars : 2025-06-30 18:00

def read_cfd_safe(columns=None, start=None, end=None):
    """Lecture directe du parquet CFD avec filtre poussé dans pyarrow : aucune ligne >= 2025-06-30 18:00 n'est chargée."""
    import pyarrow.parquet as pq, pyarrow.dataset as ds, pyarrow as pa
    path = os.path.join(REPO, "data", "nas100", "cfd_m1.parquet")
    lim = LIMIT if end is None else min(LIMIT, pd.Timestamp(end))
    filt = [("time", "<", lim)]
    if start is not None:
        filt.append(("time", ">=", pd.Timestamp(start)))
    d = pd.read_parquet(path, columns=columns, filters=filt)
    assert d.index.max() < LIMIT
    return d
