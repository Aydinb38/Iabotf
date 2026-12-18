#!/usr/bin/env python3
"""exness_vers_ticks.py — convertit un fichier de ticks Exness en CSV pour importer_ticks.sh.

Usage :
    python3 outils/mt5/essai/exness_vers_ticks.py <Exness_SYMBOLE_AAAA_MM.zip | fichier.csv> <sortie.csv>

Entree (une ligne par tick, temps UTC) :
    "Exness","Symbol","Timestamp","Bid","Ask"
    "exness","USTEC","2019-08-04 22:00:03.442Z",7687.46,7690.37
Sortie :
    temps_ms,bid,ask
    1564956003442,7687.46,7690.37

Les lignes mal formees, les prix <= 0, les ask < bid et les ticks dont le temps recule
sont ecartes et comptes (MetaTrader 5 exige des ticks dans l'ordre du temps).
"""
import calendar
import io
import sys
import time
import zipfile


def ouvrir(chemin):
    """Rend un flux texte sur le CSV (premier fichier .csv de l'archive si c'est un zip)."""
    if chemin.lower().endswith(".zip"):
        archive = zipfile.ZipFile(chemin)
        noms = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if not noms:
            raise SystemExit("aucun fichier .csv dans l'archive")
        return io.TextIOWrapper(archive.open(noms[0]), encoding="utf-8", errors="replace", newline="")
    return open(chemin, encoding="utf-8", errors="replace", newline="")


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    debut = time.time()
    lus = ecrits = rejetes = hors_ordre = 0
    dernier = 0
    cache_minute = {}            # "2019-08-04 22:00" -> millisecondes depuis 1970
    with ouvrir(sys.argv[1]) as entree, open(sys.argv[2], "w", encoding="ascii", newline="\n") as sortie:
        sortie.write("temps_ms,bid,ask\n")
        tampon = []
        for ligne in entree:
            champs = ligne.rstrip("\r\n").split(",")
            if len(champs) != 5:
                continue
            horodatage = champs[2].strip('"')
            if len(horodatage) < 19 or not horodatage[0].isdigit():
                continue                                  # en-tete
            lus += 1
            try:
                minute = horodatage[:16]
                base = cache_minute.get(minute)
                if base is None:
                    base = calendar.timegm(time.strptime(minute, "%Y-%m-%d %H:%M")) * 1000
                    cache_minute[minute] = base
                reste = horodatage[17:].rstrip("Z")       # "03.442" ou "03"
                ms = base + int(round(float(reste) * 1000))
                bid = float(champs[3])
                ask = float(champs[4])
            except ValueError:
                rejetes += 1
                continue
            if bid <= 0 or ask < bid:
                rejetes += 1
                continue
            if ms < dernier:
                hors_ordre += 1
                continue
            dernier = ms
            tampon.append(f"{ms},{champs[3]},{champs[4]}\n")
            ecrits += 1
            if len(tampon) >= 200000:
                sortie.writelines(tampon)
                tampon.clear()
        sortie.writelines(tampon)
    print(f"ticks lus={lus} ecrits={ecrits} rejetes={rejetes} hors_ordre={hors_ordre} "
          f"duree={time.time() - debut:.1f}s sortie={sys.argv[2]}")
    return 0 if ecrits > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
