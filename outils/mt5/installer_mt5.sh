#!/bin/bash
# installer_mt5.sh — installe de zero la chaine MetaTrader 5 sous Wine, sans ecran
# et sans compte. Le script peut etre relance autant de fois qu'on veut : chaque
# etape verifie d'abord si elle est deja faite (idempotent).
#
# Usage (en root) :
#   outils/mt5/installer_mt5.sh
#
# Variables utiles :
#   MT5_RACINE=/opt/mt5_scalpia        dossier qui recoit tout (prefixe Wine, journaux...)
#   WINE_VERSION=12.0~rc2~noble-1      version du paquet WineHQ "staging" a installer
#   MT5_FORCER=1                       refait le prefixe Wine et MetaTrader 5 meme s'ils existent
#
# Ce qui est installe :
#   1. quelques paquets systeme (xvfb, xauth, iproute2, bc, curl, gnupg) ;
#   2. Wine "staging" de WineHQ, UNIQUEMENT la partie 64 bits (paquet wine-staging-amd64)
#      + les lanceurs (bin/wine...) extraits du paquet wine-staging, dans /opt/wine-staging.
#      Pourquoi "staging" : avec Wine stable 11.0 l'installateur de MetaTrader 5 s'arrete
#      sur le message "A debugger has been found running in your system".
#      Pourquoi 64 bits seulement : l'installation officielle ajoute l'architecture i386 et
#      met a jour une centaine de paquets du systeme ; MetaTrader 5 est 100 % 64 bits ;
#   3. un prefixe Wine dedie (MT5_RACINE/prefix), regle sur "Windows 11" ;
#   4. MetaTrader 5 avec l'installateur officiel mt5setup.exe /auto (seule etape, avec les
#      telechargements, qui a besoin du reseau ; elle passe par le proxy du conteneur) ;
#   5. une copie de travail dans C:\MT5 (chemin sans espace), demarree une premiere fois
#      HORS LIGNE pour que le terminal deplie son dossier MQL5 et compile ses exemples ;
#   6. un essai : compilation de essai/EssaiMinimal.mq5 avec compiler.sh.
#
# Ce que le script ne fait JAMAIS : creer un compte, valider l'assistant d'ouverture de
# compte, saisir un identifiant ou un mot de passe. Apres l'installation, le terminal
# n'est lance que hors ligne (voir commun.sh, fonction hors_ligne).
set -u
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "${ICI}/commun.sh"

URL_MT5="https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe"
URL_CLE_WINE="https://dl.winehq.org/wine-builds/winehq.key"
TELECHARGEMENTS="${MT5_RACINE}/telechargements"
export DEBIAN_FRONTEND=noninteractive

[ "$(id -u)" = 0 ] || { erreur "ce script doit etre lance en root (il installe des paquets)"; exit 2; }
[ "$(dpkg --print-architecture)" = amd64 ] || { erreur "architecture amd64 attendue"; exit 2; }
. /etc/os-release
CODE_DISTRIB="${VERSION_CODENAME:-noble}"
: "${WINE_VERSION:=12.0~rc2~${CODE_DISTRIB}-1}"
if [ "${ID:-}" != ubuntu ] || [ "$CODE_DISTRIB" != noble ]; then
    info "attention : script valide seulement sur Ubuntu 24.04 (noble) ; ici ${PRETTY_NAME:-inconnu}"
fi

mkdir -p "$MT5_RACINE" "$MT5_JOURNAUX" "$TELECHARGEMENTS"
prendre_verrou 1800 || exit 2
JOURNAL="${MT5_JOURNAUX}/installation_$(date +%Y%m%d_%H%M%S).log"
info "journal detaille de l'installation : ${JOURNAL}"
T0=$(date +%s)

# Affichage virtuel pour les commandes Wine qui ont besoin du reseau (installation).
avec_ecran() { xvfb-run -a -s "-screen 0 1280x1024x24 -nolisten tcp" "$@" 9>&-; }

# ------------------------------------------------------------------------------
# Etape 1 : paquets systeme
# ------------------------------------------------------------------------------
etape_paquets() {
    local manquants="" p
    for p in xvfb xauth iproute2 bc curl ca-certificates gnupg python3; do
        dpkg -s "$p" >/dev/null 2>&1 || manquants="$manquants $p"
    done
    if [ -z "$manquants" ]; then info "1/6 paquets systeme : deja presents"; return 0; fi
    info "1/6 paquets systeme : installation de${manquants}"
    timeout 600 apt-get -o DPkg::Lock::Timeout=300 update >> "$JOURNAL" 2>&1
    # shellcheck disable=SC2086
    timeout 900 apt-get -y -o DPkg::Lock::Timeout=300 install --no-install-recommends $manquants >> "$JOURNAL" 2>&1 \
        || { erreur "apt-get install a echoue (voir ${JOURNAL})"; return 1; }
}

# ------------------------------------------------------------------------------
# Etape 2 : Wine staging 64 bits de WineHQ
# ------------------------------------------------------------------------------
etape_wine() {
    if [ -x "${WINE_DOSSIER}/bin/wine" ] && [ -x "${WINE_DOSSIER}/bin/wineserver" ] \
       && [ -f "${WINE_DOSSIER}/lib/wine/x86_64-unix/ntdll.so" ]; then
        info "2/6 Wine : deja installe ($("${WINE_DOSSIER}/bin/wine" --version 2>/dev/null))"
        return 0
    fi
    info "2/6 Wine : installation de wine-staging-amd64 ${WINE_VERSION} (depot WineHQ)"
    mkdir -pm755 /etc/apt/keyrings
    if [ ! -s /etc/apt/keyrings/winehq-archive.key ]; then
        curl -fsS -m 120 "$URL_CLE_WINE" | gpg --dearmor --yes -o /etc/apt/keyrings/winehq-archive.key \
            || { erreur "telechargement de la cle WineHQ impossible"; return 1; }
    fi
    # Depot WineHQ limite a amd64 : on n'ajoute PAS l'architecture i386 au systeme.
    cat > "/etc/apt/sources.list.d/winehq-${CODE_DISTRIB}.sources" <<FIN
Types: deb
URIs: https://dl.winehq.org/wine-builds/ubuntu
Suites: ${CODE_DISTRIB}
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/winehq-archive.key
FIN
    timeout 600 apt-get -o DPkg::Lock::Timeout=300 update >> "$JOURNAL" 2>&1
    local version="$WINE_VERSION"
    if ! apt-cache madison wine-staging-amd64 2>/dev/null | awk '{print $3}' | grep -qxF "$version"; then
        version="$(apt-cache policy wine-staging-amd64 | awk '/Candidate:/ {print $2}')"
        info "attention : version ${WINE_VERSION} absente du depot, on prend ${version} (non validee)"
    fi
    [ -n "$version" ] && [ "$version" != "(none)" ] || { erreur "paquet wine-staging-amd64 introuvable"; return 1; }
    timeout 1800 apt-get -y -o DPkg::Lock::Timeout=300 install --no-install-recommends \
        "wine-staging-amd64=${version}" >> "$JOURNAL" 2>&1 \
        || { erreur "installation de wine-staging-amd64 impossible (voir ${JOURNAL})"; return 1; }
    apt-mark hold wine-staging-amd64 >> "$JOURNAL" 2>&1   # pas de mise a jour surprise
    # Le paquet "wine-staging" contient les lanceurs (bin/wine, bin/wineserver...) mais il
    # exige wine-staging-i386 : on ne l'installe pas, on en extrait seulement les fichiers.
    local tmp; tmp="$(mktemp -d)"
    ( cd "$tmp" && timeout 600 apt-get download "wine-staging=${version}" >> "$JOURNAL" 2>&1 \
        && dpkg-deb -x wine-staging_*.deb extrait && cp -a extrait/opt/wine-staging/. "${WINE_DOSSIER}/" ) \
        || { rm -rf "$tmp"; erreur "extraction du paquet wine-staging impossible (voir ${JOURNAL})"; return 1; }
    rm -rf "$tmp"
    "${WINE_DOSSIER}/bin/wine" --version >/dev/null 2>&1 || { erreur "wine ne demarre pas"; return 1; }
    info "    Wine installe : $("${WINE_DOSSIER}/bin/wine" --version)"
}

# ------------------------------------------------------------------------------
# Etape 3 : prefixe Wine dedie, regle sur Windows 11
# ------------------------------------------------------------------------------
etape_prefixe() {
    if [ "${MT5_FORCER:-0}" = 1 ] && [ -d "$WINEPREFIX" ]; then
        info "3/6 MT5_FORCER=1 : suppression de l'ancien prefixe ${WINEPREFIX}"
        arreter_wine; rm -rf "$WINEPREFIX"
    fi
    if [ -f "${WINEPREFIX}/system.reg" ]; then info "3/6 prefixe Wine : deja cree"; return 0; fi
    info "3/6 prefixe Wine : creation dans ${WINEPREFIX}"
    # Le message "failed to start ...syswow64\rundll32.exe" est normal : pas de partie 32 bits.
    avec_ecran bash -c 'timeout 300 wineboot --init; timeout 120 wineserver -w' >> "$JOURNAL" 2>&1
    avec_ecran bash -c 'timeout 120 wine winecfg -v win11; timeout 60 wineserver -w' >> "$JOURNAL" 2>&1
    [ -f "${WINEPREFIX}/system.reg" ] || { erreur "le prefixe Wine n'a pas ete cree (voir ${JOURNAL})"; return 1; }
}

# ------------------------------------------------------------------------------
# Etape 4 : MetaTrader 5 (installateur officiel, avec reseau)
# ------------------------------------------------------------------------------
etape_mt5() {
    if [ -f "${MT5_INSTALLE}/terminal64.exe" ] && [ -f "${MT5_INSTALLE}/MetaEditor64.exe" ] \
       && [ -f "${MT5_INSTALLE}/metatester64.exe" ]; then
        info "4/6 MetaTrader 5 : deja installe"
        return 0
    fi
    info "4/6 MetaTrader 5 : telechargement de mt5setup.exe"
    local setup="${TELECHARGEMENTS}/mt5setup.exe"
    if [ ! -s "$setup" ]; then
        curl -fsS --retry 2 -m 900 -o "${setup}.partiel" "$URL_MT5" && mv "${setup}.partiel" "$setup" \
            || { erreur "telechargement impossible : ${URL_MT5}"; return 1; }
    fi
    [ "$(head -c 2 "$setup")" = "MZ" ] || { erreur "mt5setup.exe n'est pas un programme Windows"; rm -f "$setup"; return 1; }
    info "    mt5setup.exe : $(stat -c %s "$setup") octets, sha256 $(sha256sum "$setup" | cut -c1-16)..."
    info "    installation silencieuse (mt5setup.exe /auto), environ 1 minute"
    arreter_wine
    # Wine (wininet) lit le proxy dans la variable http_proxy en minuscules.
    local proxy="${HTTPS_PROXY:-${https_proxy:-}}"
    ( cd "$TELECHARGEMENTS" && [ -n "$proxy" ] && export http_proxy="$proxy"
      avec_ecran bash -c 'timeout 1200 wine mt5setup.exe /auto; timeout 60 wineserver -w || wineserver -k' ) >> "$JOURNAL" 2>&1
    arreter_wine
    if [ ! -f "${MT5_INSTALLE}/terminal64.exe" ] || [ ! -f "${MT5_INSTALLE}/MetaEditor64.exe" ]; then
        erreur "MetaTrader 5 n'a pas ete installe (voir ${JOURNAL})"
        return 1
    fi
    # Garde-fou : l'installation ne doit avoir cree aucun compte.
    if [ -f "${MT5_INSTALLE}/Config/accounts.dat" ]; then
        erreur "un fichier de comptes existe (${MT5_INSTALLE}/Config/accounts.dat) : arret"
        return 1
    fi
}

# ------------------------------------------------------------------------------
# Etape 5 : copie de travail C:\MT5 + premier demarrage hors ligne
# ------------------------------------------------------------------------------
etape_copie_travail() {
    if [ -f "${MT5_DOSSIER}/terminal64.exe" ] && [ -f "${MT5_DOSSIER}/MQL5/Include/Trade/Trade.mqh" ]; then
        info "5/6 copie de travail C:\\MT5 : deja prete"
        return 0
    fi
    info "5/6 copie de travail : ${MT5_DOSSIER}"
    arreter_wine
    rm -rf "$MT5_DOSSIER"
    cp -a "$MT5_INSTALLE" "$MT5_DOSSIER" || { erreur "copie impossible"; return 1; }
    info "    premier demarrage HORS LIGNE (le terminal deplie MQL5 puis MetaEditor compile les exemples, 2 a 4 minutes)"
    # On laisse le terminal tourner jusqu'a ce que le dossier MQL5 soit deplie, puis on
    # l'arrete ; MetaEditor (lance par le terminal) finit seul la compilation des exemples
    # et hors_ligne attend sa fin (MT5_ATTENTE_FIN).
    ( cd "$MT5_DOSSIER" && export MT5_ATTENTE_FIN=900 && hors_ligne 300 bash -c '
        wine "C:\\MT5\\terminal64.exe" /portable & pid=$!
        for i in $(seq 1 180); do
            [ -f MQL5/Include/Trade/Trade.mqh ] && break
            sleep 1
        done
        sleep 20
        kill "$pid" 2>/dev/null
        wait "$pid" 2>/dev/null
        exit 0' ) >> "$JOURNAL" 2>&1
    arreter_wine
    if [ ! -f "${MT5_DOSSIER}/MQL5/Include/Trade/Trade.mqh" ]; then
        erreur "le terminal n'a pas deplie son dossier MQL5 (voir ${JOURNAL})"
        return 1
    fi
    if [ -f "${MT5_DOSSIER}/Config/accounts.dat" ]; then
        erreur "un fichier de comptes existe dans la copie de travail : arret"
        return 1
    fi
    mkdir -p "${MT5_DOSSIER}/scalpia/rapports" "${MT5_COMMUN}/scalpia"
    info "    $(find "${MT5_DOSSIER}/MQL5" -name '*.ex5' | wc -l) programmes d'exemple compiles, $(find "${MT5_DOSSIER}/MQL5" -name '*.mqh' | wc -l) fichiers .mqh"
}

# ------------------------------------------------------------------------------
# Etape 6 : essai de compilation
# ------------------------------------------------------------------------------
etape_essai() {
    info "6/6 essai : compilation de essai/EssaiMinimal.mq5"
    if "${ICI}/compiler.sh" "${ICI}/essai/EssaiMinimal.mq5" >> "$JOURNAL" 2>&1; then
        info "    $(grep -E '^Result:' "$JOURNAL" | tail -1)"
    else
        erreur "la compilation d'essai a echoue (voir ${JOURNAL})"
        return 1
    fi
}

etape_paquets && etape_wine && etape_prefixe && etape_mt5 && etape_copie_travail && etape_essai
code=$?
arreter_wine
if [ "$code" != 0 ]; then
    erreur "installation incomplete apres $(( $(date +%s) - T0 )) s ; journal : ${JOURNAL}"
    exit 1
fi

# --- resume --------------------------------------------------------------------
# numero de version lu dans les ressources de terminal64.exe (texte UTF-16 "FileVersion")
build="$(python3 -I -c '
import re, sys
donnees = open(sys.argv[1], "rb").read()
m = re.search("FileVersion".encode("utf-16le") + b"(?:\\x00\\x00)+((?:[0-9.]\\x00)+)", donnees)
print(m.group(1).decode("utf-16le") if m else "")' "${MT5_DOSSIER}/terminal64.exe" 2>/dev/null)"
info "installation prete en $(( $(date +%s) - T0 )) s"
info "  Wine        : $("${WINE_DOSSIER}/bin/wine" --version) (${WINE_DOSSIER})"
info "  MetaTrader 5: version ${build:-inconnue} (${MT5_DOSSIER})"
info "  prefixe     : ${WINEPREFIX}"
info "  journaux    : ${MT5_JOURNAUX}"
info "  compiler    : ${ICI}/compiler.sh <fichier.mq5>"
info "  importer    : ${ICI}/importer_ticks.sh <ticks.csv> <SYMBOLE>"
info "  tester      : ${ICI}/tester.sh --expert <fichier.mq5> --modele 3 ..."
exit 0
