"""Faire executer un programme MQL5 par le vrai MetaTrader 5 du laboratoire, avec les scripts de outils/mt5/.

Un programme d'essai est un « Expert Advisor » dont tout le travail se fait dans OnTester (mode 3 du testeur, « calculs
mathematiques » : ni compte, ni reseau, ni donnees de marche). Il lit et ecrit des fichiers binaires dans Common\\Files\\scalpia.
Tous les fichiers de cette experience commencent par « export_ », portent un numero de passage tire au sort (deux passages en meme
temps ne se melangent pas) et sont effaces apres lecture. Le programme MQL5 relit un jeton et le rend transforme : on est sur de
lire la sortie de CE passage. Un avertissement de MetaEditor est un echec (un nombre tronque ne donne qu'un avertissement).
"""
from __future__ import annotations

import os
import pwd
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[3]
OUTILS_MT5 = RACINE / "outils" / "mt5"
MT5_RACINE = Path(os.environ.get("MT5_RACINE", "/opt/mt5_scalpia"))
TERMINAL = MT5_RACINE / "prefix" / "drive_c" / "MT5"
COMMUN = (MT5_RACINE / "prefix" / "drive_c" / "users" / pwd.getpwuid(os.getuid()).pw_name / "AppData" / "Roaming"
          / "MetaQuotes" / "Terminal" / "Common" / "Files" / "scalpia")
DELAI_S = 280            # un passage dans MT5 dure toujours moins de cinq minutes

ENTETE = """// Programme d'essai fabrique par labo/experiences/export_modele : ne pas modifier a la main.
#property strict
#property version "1.00"
int OnInit() { return(INIT_SUCCEEDED); }
void OnTick() {}
template<typename T> bool Lire(const string nom,T &a[])
  {
   int h=FileOpen("scalpia\\\\"+nom,FILE_READ|FILE_BIN|FILE_COMMON);
   if(h==INVALID_HANDLE) { Print("EXPORT_ERREUR lecture ",nom," ",GetLastError()); return(false); }
   ArrayResize(a,(int)(FileSize(h)/sizeof(T)));
   uint n=FileReadArray(h,a);
   FileClose(h);
   return(n==(uint)ArraySize(a));
  }
template<typename T> bool Ecrire(const string nom,const T &a[])
  {
   int h=FileOpen("scalpia\\\\"+nom,FILE_WRITE|FILE_BIN|FILE_COMMON);
   if(h==INVALID_HANDLE) { Print("EXPORT_ERREUR ecriture ",nom," ",GetLastError()); return(false); }
   uint n=FileWriteArray(h,a);
   FileClose(h);
   return(n==(uint)ArraySize(a));
  }
"""


class Echec(Exception):
    """MetaTrader 5 n'a pas pu compiler ou executer un programme."""


def installe() -> bool:
    return (TERMINAL / "terminal64.exe").exists() and (TERMINAL / "MetaEditor64.exe").exists()


def _memoire_metaeditor() -> int:
    """Memoire (octets) du plus gros processus MetaEditor en ce moment ; lecture seule de /proc."""
    plus = 0
    for d in Path("/proc").glob("[0-9]*"):
        try:
            if b"MetaEditor64" in (d / "cmdline").read_bytes():
                plus = max(plus, int((d / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE"))
        except OSError:
            pass
    return plus


def compiler(source: Path, delai: int = DELAI_S) -> dict:
    """Compile avec MetaEditor. Rend duree, memoire, taille, messages ; 'ok' est faux si rien n'est produit (sans erreur levee)."""
    memoire, fini = [0], threading.Event()

    def surveiller():
        while not fini.wait(0.5):
            memoire[0] = max(memoire[0], _memoire_metaeditor())
    threading.Thread(target=surveiller, daemon=True).start()
    r = subprocess.run([str(OUTILS_MT5 / "compiler.sh"), str(source), "--type", "experts"], capture_output=True, text=True,
                       env=os.environ | {"MT5_DELAI_COMPILATION": str(delai)})
    fini.set()
    texte = r.stdout + r.stderr
    ex5 = source.with_suffix(".ex5")
    ligne = re.search(r"^Result: .*$", texte, re.M)
    duree = re.search(r"avertissement\(s\), ([0-9.]+) s", texte)
    place = re.search(r"dans le terminal : .*\\MQL5\\Experts\\(.*)\.ex5", texte)
    avertissements = re.search(r"(\d+) warnings?", ligne.group(0)) if ligne else None
    messages = [x for x in texte.splitlines() if re.search(r"error|warning|ERREUR", x) and not x.startswith("Result")][:5]
    return {"ok": bool(place) and r.returncode in (0, 1), "propre": r.returncode == 0, "code": r.returncode,
            "resultat": ligne.group(0).strip() if ligne else None,
            "avertissements": int(avertissements.group(1)) if avertissements else None, "messages": messages, "memoire_metaeditor_mo": round(memoire[0] / 1e6),
            "duree_s": float(duree.group(1)) if duree else None, "source_octets": source.stat().st_size,
            "ex5_octets": ex5.stat().st_size if ex5.exists() else None, "expert": place.group(1) if place else None}


def compiler_options(source: Path, options: tuple) -> dict:
    """Compile avec des options de MetaEditor (par exemple "/avx2"), par le lanceur de ce dossier."""
    r = subprocess.run([str(Path(__file__).with_name("compiler_options.sh")), str(source), *options], capture_output=True, text=True)
    n = source.stem
    ligne = (r.stdout.strip().splitlines() or [r.stderr[-500:]])[-1]
    avertissements = re.search(r"(\d+) warnings?", ligne)
    return {"ok": r.returncode == 0, "resultat": ligne, "avertissements": int(avertissements.group(1)) if avertissements else None,
            "messages": r.stdout.strip().splitlines()[:5],
            "expert": f"ScalpIA\\{n}\\{n}"}


def executer(expert: str, nom: str, travail: Path, delai: int = DELAI_S) -> dict:
    """Lance OnTester dans le testeur. Rend les lignes « EXPORT ... » du journal, l'erreur critique eventuelle, le build."""
    dossier = travail / f"passage_{nom}"
    shutil.rmtree(dossier, ignore_errors=True)
    t0 = time.time()
    r = subprocess.run([str(OUTILS_MT5 / "tester.sh"), "--expert", expert, "--modele", "3", "--nom", f"export_{nom}",
                        "--sortie", str(dossier), "--delai", str(delai)], capture_output=True, text=True)
    f = dossier / "journal.txt"
    journal = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
    shutil.rmtree(dossier / "fichiers_ea", ignore_errors=True)
    build = re.search(r"MetaTrader 5 x64 build (\d+)", journal)
    return {"code": r.returncode, "duree_s": round(time.time() - t0, 1), "build": int(build.group(1)) if build else None,
            "lignes": re.findall(r"\t(EXPORT .*)", journal), "erreurs": re.findall(r"EXPORT_ERREUR.*", journal),
            "critique": [x.split("\t")[-1] for x in journal.splitlines()
                         if re.search(r"critical|zero divide|out of range|stack overflow|abnormal", x, re.I)][:5],
            "processeur": next((x.split("\t")[-1] for x in journal.splitlines() if "Xeon" in x or "Core" in x), None),
            "sortie": (r.stdout + r.stderr)[-1500:]}


def valeur(passage: dict, cle: str) -> float:
    """Lit « cle=nombre » dans les lignes EXPORT du journal."""
    m = re.search(rf"\b{cle}=([-0-9.eE+]+)", " ".join(passage["lignes"]))
    if not m:
        raise Echec(f"« {cle} » absent du journal : {passage['lignes'][:5]} {passage['erreurs']} {passage['critique']} "
                    f"{passage['sortie'][-600:]}")
    return float(m.group(1))


MASQUE = 0x5A5A5A5A
FIN = """
double OnTester()
  {
   long jeton[];
   if(!Lire("export_jeton.bin",jeton)) return(-1);
   const double rendu=Travail();
   jeton[0]=jeton[0]^@MASQUE@;
   if(!Ecrire("export_retour.bin",jeton)) return(-1);
   return(rendu);
  }
"""


def faire(nom: str, corps: str, entrees: dict, sorties: dict, travail: Path, tolerer_critique: bool = False, options: tuple = ()):
    """Ecrit le programme, le compile, donne les entrees {nom: tableau}, l'execute et relit les sorties {nom: type}.
    `corps` definit « double OnTester() » et nomme ses fichiers « export_xxx.bin » ; les vrais noms portent le numero du passage.
    Rend (tableaux lus, compilation, passage)."""
    numero, jeton = secrets.token_hex(4), secrets.randbits(62)
    prog = f"export_{nom}_{numero}"
    if corps.count("double OnTester()") != 1:
        raise Echec(f"{nom} : le programme doit definir « double OnTester() » une fois")
    texte = corps.replace("double OnTester()", "double Travail()") + FIN.replace("@MASQUE@", str(MASQUE))
    dossier = travail / prog
    dossier.mkdir(parents=True)
    source = dossier / f"{prog}.mq5"
    source.write_text(ENTETE + texte.replace('"export_', f'"export_{numero}_'), encoding="ascii")

    def fichier(f):
        return COMMUN / f"export_{numero}_{f}.bin"
    try:
        c = compiler_options(source, options) if options else compiler(source)
        if not c["ok"]:
            raise Echec(f"compilation de {nom} : {c}")
        if c["avertissements"] != 0:
            raise Echec(f"compilation de {nom} avec avertissement, refusee : {c}")
        COMMUN.mkdir(parents=True, exist_ok=True)
        for f, a in (entrees | {"jeton": np.array([jeton], np.int64)}).items():
            np.ascontiguousarray(a).tofile(fichier(f))
        p = executer(c["expert"], f"{nom}_{numero}", travail)
        lus = {f: np.fromfile(fichier(f), dtype=t) for f, t in sorties.items() if fichier(f).exists()}
        retour = np.fromfile(fichier("retour"), dtype=np.int64) if fichier("retour").exists() else np.zeros(0, np.int64)
    finally:
        _effacer(prog, numero)
    if not tolerer_critique:
        if p["erreurs"] or p["critique"] or p["code"] != 0 or len(lus) != len(sorties):
            raise Echec(f"execution de {nom} : {p}")
        if retour.tolist() != [jeton ^ MASQUE]:
            raise Echec(f"execution de {nom} : le jeton du passage n'est pas revenu ({retour.tolist()})")
    return lus, c, p


def _effacer(prog: str, numero: str) -> None:
    """Enleve du terminal ce que CE passage y a mis (tous les noms portent son numero : aucun autre passage n'est touche)."""
    shutil.rmtree(TERMINAL / "MQL5" / "Experts" / "ScalpIA" / prog, ignore_errors=True)
    for dossier, motif in ((COMMUN, f"export_{numero}_*"), (TERMINAL / "scalpia", f"test_{prog}*"),
                           (TERMINAL / "scalpia" / "rapports", f"{prog}*"), (TERMINAL / "MQL5" / "Profiles" / "Tester", f"*{prog}*")):
        for f in dossier.glob(motif):
            f.unlink(missing_ok=True)


# ----------------------------------------------------------------------------------------------------------------
# comparaison au bit pres
# ----------------------------------------------------------------------------------------------------------------
def _ecart_udp(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Nombre de nombres a virgule qui separent a de b (0 = le meme ; -0 et +0 comptent pour le meme)."""
    entier = np.int64 if a.dtype == np.float64 else np.int32
    bas = np.iinfo(entier).min

    def rang(x):
        r = x.view(entier).astype(np.int64)
        return np.where(r < 0, bas - r, r)
    ra, rb = rang(a), rang(b)
    grossier = np.abs(ra.astype(np.float64) - rb.astype(np.float64))
    with np.errstate(over="ignore"):
        exact = np.abs(ra - rb).astype(np.float64)
    return np.where(grossier < 2.0**60, exact, grossier)


def comparer(python: np.ndarray, mql5: np.ndarray) -> dict:
    """Compare deux tableaux au bit pres (deux « pas un nombre » sont egaux). Ecart en unites de derniere position (udp)."""
    a, b = np.ascontiguousarray(python), np.ascontiguousarray(mql5)
    if a.shape != b.shape or a.dtype != b.dtype:
        raise Echec(f"tableaux differents : {a.shape} {a.dtype} contre {b.shape} {b.dtype}")
    if a.dtype.kind != "f":
        d = a != b
        return {"valeurs": int(a.size), "differentes": int(d.sum()), "identique": not d.any()}
    entier = np.uint64 if a.dtype == np.float64 else np.uint32
    nan = np.isnan(a) & np.isnan(b)
    d = (a.view(entier) != b.view(entier)) & ~nan
    res = {"valeurs": int(a.size), "differentes": int(d.sum()), "identique": not bool(d.any())}
    if d.any():
        zero = d & (a == b)
        fini = d & np.isfinite(a) & np.isfinite(b) & ~zero
        res |= {"signe_du_zero": int(zero.sum()), "nan_ou_infini": int((d & ~fini & ~zero).sum()),
                "ecart_max_udp": float(_ecart_udp(a[fini], b[fini]).max()) if fini.any() else 0.0}
        if fini.any():
            p = np.flatnonzero(fini)
            with np.errstate(over="ignore"):
                e = np.abs(a[p] - b[p])
            res |= {"ecart_max_absolu": float(e.max())}
        i = int(np.flatnonzero(d)[0])
        res["exemple"] = {"indice": i, "python": repr(float(a[i])), "mql5": repr(float(b[i]))}
    return res
