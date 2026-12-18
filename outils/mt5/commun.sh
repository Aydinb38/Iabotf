#!/bin/bash
# commun.sh — reglages et fonctions partages par les scripts de outils/mt5.
# Ce fichier se "source" (. commun.sh) : il ne fait rien tout seul.
#
# Principes :
#   - tout tourne dans un prefixe Wine dedie (rien dans ~/.wine) ;
#   - MetaTrader 5 est toujours lance en mode portable (/portable) depuis C:\MT5,
#     un chemin SANS espace (un espace dans le chemin casse l'option /compile) ;
#   - MetaTrader 5 et MetaEditor sont toujours lances HORS LIGNE : dans un espace
#     reseau vide (unshare -n) ou seule la boucle locale 127.0.0.1 existe. Ils ne
#     peuvent donc joindre aucun serveur, ni ouvrir de compte, ni se mettre a jour ;
#   - pas d'ecran : un affichage virtuel Xvfb est cree pour chaque lancement ;
#   - chaque lancement a un delai maximal (timeout) et un verrou evite que deux
#     scripts utilisent le meme terminal en meme temps.

# --- emplacements (modifiables par variables d'environnement) -----------------
: "${MT5_RACINE:=/opt/mt5_scalpia}"            # tout ce qui concerne MT5 vit ici
: "${WINE_DOSSIER:=/opt/wine-staging}"         # ou le paquet WineHQ "staging" s'installe
export MT5_RACINE WINE_DOSSIER
export WINEPREFIX="${MT5_RACINE}/prefix"       # prefixe Wine dedie
export WINEARCH=win64
export WINEDEBUG="${WINEDEBUG:--all}"          # Wine silencieux (mettre WINEDEBUG=err+all pour deboguer)
export WINEDLLOVERRIDES="mscoree=;mshtml="     # pas de fenetre "installer Mono/Gecko"
case ":${PATH}:" in *":${WINE_DOSSIER}/bin:"*) ;; *) export PATH="${WINE_DOSSIER}/bin:${PATH}" ;; esac

MT5_INSTALLE="${WINEPREFIX}/drive_c/Program Files/MetaTrader 5"   # la ou mt5setup.exe installe
MT5_DOSSIER="${WINEPREFIX}/drive_c/MT5"          # copie de travail, chemin sans espace
MT5_WIN='C:\MT5'                                 # le meme dossier vu par Windows
MT5_COMMUN="${WINEPREFIX}/drive_c/users/$(id -un)/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
                                                 # dossier "Common\Files" partage entre terminal et agents de test
MT5_JOURNAUX="${MT5_RACINE}/journaux"            # journaux de nos scripts
MT5_RAPPORTS="${MT5_RACINE}/rapports"            # resultats des tests (un sous-dossier par test)
MT5_VERROU="${MT5_RACINE}/verrou"

# --- petites fonctions ---------------------------------------------------------
info()   { printf '[mt5] %s\n' "$*"; }
erreur() { printf '[mt5] ERREUR : %s\n' "$*" >&2; }

# Convertit un journal MetaTrader (UTF-16 avec BOM) en UTF-8 sans retour chariot.
# Si le fichier est deja en UTF-8/ASCII il est rendu tel quel.
journal_utf8() {
    local f="$1"
    [ -f "$f" ] || return 1
    if [ "$(head -c 2 "$f" | od -An -tx1 | tr -d ' \n')" = "fffe" ]; then
        iconv -f UTF-16LE -t UTF-8 "$f" | sed '1s/^\xEF\xBB\xBF//' | tr -d '\r'
    else
        tr -d '\r' < "$f"
    fi
}

# Les journaux du terminal grossissent au fil des lancements. Pour ne montrer que
# les lignes ecrites par UN lancement :
#   marquer_journaux <fichier_etat> <dossier>...   (avant) note la taille de chaque *.log
#   nouveautes_journal <fichier_etat> <dossier>    (apres) affiche en UTF-8 ce qui a ete ajoute
marquer_journaux() {
    local etat="$1" d f; shift
    : > "$etat"
    for d in "$@"; do
        [ -d "$d" ] || continue
        for f in "$d"/*.log; do
            [ -f "$f" ] && printf '%s\t%s\n' "$(stat -c %s "$f")" "$f" >> "$etat"
        done
    done
}
nouveautes_journal() {
    local etat="$1" d="$2" f avant
    [ -d "$d" ] || return 0
    for f in "$d"/*.log; do
        [ -f "$f" ] || continue
        case "$(basename "$f")" in metaeditor.log) continue ;; esac
        avant="$(awk -F'\t' -v f="$f" '$2==f {print $1}' "$etat" 2>/dev/null | tail -1)"
        avant="${avant:-0}"
        [ "$(stat -c %s "$f")" -gt "$avant" ] || continue
        # les journaux sont en UTF-16LE : 2 octets par caractere, on coupe sur un octet pair
        tail -c "+$((avant + 1))" "$f" | iconv -f UTF-16LE -t UTF-8 2>/dev/null \
            | sed '1s/^\xEF\xBB\xBF//' | tr -d '\r'
    done
}

# Verifie que l'installation est la ; sinon dit quoi lancer.
verifier_installation() {
    local manque=0 f
    for f in "${WINE_DOSSIER}/bin/wine" "${MT5_DOSSIER}/terminal64.exe" \
             "${MT5_DOSSIER}/MetaEditor64.exe" "${MT5_DOSSIER}/metatester64.exe" \
             "${MT5_DOSSIER}/MQL5/Include/Trade/Trade.mqh"; do
        if [ ! -e "$f" ]; then erreur "fichier absent : $f"; manque=1; fi
    done
    if [ "$manque" = 1 ]; then
        erreur "installation incomplete : lancez d'abord outils/mt5/installer_mt5.sh"
        return 1
    fi
    for f in unshare ip xvfb-run iconv flock timeout bc; do
        command -v "$f" >/dev/null 2>&1 || { erreur "commande absente : $f (relancez installer_mt5.sh)"; return 1; }
    done
    return 0
}

# Prend le verrou (attend au plus $1 secondes). A appeler une fois par script.
# Un script qui tient deja le verrou peut en appeler un autre (compiler.sh depuis
# tester.sh par exemple) : la variable MT5_VERROU_TENU evite qu'il s'attende lui-meme.
prendre_verrou() {
    local attente="${1:-1800}"
    mkdir -p "${MT5_RACINE}" "${MT5_JOURNAUX}"
    [ -n "${MT5_VERROU_TENU:-}" ] && return 0
    exec 9>"${MT5_VERROU}"
    if ! flock -w "$attente" 9; then
        erreur "un autre script MT5 tourne encore apres ${attente} s d'attente"
        return 1
    fi
    export MT5_VERROU_TENU="$$"
}

# Arrete tout ce qui tourne encore dans NOTRE prefixe Wine (et rien d'autre :
# "wineserver -k" ne touche que le serveur du prefixe WINEPREFIX courant).
arreter_wine() {
    wineserver -k >/dev/null 2>&1 9>&- || true
    timeout 15 wineserver -w >/dev/null 2>&1 9>&- || true
}

# Lance une commande Wine SANS reseau et SANS ecran, avec un delai maximal.
#   hors_ligne <delai_en_secondes> <commande> [arguments...]
# Rend le code de retour de la commande (124 = delai depasse).
# MT5_ATTENTE_FIN (60 s par defaut) : temps laisse aux processus Wine restants
# (agents de test, MetaEditor lance par le terminal) pour finir apres la commande.
hors_ligne() {
    local delai="$1"; shift
    local code=0
    # unshare -n  : nouvel espace reseau, vide ; on n'y allume que la boucle locale
    #               (le terminal et ses agents de test se parlent sur 127.0.0.1).
    # xvfb-run    : affichage virtuel 1280x1024, numero choisi automatiquement.
    # wineserver -w : on attend la fin de tous les processus Wine avant de couper l'ecran.
    # 9>&-        : les processus Wine n'heritent pas du verrou.
    unshare -n -- bash -c '
        ip link set lo up || exit 97
        delai="$1"; shift
        exec xvfb-run -a -s "-screen 0 1280x1024x24 -nolisten tcp" bash -c "
            timeout --kill-after=15 \"\$0\" \"\$@\"; c=\$?
            timeout \"\${MT5_ATTENTE_FIN:-60}\" wineserver -w >/dev/null 2>&1 || wineserver -k >/dev/null 2>&1
            exit \$c" "$delai" "$@"
    ' hors_ligne "$delai" "$@" 9>&- || code=$?
    if [ "$code" = 97 ]; then erreur "impossible de creer l'espace reseau isole (unshare/ip)"; fi
    return "$code"
}

# Lance le terminal MetaTrader 5 hors ligne avec un fichier de configuration.
#   lancer_terminal <delai_en_secondes> <config.ini vu par Windows, ex. C:\MT5\scalpia\x.ini>
# Le terminal se ferme tout seul si le fichier contient ShutdownTerminal=1.
# Rend le code de retour du terminal (0 = test ou script termine ; 124 = delai depasse).
lancer_terminal() {
    local delai="$1" config="$2" code=0
    # Quand le terminal se ferme, des agents de test (metatester64.exe) restent en
    # attente plusieurs minutes : inutile de les attendre, 5 secondes suffisent.
    ( cd "$MT5_DOSSIER" && export MT5_ATTENTE_FIN="${MT5_ATTENTE_TERMINAL:-5}" && hors_ligne "$delai" \
        wine "${MT5_WIN}\\terminal64.exe" /portable "/config:${config}" ) >/dev/null 2>&1 || code=$?
    return "$code"
}

# Ecrit un fichier texte au format Windows (fins de ligne CR LF) a partir de l'entree standard.
ecrire_dos() { sed 's/\r$//; s/$/\r/' > "$1"; }
