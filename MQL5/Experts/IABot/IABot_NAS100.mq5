//+------------------------------------------------------------------+
//|                                                 IABot_NAS100.mq5 |
//|      Robot intrajournalier du Nasdaq 100 (CFD USTEC/NAS100/US100) |
//|                                                                  |
//|  Idée (mesurée sur 2011-2026, voir docs/nas100) : quand l'indice |
//|  ouvre en écart par rapport à la veille ET que la séance part    |
//|  dans le même sens plus fort que d'habitude à cette heure-là,    |
//|  le mouvement a tendance à se prolonger jusqu'à la clôture       |
//|  (flux de couverture de fin de journée).                         |
//|                                                                  |
//|  Règle :                                                         |
//|   - « bruit » sigma(m) = moyenne, sur les N dernières séances    |
//|     complètes, de |cours(m) / ouverture 09:30 - 1| à la minute m ;|
//|   - sens du jour = sens de l'écart d'ouverture (ouverture 09:30  |
//|     contre clôture 15:59 de la dernière séance complète), s'il   |
//|     vaut au moins InpGapMin x mouvement typique d'une séance ;   |
//|   - toutes les 30 minutes de 10:00 à 15:00 (New York) : entrée   |
//|     si le cours est au-delà de ouverture x (1 +/- k x sigma) dans |
//|     le sens du jour ;                                            |
//|   - sortie quand le cours repasse le niveau suiveur (bande ou    |
//|     moyenne de séance), contrôlée toutes les 30 minutes ;        |
//|   - stop de protection chez le courtier dès l'entrée, objectif   |
//|     facultatif, tout est soldé à 15:55 : rien ne reste la nuit.  |
//|                                                                  |
//|  Ni martingale, ni grille, ni moyenne à la baisse : une seule    |
//|  position à la fois, toujours avec un stop.                      |
//|                                                                  |
//|  Peu de trades (environ un tous les deux jours) : aux horizons   |
//|  plus courts, l'avantage mesuré est inférieur à l'écart du CFD.  |
//|  Aucun gain n'est garanti : tester en démo avant tout.           |
//+------------------------------------------------------------------+
#property copyright   "IABot"
#property version     "1.00"
#property description "Nasdaq 100 intrajournalier : momentum de séance confirmé par l'écart d'ouverture."
#property description "Contrôles toutes les 30 min de 10:00 à 15:00 (New York), stop systématique, sortie à 15:55."
#property description "Une position à la fois, risque fixe par trade. Aucune garantie de gain : démo d'abord."

enum ENUM_NAS_CLOCK
  {
   CLOCK_AUTO = 0,        // Automatique (mesure en réel ; New York + N h en test)
   CLOCK_NY_PLUS = 1,     // Serveur = New York + N heures toute l'année
   CLOCK_GMT_FIXED = 2,   // Serveur = GMT + N heures, sans heure d'été
   CLOCK_GMT_EU_DST = 3   // Serveur = GMT + N heures, heure d'été européenne
  };

enum ENUM_NAS_SIDE
  {
   SIDE_BOTH = 0,         // Achats et ventes
   SIDE_LONG_ONLY = 1,    // Achats seulement
   SIDE_SHORT_ONLY = 2    // Ventes seulement
  };

enum ENUM_NAS_RISK
  {
   RISK_PCT_EQUITY = 0,   // % des capitaux (equity)
   RISK_PCT_BALANCE = 1,  // % du solde
   RISK_FIXED_LOT = 2     // Lot fixe
  };

input group "=== Général ==="
input ulong           InpMagic            = 20261215;        // Numéro magique
input string          InpTradeComment     = "IABot NAS100";  // Commentaire des ordres

input group "=== Stratégie ==="
input double          InpBandK            = 1.2;             // Largeur de la bande de bruit (k)
input int             InpNoiseDays        = 60;              // Mémoire du bruit (séances complètes)
input double          InpGapMin           = 0.1;             // Écart d'ouverture minimal (x mouvement typique)
input double          InpStopMult         = 0.5;             // Stop (x mouvement typique d'une séance)
input double          InpTargetMult       = 1.0;             // Objectif (x mouvement typique, 0 = aucun)
input int             InpMaxTradesPerDay  = 2;               // Trades par jour au plus
input ENUM_NAS_SIDE   InpSideMode         = SIDE_BOTH;       // Sens autorisés
input int             InpCheckMinutes     = 30;              // Pas des contrôles (minutes)
input int             InpFirstEntryMin    = 30;              // Première entrée (minutes après 09:30)
input int             InpLastEntryMin     = 330;             // Dernière entrée (minutes après 09:30)
input int             InpExitMin          = 385;             // Sortie horaire (minutes après 09:30)
input int             InpAnticipationSec  = 5;               // Décision anticipée (secondes avant l'heure pile)

input group "=== Gestion du risque ==="
input ENUM_NAS_RISK   InpRiskMode         = RISK_PCT_EQUITY; // Mode de calcul du volume
input double          InpRiskPercent      = 0.5;             // Risque par trade (% du capital)
input double          InpFixedLot         = 0.1;             // Lot fixe (mode lot fixe)
input double          InpMaxLot           = 50.0;            // Volume maximal par trade
input double          InpMinLotMaxRiskPct = 1.0;             // Risque maximal accepté au lot minimal (%)
input double          InpCommissionPerLot = 0.0;             // Commission aller-retour par lot (devise du compte)
input double          InpMaxDailyLossPct  = 3.0;             // Perte journalière maximale (%, 0 = sans)
input double          InpMaxDrawdownPct   = 20.0;            // Drawdown maximal avant arrêt (%, 0 = sans)
input bool            InpCloseOnMaxDD     = true;            // Fermer la position si le drawdown maximal est atteint
input bool            InpResetProtection  = false;           // Réarmer le robot après un arrêt drawdown
input double          InpMaxSpreadPctStop = 8.0;             // Écart maximal (% de la distance de stop, 0 = sans)
input double          InpMaxSlipPctStop   = 4.0;             // Glissement maximal à l'entrée (% de la distance de stop)

input group "=== Horloge du serveur ==="
input ENUM_NAS_CLOCK  InpServerClock      = CLOCK_AUTO;      // Horloge du serveur
input int             InpNYOffsetHours    = 7;               // Serveur - New York (heures), mode « New York + N »
input int             InpGMTOffsetWinter  = 2;               // Décalage GMT d'hiver du serveur (modes GMT)
input string          InpSkipDates        = "";              // Jours sans trading (AAAA.MM.JJ;AAAA.MM.JJ)

input group "=== Affichage et tests ==="
input bool            InpShowPanel        = true;            // Afficher le panneau d'état
input bool            InpExportTrades     = false;           // Testeur : exporter les trades (CSV, dossier commun)
input bool            InpExecJournal      = true;            // Journal d'exécution : écart, glissement, délai (CSV)

//+------------------------------------------------------------------+
//| Constantes et état                                                |
//+------------------------------------------------------------------+
#define NAS_OPEN_SEC   34200      // 09:30 en secondes depuis minuit (New York)
#define NAS_BARS       390        // bougies M1 d'une séance complète (09:30 -> 15:59)
#define NAS_FULL_MIN   380        // séance « complète » : au moins 380 bougies M1 cotées
#define EX_ENTRY       0          // journal d'exécution : entrée au marché
#define EX_EXIT        1          // sortie au marché décidée par le robot
#define EX_STOP        2          // stop exécuté par le courtier
#define EX_TARGET      3          // objectif exécuté par le courtier
#define EX_OTHER       4          // autre clôture (manuelle, appel de marge...)
#define EX_KINDS       5

bool                    g_isTester      = false;
ENUM_ORDER_TYPE_FILLING g_filling       = ORDER_FILLING_FOK;
string                  g_gvPrefix      = "";
ENUM_NAS_CLOCK          g_clock         = CLOCK_NY_PLUS;
int                     g_autoOffset    = 25200;   // serveur - New York mesuré (secondes), mode automatique
datetime                g_autoLastCheck = 0;

double   g_sig[];                 // bruit sigma(m), m = 0..389
double   g_sum[];                 // tampon de calcul
double   g_closes[];              // tampon : clôtures d'une séance passée
datetime g_skip[];                // jours exclus par l'utilisateur (date New York)

datetime g_day           = 0;     // jour de bourse en cours (minuit, heure de New York)
datetime g_openSrv       = 0;     // 09:30 New York du jour, en heure serveur
int      g_kind          = 1;     // 0 séance normale, 1 fermé, 2 clôture anticipée, 3 jour exclu
bool     g_ready         = false; // table de bruit et ouverture du jour disponibles
int      g_side          = 0;     // sens autorisé du jour (+1 achat, -1 vente, 0 aucun)
double   g_open          = 0.0;   // ouverture 09:30
double   g_prevClose     = 0.0;   // clôture 15:59 de la dernière séance complète
double   g_dayMove       = 0.0;   // mouvement typique ouverture -> clôture (fraction du prix)
double   g_gapRatio      = 0.0;   // écart d'ouverture / mouvement typique
double   g_slDist        = 0.0;   // distance du stop (prix)
double   g_tpDist        = 0.0;   // distance de l'objectif (prix, 0 = aucun)
int      g_lastCheck     = 0;     // dernier contrôle traité (minutes après 09:30)
int      g_tradesToday   = 0;
datetime g_lastPrepTry   = 0;
datetime g_lastCloseTry  = 0;
bool     g_closePending  = false; // une clôture a échoué : nouvel essai à chaque battement
string   g_closeWhy      = "";
string   g_lastWhy       = "";    // dernier motif de signal ignoré déjà écrit au journal
datetime g_lastWhyDay    = 0;
datetime g_lastHistReq   = 0;     // dernière demande d'historique M1 au courtier
datetime g_histWarnDay   = 0;     // jour du dernier avertissement « historique insuffisant »
int      g_histFound     = 0;     // séances complètes trouvées au dernier calcul du bruit
string   g_dayNote       = "";
string   g_status        = "Initialisation";
double   g_lastUpper     = 0.0;
double   g_lastLower     = 0.0;
double   g_lastAvg       = 0.0;

double   g_peakEquity    = 0.0;
double   g_peakSaved     = 0.0;
bool     g_peakReady     = false;
bool     g_ddHalt        = false;
bool     g_dailyHalt     = false;
double   g_dayStartEquity = 0.0;
double   g_lastFundsSeen = -1.0;  // solde + crédit au dernier contrôle des mouvements de fonds
double   g_lastDealSeen  = -1.0;  // ticket de la dernière transaction connue à ce contrôle
bool     g_fundsPending  = false; // variation du solde pas encore expliquée par l'historique
datetime g_fundsPendingSince = 0;
datetime g_ddSince       = 0;     // drawdown maximal constaté depuis (confirmation avant arrêt)
datetime g_dailySince    = 0;     // perte journalière maximale constatée depuis
datetime g_lastPanel     = 0;

// journal d'exécution : ce que le courtier fait réellement des ordres (à comparer aux hypothèses du backtest)
int      g_exN[EX_KINDS];         // nombre de mesures par type d'événement
double   g_exSlipSum[EX_KINDS];   // somme des glissements défavorables (en prix, soit en points d'indice)
double   g_exSlipMax[EX_KINDS];   // pire glissement relevé
int      g_exSpreadN     = 0;     // écarts achat/vente relevés aux contrôles
double   g_exSpreadSum   = 0.0;
double   g_exSpreadMax   = 0.0;
int      g_exDelayN      = 0;     // délais d'exécution relevés (millisecondes)
double   g_exDelaySum    = 0.0;
int      g_lastAttempts  = 0;     // nombre d'envois de la dernière requête
bool     g_exFileWarned  = false;
bool     g_contractShown = false; // caractéristiques du contrat affichées une fois au démarrage
ulong    g_trkTicket     = 0;     // position suivie : si le courtier la ferme (stop, objectif), on mesure le glissement
long     g_trkPosId      = 0;
int      g_trkDir        = 0;
double   g_trkSL         = 0.0;
double   g_trkTP         = 0.0;
datetime g_trkLostAt     = 0;     // position disparue : transaction de clôture attendue dans l'historique depuis

//+------------------------------------------------------------------+
//| Outils : symbole, prix, volumes                                   |
//+------------------------------------------------------------------+
double SymPoint()
  {
   return SymbolInfoDouble(_Symbol, SYMBOL_POINT);
  }

int SymDigits()
  {
   return (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
  }

double TickSize()
  {
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0.0)
      ts = SymPoint();
   return ts;
  }

double NormalizePrice(const double price)
  {
   double ts = TickSize();
   if(ts <= 0.0)
      return NormalizeDouble(price, SymDigits());
   return NormalizeDouble(MathRound(price / ts) * ts, SymDigits());
  }

int VolumeDigits()
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0)
      return 2;
   int d = (int)MathCeil(-MathLog10(step) - 1e-9);
   if(d < 0)
      d = 0;
   if(d > 8)
      d = 8;
   return d;
  }

double NormalizeVolume(const double volume)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0.0)
      step = (vmin > 0.0 ? vmin : 0.01);
   double v = MathFloor(volume / step + 1e-7) * step;
   if(vmax > 0.0 && v > vmax)
      v = vmax;
   return NormalizeDouble(v, VolumeDigits());
  }

// distance minimale (prix) imposée par le courtier entre le prix et SL/TP
double StopsMinDistance()
  {
   long lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   return (double)(lvl + 1) * SymPoint();
  }

// déviation maximale (points) acceptée à l'entrée : une fraction de la distance de stop, quelle que soit
// l'échelle de prix du courtier
ulong EntryDeviation()
  {
   double pt = SymPoint();
   if(pt <= 0.0 || g_slDist <= 0.0)
      return 0;
   return (ulong)MathRound(g_slDist * MathMax(InpMaxSlipPctStop, 0.0) / 100.0 / pt);
  }

// déviation (points) acceptée à la sortie : large (0,5 % du prix), une sortie doit passer
ulong ExitDeviation(const double price)
  {
   double pt = SymPoint();
   if(pt <= 0.0 || price <= 0.0)
      return 1000;
   return (ulong)MathRound(price * 0.005 / pt);
  }

string FmtMoney(const double v)
  {
   return DoubleToString(v, 2) + " " + AccountInfoString(ACCOUNT_CURRENCY);
  }

//+------------------------------------------------------------------+
//| Outils : dates                                                    |
//+------------------------------------------------------------------+
datetime DayStart(const datetime t)
  {
   return t - (t % 86400);
  }

datetime MakeDate(const int year, const int month, const int day)
  {
   MqlDateTime dt;
   dt.year = year;
   dt.mon = month;
   dt.day = day;
   dt.hour = 0;
   dt.min = 0;
   dt.sec = 0;
   dt.day_of_week = 0;
   dt.day_of_year = 0;
   return StructToTime(dt);
  }

// jour de la semaine : 0 = dimanche ... 6 = samedi
int DowOf(const datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   return dt.day_of_week;
  }

int YearOf(const datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   return dt.year;
  }

// n-ième jour de semaine `dow` du mois (n = 1..5)
datetime NthWeekday(const int year, const int month, const int dow, const int n)
  {
   datetime first = MakeDate(year, month, 1);
   int shift = (dow - DowOf(first) + 7) % 7;
   return first + (datetime)((shift + 7 * (n - 1)) * 86400);
  }

// dernier jour de semaine `dow` du mois
datetime LastWeekday(const int year, const int month, const int dow)
  {
   int y2 = (month == 12) ? year + 1 : year;
   int m2 = (month == 12) ? 1 : month + 1;
   datetime last = MakeDate(y2, m2, 1) - 86400;
   int back = (DowOf(last) - dow + 7) % 7;
   return last - (datetime)(back * 86400);
  }

// dimanche de Pâques (algorithme de Meeus / Butcher)
datetime EasterSunday(const int y)
  {
   int a = y % 19;
   int b = y / 100;
   int c = y % 100;
   int d = b / 4;
   int e = b % 4;
   int f = (b + 8) / 25;
   int g = (b - f + 1) / 3;
   int h = (19 * a + b - d - g + 15) % 30;
   int i = c / 4;
   int k = c % 4;
   int l = (32 + 2 * e + 2 * i - h - k) % 7;
   int m = (a + 11 * h + 22 * l) / 451;
   int month = (h + l - 7 * m + 114) / 31;
   int day = ((h + l - 7 * m + 114) % 31) + 1;
   return MakeDate(y, month, day);
  }

// férié tombant un samedi : fermé le vendredi ; un dimanche : fermé le lundi
datetime ObservedDate(const datetime d)
  {
   int dow = DowOf(d);
   if(dow == 6)
      return d - 86400;
   if(dow == 0)
      return d + 86400;
   return d;
  }

// jour de fermeture programmé de la Bourse de New York (date à minuit)
bool IsUSHoliday(const datetime day)
  {
   int y = YearOf(day);
   datetime ny = MakeDate(y, 1, 1);
   int nyDow = DowOf(ny);
   if(nyDow == 0)
     {
      if(day == ny + 86400)
         return true;
     }
   else
      if(nyDow != 6 && day == ny)
         return true;                               // un 1er janvier samedi n'est pas reporté
   if(day == NthWeekday(y, 1, 1, 3))
      return true;                                  // Martin Luther King
   if(day == NthWeekday(y, 2, 1, 3))
      return true;                                  // Presidents' Day
   if(day == EasterSunday(y) - 2 * 86400)
      return true;                                  // Vendredi saint
   if(day == LastWeekday(y, 5, 1))
      return true;                                  // Memorial Day
   if(y >= 2022 && day == ObservedDate(MakeDate(y, 6, 19)))
      return true;                                  // Juneteenth
   if(day == ObservedDate(MakeDate(y, 7, 4)))
      return true;                                  // Independence Day
   if(day == NthWeekday(y, 9, 1, 1))
      return true;                                  // Labor Day
   if(day == NthWeekday(y, 11, 4, 4))
      return true;                                  // Thanksgiving
   if(day == ObservedDate(MakeDate(y, 12, 25)))
      return true;                                  // Noël
   return false;
  }

// clôture anticipée à 13:00 : lendemain de Thanksgiving, 24 décembre et 3 juillet s'ils sont ouvrés
bool IsUSEarlyClose(const datetime day)
  {
   int y = YearOf(day);
   if(day == NthWeekday(y, 11, 4, 4) + 86400)
      return true;
   datetime d1 = MakeDate(y, 12, 24);
   datetime d2 = MakeDate(y, 7, 3);
   if(day == d1 || day == d2)
     {
      int dow = DowOf(day);
      if(dow >= 1 && dow <= 5 && !IsUSHoliday(day))
         return true;
     }
   return false;
  }

bool IsSkipDate(const datetime day)
  {
   int n = ArraySize(g_skip);
   for(int i = 0; i < n; i++)
      if(g_skip[i] == day)
         return true;
   return false;
  }

// 0 = séance normale, 1 = fermé (week-end, férié), 2 = clôture anticipée, 3 = jour exclu par l'utilisateur
int SessionKind(const datetime day)
  {
   int dow = DowOf(day);
   if(dow == 0 || dow == 6)
      return 1;
   if(IsUSHoliday(day))
      return 1;
   if(IsUSEarlyClose(day))
      return 2;
   if(IsSkipDate(day))
      return 3;
   return 0;
  }

void ParseSkipDates()
  {
   ArrayResize(g_skip, 0);
   if(StringLen(InpSkipDates) < 10)
      return;
   string parts[];
   int n = StringSplit(InpSkipDates, ';', parts);
   for(int i = 0; i < n; i++)
     {
      string p = parts[i];
      if(StringLen(p) < 10)
         continue;
      int y = (int)StringToInteger(StringSubstr(p, 0, 4));
      int m = (int)StringToInteger(StringSubstr(p, 5, 2));
      int d = (int)StringToInteger(StringSubstr(p, 8, 2));
      if(y < 2000 || m < 1 || m > 12 || d < 1 || d > 31)
        {
         PrintFormat("IABot NAS100: date ignorée dans InpSkipDates : '%s' (format attendu AAAA.MM.JJ)", p);
         continue;
        }
      int k = ArraySize(g_skip);
      ArrayResize(g_skip, k + 1);
      g_skip[k] = MakeDate(y, m, d);
     }
  }

//+------------------------------------------------------------------+
//| Outils : heure de New York                                        |
//+------------------------------------------------------------------+
// heure d'été américaine (2e dimanche de mars -> 1er dimanche de novembre), t en heure locale approximative
bool IsUSDST(const datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   if(dt.mon < 3 || dt.mon > 11)
      return false;
   if(dt.mon > 3 && dt.mon < 11)
      return true;
   datetime day = DayStart(t);
   if(dt.mon == 3)
      return day >= NthWeekday(dt.year, 3, 0, 2);
   return day < NthWeekday(dt.year, 11, 0, 1);
  }

// heure d'été européenne (dernier dimanche de mars -> dernier dimanche d'octobre)
bool IsEUDST(const datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   if(dt.mon < 3 || dt.mon > 10)
      return false;
   if(dt.mon > 3 && dt.mon < 10)
      return true;
   datetime day = DayStart(t);
   if(dt.mon == 3)
      return day >= LastWeekday(dt.year, 3, 0);
   return day < LastWeekday(dt.year, 10, 0);
  }

// mode automatique en réel : mesure du décalage serveur - GMT, puis serveur - New York
void RefreshAutoOffset()
  {
   if(g_isTester || InpServerClock != CLOCK_AUTO)
      return;
   datetime srv = TimeTradeServer();
   if(g_autoLastCheck != 0 && srv - g_autoLastCheck < 3600)
      return;
   datetime gmt = TimeGMT();
   if(srv <= 0 || gmt <= 0)
      return;
   long diff = (long)(srv - gmt);
   int srvGmt = (int)(MathRound((double)diff / 1800.0) * 1800.0);
   int nyGmt = IsUSDST(gmt - 5 * 3600) ? -4 * 3600 : -5 * 3600;
   int off = srvGmt - nyGmt;
   if(off < 0 || off > 16 * 3600)
      return;                                      // mesure incohérente : on garde la précédente
   if(off != g_autoOffset || g_autoLastCheck == 0)
      PrintFormat("IABot NAS100: horloge - serveur %s, New York %s (serveur = New York + %.1f h)",
                  TimeToString(srv, TIME_DATE | TIME_MINUTES), TimeToString(srv - off, TIME_DATE | TIME_MINUTES),
                  (double)off / 3600.0);
   g_autoOffset = off;
   g_autoLastCheck = srv;
  }

// décalage (secondes) entre l'heure du serveur et l'heure de New York à l'instant serveur donné
int ServerMinusNY(const datetime srv)
  {
   if(g_clock == CLOCK_NY_PLUS)
      return InpNYOffsetHours * 3600;
   if(g_clock == CLOCK_AUTO)
      return g_autoOffset;
   int srvGmt = InpGMTOffsetWinter * 3600;
   if(g_clock == CLOCK_GMT_EU_DST && IsEUDST(srv - srvGmt))
      srvGmt += 3600;
   datetime gmt = srv - srvGmt;
   int nyGmt = IsUSDST(gmt - 5 * 3600) ? -4 * 3600 : -5 * 3600;
   return srvGmt - nyGmt;
  }

datetime ToNY(const datetime srv)
  {
   return srv - ServerMinusNY(srv);
  }

datetime NYToServer(const datetime ny)
  {
   int off = ServerMinusNY(ny + 7 * 3600);
   return ny + off;
  }

//+------------------------------------------------------------------+
//| Variables globales du terminal (persistance après redémarrage)    |
//+------------------------------------------------------------------+
string GVName(const string key)
  {
   return g_gvPrefix + key;
  }

double GVGet(const string key, const double def)
  {
   string n = GVName(key);
   if(!GlobalVariableCheck(n))
      return def;
   return GlobalVariableGet(n);
  }

void GVSet(const string key, const double value)
  {
   GlobalVariableSet(GVName(key), value);
  }

void GVDel(const string key)
  {
   string n = GVName(key);
   if(GlobalVariableCheck(n))
      GlobalVariableDel(n);
  }

//+------------------------------------------------------------------+
//| Positions du robot                                                |
//+------------------------------------------------------------------+
bool IsMyPosition(const ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
      return false;
   if(PositionGetString(POSITION_SYMBOL) != _Symbol)
      return false;
   if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
      return false;
   return true;
  }

// ticket de la position du robot sur ce symbole (0 = aucune)
ulong FindMyPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(IsMyPosition(ticket))
         return ticket;
     }
   return 0;
  }

//+------------------------------------------------------------------+
//| Journal d'exécution : écart, glissement et délai réels            |
//+------------------------------------------------------------------+
// Le backtest suppose un écart et un glissement. Ce journal mesure ceux du courtier, ordre par ordre, dans le
// fichier MQL5\Files\IABot_NAS100_execution_<symbole>_<magique>.csv (une ligne par événement).
bool ExecJournalOn()
  {
   return InpExecJournal && MQLInfoInteger(MQL_OPTIMIZATION) == 0;
  }

string ExecFileName()
  {
   return "IABot_NAS100_execution_" + _Symbol + "_" + IntegerToString((long)InpMagic) + ".csv";
  }

string ExecEventName(const int kind)
  {
   if(kind == EX_ENTRY)
      return "ENTREE";
   if(kind == EX_EXIT)
      return "SORTIE";
   if(kind == EX_STOP)
      return "STOP";
   if(kind == EX_TARGET)
      return "OBJECTIF";
   return "AUTRE";
  }

// glissement > 0 : exécuté à un prix moins bon que le prix demandé
void ExecRecord(const int kind, const double slip, const double delayMs)
  {
   if(kind < 0 || kind >= EX_KINDS)
      return;
   if(g_exN[kind] == 0 || slip > g_exSlipMax[kind])
      g_exSlipMax[kind] = slip;
   g_exN[kind]++;
   g_exSlipSum[kind] += slip;
   if(delayMs >= 0.0)
     {
      g_exDelayN++;
      g_exDelaySum += delayMs;
     }
  }

// une ligne du fichier ; les valeurs inconnues (prix <= 0, écart ou délai < 0) restent vides
void ExecWrite(const datetime when, const string event, const int dir, const double volume, const double asked,
               const double got, const double slip, const double spread, const double delayMs, const int attempts,
               const ulong ticket, const string note)
  {
   if(!ExecJournalOn())
      return;
   string name = ExecFileName();
   ResetLastError();
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ, ',');
   if(h == INVALID_HANDLE)
     {
      if(!g_exFileWarned)
        {
         PrintFormat("IABot NAS100: journal d'exécution indisponible (%s), erreur %d. Les ordres ne sont pas affectés.",
                     name, GetLastError());
         g_exFileWarned = true;
        }
      return;
     }
   if(FileSize(h) == 0)
      FileWrite(h, "heure_serveur", "heure_new_york", "evenement", "sens", "volume", "prix_demande", "prix_obtenu",
                "glissement", "ecart", "delai_ms", "envois", "ticket", "note");
   FileSeek(h, 0, SEEK_END);
   int dg = SymDigits();
   bool priced = (asked > 0.0 && got > 0.0);
   FileWrite(h, TimeToString(when, TIME_DATE | TIME_SECONDS), TimeToString(ToNY(when), TIME_DATE | TIME_SECONDS), event,
             (dir > 0 ? "ACHAT" : (dir < 0 ? "VENTE" : "")),
             (volume > 0.0 ? DoubleToString(volume, VolumeDigits()) : ""),
             (asked > 0.0 ? DoubleToString(asked, dg) : ""), (got > 0.0 ? DoubleToString(got, dg) : ""),
             (priced ? DoubleToString(slip, dg) : ""), (spread >= 0.0 ? DoubleToString(spread, dg) : ""),
             (delayMs >= 0.0 ? DoubleToString(delayMs, 0) : ""), IntegerToString(attempts),
             IntegerToString((long)ticket), note);
   FileClose(h);
  }

// mémorise la position du robot et ses niveaux de protection (rafraîchis à chaque battement)
void TrackPosition(const ulong ticket)
  {
   if(ticket == 0 || !PositionSelectByTicket(ticket))
      return;
   g_trkTicket = ticket;
   g_trkPosId = PositionGetInteger(POSITION_IDENTIFIER);
   g_trkDir = ((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   g_trkSL = PositionGetDouble(POSITION_SL);
   g_trkTP = PositionGetDouble(POSITION_TP);
   g_trkLostAt = 0;
  }

// La position suivie a disparu sans clôture du robot : stop, objectif ou intervention extérieure. La transaction de
// clôture est lue dans l'historique, où elle peut arriver avec un léger retard (nouvel essai pendant 60 secondes).
void ExecBrokerClose()
  {
   datetime now = TimeCurrent();
   if(g_trkLostAt == 0)
      g_trkLostAt = now;
   bool found = false;
   if(HistorySelectByPosition(g_trkPosId))
     {
      for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
        {
         ulong deal = HistoryDealGetTicket(i);
         if(deal == 0)
            continue;
         ENUM_DEAL_ENTRY entry = (ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY);
         if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_OUT_BY)
            continue;
         found = true;
         double px = HistoryDealGetDouble(deal, DEAL_PRICE);
         ENUM_DEAL_REASON reason = (ENUM_DEAL_REASON)HistoryDealGetInteger(deal, DEAL_REASON);
         int kind = EX_OTHER;
         double ref = 0.0;
         if(reason == DEAL_REASON_SL && g_trkSL > 0.0)
           {
            kind = EX_STOP;
            ref = g_trkSL;
           }
         else
            if(reason == DEAL_REASON_TP && g_trkTP > 0.0)
              {
               kind = EX_TARGET;
               ref = g_trkTP;
              }
         double slip = 0.0;
         if(ref > 0.0 && px > 0.0)
           {
            slip = (g_trkDir > 0) ? ref - px : px - ref;
            ExecRecord(kind, slip, -1.0);
           }
         ExecWrite((datetime)HistoryDealGetInteger(deal, DEAL_TIME), ExecEventName(kind), g_trkDir,
                   HistoryDealGetDouble(deal, DEAL_VOLUME), ref, px, slip, -1.0, -1.0, 0, g_trkTicket, "");
         break;
        }
     }
   if(found || now - g_trkLostAt > 60)
     {
      g_trkTicket = 0;
      g_trkLostAt = 0;
     }
  }

// écart achat/vente au moment d'un contrôle (12 relevés par séance)
void ExecSampleSpread()
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask < tk.bid)
      return;
   double spread = tk.ask - tk.bid;
   g_exSpreadN++;
   g_exSpreadSum += spread;
   if(spread > g_exSpreadMax)
      g_exSpreadMax = spread;
   if(!g_isTester)
      ExecWrite(TimeCurrent(), "CONTROLE", 0, 0.0, 0.0, 0.0, 0.0, spread, -1.0, 0, 0, "");
  }

// résumé des mesures (panneau et journal Experts)
string ExecSummary()
  {
   int dg = SymDigits();
   string s = "";
   if(g_exSpreadN > 0)
      s += StringFormat("écart moyen aux contrôles %s (max %s, %d relevés)", DoubleToString(g_exSpreadSum / g_exSpreadN, dg),
                        DoubleToString(g_exSpreadMax, dg), g_exSpreadN);
   int nMkt = g_exN[EX_ENTRY] + g_exN[EX_EXIT];
   if(nMkt > 0)
      s += StringFormat("%sglissement moyen au marché %s (pire %s, %d ordres)", (s == "" ? "" : " | "),
                        DoubleToString((g_exSlipSum[EX_ENTRY] + g_exSlipSum[EX_EXIT]) / nMkt, dg),
                        DoubleToString(MathMax(g_exSlipMax[EX_ENTRY], g_exSlipMax[EX_EXIT]), dg), nMkt);
   if(g_exN[EX_STOP] > 0)
      s += StringFormat("%sglissement moyen sur stop %s (pire %s, %d stops)", (s == "" ? "" : " | "),
                        DoubleToString(g_exSlipSum[EX_STOP] / g_exN[EX_STOP], dg), DoubleToString(g_exSlipMax[EX_STOP], dg),
                        g_exN[EX_STOP]);
   if(g_exDelayN > 0 && !g_isTester)
      s += StringFormat("%sdélai moyen %.0f ms", (s == "" ? "" : " | "), g_exDelaySum / g_exDelayN);
   return s;
  }

//+------------------------------------------------------------------+
//| Envoi des ordres                                                  |
//+------------------------------------------------------------------+
ENUM_ORDER_TYPE_FILLING DetectFilling()
  {
   long fm = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((fm & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      return ORDER_FILLING_FOK;
   if((fm & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      return ORDER_FILLING_IOC;
   return ORDER_FILLING_RETURN;
  }

ENUM_ORDER_TYPE_FILLING NextFilling(const ENUM_ORDER_TYPE_FILLING f)
  {
   if(f == ORDER_FILLING_FOK)
      return ORDER_FILLING_IOC;
   if(f == ORDER_FILLING_IOC)
      return ORDER_FILLING_RETURN;
   return ORDER_FILLING_FOK;
  }

bool IsRetryable(const uint rc)
  {
   return (rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED ||
           rc == TRADE_RETCODE_PRICE_OFF || rc == TRADE_RETCODE_TIMEOUT ||
           rc == TRADE_RETCODE_CONNECTION || rc == TRADE_RETCODE_TOO_MANY_REQUESTS ||
           rc == TRADE_RETCODE_LOCKED);
  }

// envoie une requête avec nouvelles tentatives (requote, prix modifié, mode de remplissage...)
bool SendRequest(MqlTradeRequest &req, MqlTradeResult &res, const string what)
  {
   for(int attempt = 0; attempt < 5; attempt++)
     {
      g_lastAttempts = attempt + 1;
      if(attempt > 0 && req.action == TRADE_ACTION_DEAL)
        {
         MqlTick tk;
         if(SymbolInfoTick(_Symbol, tk))
            req.price = (req.type == ORDER_TYPE_BUY) ? tk.ask : tk.bid;
        }
      ZeroMemory(res);
      ResetLastError();
      bool sent = OrderSend(req, res);
      uint rc = res.retcode;
      if(rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL || rc == TRADE_RETCODE_PLACED)
         return true;
      if(rc == TRADE_RETCODE_NO_CHANGES && req.action == TRADE_ACTION_SLTP)
         return true;
      if(rc == TRADE_RETCODE_INVALID_FILL && req.action == TRADE_ACTION_DEAL)
        {
         req.type_filling = NextFilling(req.type_filling);
         g_filling = req.type_filling;
         continue;
        }
      if(IsRetryable(rc))
        {
         if(!g_isTester)
            Sleep(150 * (attempt + 1));
         continue;
        }
      PrintFormat("IABot NAS100: échec %s (envoyé=%s) retcode=%u (%s) erreur=%d",
                  what, (sent ? "oui" : "non"), rc, res.comment, GetLastError());
      return false;
     }
   PrintFormat("IABot NAS100: échec %s après plusieurs tentatives, dernier retcode=%u (%s)",
               what, res.retcode, res.comment);
   return false;
  }

bool ModifyStops(const ulong ticket, const double sl, const double tp, const string why)
  {
   if(!PositionSelectByTicket(ticket))
      return false;
   MqlTradeRequest req;
   MqlTradeResult res;
   ZeroMemory(req);
   ZeroMemory(res);
   req.action = TRADE_ACTION_SLTP;
   req.position = ticket;
   req.symbol = _Symbol;
   req.sl = sl;
   req.tp = tp;
   req.magic = InpMagic;
   bool ok = SendRequest(req, res, "modification SL/TP (" + why + ")");
   if(ok)
      PrintFormat("IABot NAS100: #%I64u %s -> SL=%s TP=%s", ticket, why,
                  DoubleToString(sl, SymDigits()), DoubleToString(tp, SymDigits()));
   return ok;
  }

bool ClosePosition(const ulong ticket, const string why)
  {
   if(!PositionSelectByTicket(ticket))
      return false;
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return false;
   ENUM_POSITION_TYPE ptype = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
   double vol = PositionGetDouble(POSITION_VOLUME);
   if(vol <= 0.0)
      return false;
   MqlTradeRequest req;
   MqlTradeResult res;
   ZeroMemory(req);
   ZeroMemory(res);
   req.action = TRADE_ACTION_DEAL;
   req.position = ticket;
   req.symbol = _Symbol;
   req.volume = vol;
   req.type = (ptype == POSITION_TYPE_BUY) ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   req.price = (ptype == POSITION_TYPE_BUY) ? tk.bid : tk.ask;
   req.deviation = ExitDeviation(req.price);
   req.magic = InpMagic;
   req.type_filling = g_filling;
   req.type_time = ORDER_TIME_GTC;
   req.comment = InpTradeComment;
   double asked = req.price;                       // prix au moment de la décision
   double spread = tk.ask - tk.bid;
   ulong t0 = GetMicrosecondCount();
   bool ok = SendRequest(req, res, "clôture (" + why + ")");
   if(ok)
     {
      double delayMs = (double)(GetMicrosecondCount() - t0) / 1000.0;
      double got = res.price;
      if(got <= 0.0 && res.deal > 0 && HistoryDealSelect(res.deal))
         got = HistoryDealGetDouble(res.deal, DEAL_PRICE);
      double slip = 0.0;
      if(got > 0.0)
        {
         slip = (ptype == POSITION_TYPE_BUY) ? asked - got : got - asked;
         ExecRecord(EX_EXIT, slip, delayMs);
        }
      ExecWrite(TimeCurrent(), ExecEventName(EX_EXIT), (ptype == POSITION_TYPE_BUY ? 1 : -1), vol, asked, got, slip, spread,
                delayMs, g_lastAttempts, ticket, why);
      g_trkTicket = 0;                             // clôture faite par le robot : rien à chercher dans l'historique
      g_trkLostAt = 0;
      PrintFormat("IABot NAS100: #%I64u clôturé %s lot(s) - raison : %s", ticket, DoubleToString(vol, VolumeDigits()), why);
     }
   return ok;
  }

// clôture avec nouvelle tentative à chaque battement tant qu'elle n'a pas abouti
void CloseOrQueue(const ulong ticket, const string why)
  {
   if(ClosePosition(ticket, why))
     {
      g_closePending = false;
      return;
     }
   g_closePending = true;
   g_closeWhy = why;
   g_lastCloseTry = TimeCurrent();
  }

//+------------------------------------------------------------------+
//| Calcul du volume                                                  |
//+------------------------------------------------------------------+
// perte (devise du compte) pour 1 lot si le SL est touché, commission incluse
double LossPerLot(const ENUM_ORDER_TYPE type, const double price, const double sl)
  {
   double profit = 0.0;
   double loss = 0.0;
   if(OrderCalcProfit(type, _Symbol, 1.0, price, sl, profit) && profit < 0.0)
      loss = -profit;
   else
     {
      double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
      if(tickValue <= 0.0)
         tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
      double ts = TickSize();
      if(tickValue > 0.0 && ts > 0.0)
         loss = MathAbs(price - sl) / ts * tickValue;
     }
   if(loss <= 0.0)
      return 0.0;
   return loss + MathMax(InpCommissionPerLot, 0.0);
  }

double CalcLots(const ENUM_ORDER_TYPE type, const double price, const double sl, string &msg)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(vmin <= 0.0 || vmax <= 0.0)
     {
      msg = "Volumes du symbole indisponibles";
      return 0.0;
     }
   if(step <= 0.0)
      step = vmin;

   double lossPerLot = LossPerLot(type, price, sl);
   if(lossPerLot <= 0.0)
     {
      msg = "Impossible d'évaluer la perte au stop";
      return 0.0;
     }
   double capital = (InpRiskMode == RISK_PCT_BALANCE) ? AccountInfoDouble(ACCOUNT_BALANCE)
                    : AccountInfoDouble(ACCOUNT_EQUITY);
   if(capital <= 0.0)
     {
      msg = "Capital nul";
      return 0.0;
     }

   double lots = 0.0;
   if(InpRiskMode == RISK_FIXED_LOT)
      lots = InpFixedLot;
   else
      lots = capital * InpRiskPercent / 100.0 / lossPerLot;

   lots = MathMin(lots, InpMaxLot);
   lots = MathMin(lots, vmax);
   lots = MathFloor(lots / step + 1e-7) * step;

   if(lots < vmin - 1e-9)
     {
      double riskAtMin = vmin * lossPerLot / capital * 100.0;
      if(InpRiskMode != RISK_FIXED_LOT && riskAtMin <= InpMinLotMaxRiskPct)
         lots = vmin;
      else
        {
         msg = StringFormat("Lot minimal %s = risque %.2f%% (> %.2f%%) : capital trop faible pour ce stop",
                            DoubleToString(vmin, VolumeDigits()), riskAtMin, InpMinLotMaxRiskPct);
         return 0.0;
        }
     }

   double vlimit = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_LIMIT);
   if(vlimit > 0.0 && lots > vlimit)
      lots = MathFloor(vlimit / step + 1e-7) * step;

   // contrôle de la marge disponible
   double margin = 0.0;
   if(OrderCalcMargin(type, _Symbol, lots, price, margin) && margin > 0.0)
     {
      double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.90;
      if(margin > freeMargin)
        {
         lots = MathFloor(lots * (freeMargin / margin) / step + 1e-7) * step;
         if(lots < vmin - 1e-9)
           {
            msg = "Marge libre insuffisante";
            return 0.0;
           }
        }
     }
   return NormalizeVolume(lots);
  }

//+------------------------------------------------------------------+
//| Ouverture d'une position (stop toujours joint à l'ordre)          |
//+------------------------------------------------------------------+
bool OpenPosition(const int dir, string &msg)
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask <= 0.0)
     {
      msg = "Prix indisponible";
      return false;
     }
   if(g_slDist <= 0.0)
     {
      msg = "Distance de stop invalide";
      return false;
     }
   double spread = tk.ask - tk.bid;
   if(InpMaxSpreadPctStop > 0.0 && spread > g_slDist * InpMaxSpreadPctStop / 100.0)
     {
      msg = StringFormat("Écart trop large (%s, limite %.1f%% du stop)", DoubleToString(spread, SymDigits()), InpMaxSpreadPctStop);
      return false;
     }
   // compte sans couverture (netting) : une position d'une autre origine sur ce symbole serait fusionnée avec la nôtre
   if((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING &&
      PositionSelect(_Symbol))
     {
      msg = "Une autre position existe déjà sur ce symbole (compte sans couverture)";
      return false;
     }
   ENUM_ORDER_TYPE type = (dir > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double price = (dir > 0) ? tk.ask : tk.bid;
   double sl = NormalizePrice((dir > 0) ? price - g_slDist : price + g_slDist);
   double tp = 0.0;
   if(g_tpDist > 0.0)
      tp = NormalizePrice((dir > 0) ? price + g_tpDist : price - g_tpDist);

   double minDist = StopsMinDistance();
   if(dir > 0)
     {
      if(tk.bid - sl < minDist || (tp > 0.0 && tp - tk.bid < minDist))
        {
         msg = "SL/TP trop proches du prix (niveau de stops du courtier)";
         return false;
        }
     }
   else
     {
      if(sl - tk.ask < minDist || (tp > 0.0 && tk.ask - tp < minDist))
        {
         msg = "SL/TP trop proches du prix (niveau de stops du courtier)";
         return false;
        }
     }

   double lots = CalcLots(type, price, sl, msg);
   if(lots <= 0.0)
      return false;

   MqlTradeRequest req;
   MqlTradeResult res;
   MqlTradeCheckResult check;
   ZeroMemory(req);
   ZeroMemory(res);
   ZeroMemory(check);
   req.action = TRADE_ACTION_DEAL;
   req.symbol = _Symbol;
   req.volume = lots;
   req.type = type;
   req.price = price;
   req.sl = sl;
   req.tp = tp;
   req.deviation = EntryDeviation();
   req.magic = InpMagic;
   req.comment = InpTradeComment;
   req.type_filling = g_filling;
   req.type_time = ORDER_TIME_GTC;

   // vérification préalable (marge, stops, mode de remplissage)
   bool checked = false;
   for(int k = 0; k < 3; k++)
     {
      ZeroMemory(check);
      if(OrderCheck(req, check))
        {
         checked = true;
         break;
        }
      if(check.retcode == TRADE_RETCODE_INVALID_FILL)
        {
         req.type_filling = NextFilling(req.type_filling);
         continue;
        }
      break;
     }
   if(!checked)
     {
      msg = StringFormat("Ordre refusé par la vérification : %u (%s)", check.retcode, check.comment);
      return false;
     }
   g_filling = req.type_filling;

   ulong t0 = GetMicrosecondCount();
   if(!SendRequest(req, res, (dir > 0 ? "ACHAT" : "VENTE")))
     {
      msg = StringFormat("Échec de l'ouverture : retcode %u", res.retcode);
      return false;
     }
   double delayMs = (double)(GetMicrosecondCount() - t0) / 1000.0;
   int attempts = g_lastAttempts;
   g_tradesToday++;

   ulong ticket = 0;
   if(res.order > 0 && PositionSelectByTicket(res.order))
      ticket = res.order;
   else
      ticket = FindMyPosition();
   if(ticket == 0 || !PositionSelectByTicket(ticket))
     {
      msg = "Position ouverte (ticket non retrouvé immédiatement)";
      return true;
     }
   double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
   double posSL = PositionGetDouble(POSITION_SL);
   double posTP = PositionGetDouble(POSITION_TP);
   double posVol = PositionGetDouble(POSITION_VOLUME);
   // journal d'exécution : prix obtenu contre prix vu au moment de la décision
   double slipIn = (dir > 0) ? openPrice - price : price - openPrice;
   ExecRecord(EX_ENTRY, slipIn, delayMs);
   ExecWrite(TimeCurrent(), ExecEventName(EX_ENTRY), dir, posVol, price, openPrice, slipIn, spread, delayMs, attempts, ticket, "");

   // le stop et l'objectif sont recalés sur le prix réellement obtenu ; le stop doit toujours exister
   double wantSL = NormalizePrice((dir > 0) ? openPrice - g_slDist : openPrice + g_slDist);
   double wantTP = 0.0;
   if(g_tpDist > 0.0)
      wantTP = NormalizePrice((dir > 0) ? openPrice + g_tpDist : openPrice - g_tpDist);
   double tol = 2.0 * TickSize();
   bool needFix = (posSL == 0.0) || (MathAbs(posSL - wantSL) > tol) || (wantTP > 0.0 && MathAbs(posTP - wantTP) > tol);
   if(needFix)
     {
      if(!ModifyStops(ticket, wantSL, wantTP, "recalage SL/TP") && posSL == 0.0)
        {
         Print("IABot NAS100: stop impossible à poser -> fermeture immédiate par sécurité");
         CloseOrQueue(ticket, "stop non posé");
         msg = "Stop impossible à poser";
         return false;
        }
     }
   TrackPosition(ticket);
   PrintFormat("IABot NAS100: %s %s lot(s) @ %s  SL=%s  TP=%s  (stop à %s points)",
               (dir > 0 ? "ACHAT" : "VENTE"), DoubleToString(posVol, VolumeDigits()),
               DoubleToString(openPrice, SymDigits()), DoubleToString(wantSL, SymDigits()),
               DoubleToString(wantTP, SymDigits()), DoubleToString(g_slDist, SymDigits()));
   msg = "Position ouverte";
   return true;
  }

//+------------------------------------------------------------------+
//| Données de séance                                                 |
//+------------------------------------------------------------------+
// Charge une séance passée (date New York) : clôtures M1 de 09:30 à 15:59 avec report du dernier cours sur les
// minutes sans cotation, ouverture 09:30 (ou dernier cours connu avant), nombre de bougies réellement cotées.
// Renvoie false si l'historique M1 ne remonte pas jusque-là.
bool LoadSession(const datetime dayNY, double &closes[], double &openPx, int &nReal)
  {
   openPx = 0.0;
   nReal = 0;
   datetime sOpen = NYToServer(dayNY + NAS_OPEN_SEC);
   datetime sLast = sOpen + (NAS_BARS - 1) * 60;
   int shA = iBarShift(_Symbol, PERIOD_M1, sOpen, false);
   int shB = iBarShift(_Symbol, PERIOD_M1, sLast, false);
   if(shA < 0 || shB < 0)
      return false;
   int total = Bars(_Symbol, PERIOD_M1);
   int count = shA - shB + 1;
   if(shA + 1 < total)
      count++;                                   // une bougie de plus avant 09:30 (ouverture de repli)
   if(count <= 0)
      return true;
   MqlRates r[];
   int n = CopyRates(_Symbol, PERIOD_M1, shB, count, r);
   if(n <= 0)
      return false;
   int j = 0;
   double prev = 0.0;
   while(j < n && r[j].time < sOpen)
     {
      prev = r[j].close;
      j++;
     }
   if(j < n && r[j].time == sOpen)
      openPx = r[j].open;
   else
      openPx = prev;
   for(int m = 0; m < NAS_BARS; m++)
     {
      datetime bt = sOpen + m * 60;
      if(j < n && r[j].time == bt)
        {
         prev = r[j].close;
         j++;
         nReal++;
        }
      closes[m] = prev;
     }
   return true;
  }

// Table de bruit du jour : moyenne sur les InpNoiseDays dernières séances complètes de |clôture(m) / ouverture - 1|.
bool BuildNoise(const datetime today)
  {
   ArrayInitialize(g_sum, 0.0);
   int nFull = 0;
   g_prevClose = 0.0;
   int maxBack = InpNoiseDays * 2 + 20;
   for(int k = 1; k <= maxBack && nFull < InpNoiseDays; k++)
     {
      datetime d = today - (datetime)(k * 86400);
      int dow = DowOf(d);
      if(dow == 0 || dow == 6)
         continue;
      double o = 0.0;
      int nReal = 0;
      if(!LoadSession(d, g_closes, o, nReal))
         break;                                  // fin de l'historique disponible
      if(nReal < NAS_FULL_MIN || o <= 0.0)
         continue;                               // férié, clôture anticipée ou journée incomplète
      if(nFull == 0)
         g_prevClose = g_closes[NAS_BARS - 1];
      for(int m = 0; m < NAS_BARS; m++)
         g_sum[m] += MathAbs(g_closes[m] / o - 1.0);
      nFull++;
     }
   g_histFound = nFull;
   if(nFull < InpNoiseDays)
      return false;
   for(int m = 0; m < NAS_BARS; m++)
      g_sig[m] = g_sum[m] / (double)InpNoiseDays;
   g_dayMove = g_sig[NAS_BARS - 1];
   return true;
  }

// Historique M1 trop court : on le redemande au courtier (en réel) et on explique quoi régler, une fois par jour.
void RequestHistory()
  {
   int bars = Bars(_Symbol, PERIOD_M1);
   int maxBars = TerminalInfoInteger(TERMINAL_MAXBARS);
   if(g_histWarnDay != g_day)
     {
      g_histWarnDay = g_day;
      PrintFormat("IABot NAS100: historique M1 insuffisant - %d séance(s) complète(s) trouvée(s), %d nécessaires (%d bougies M1 disponibles, limite du terminal %d). Pas de trade tant qu'il manque.",
                  g_histFound, InpNoiseDays, bars, maxBars);
      Print("IABot NAS100: remède - Outils > Options > Graphiques > « Barres max. dans le graphique » = Unlimited, redémarrer MetaTrader, puis ouvrir un graphique M1 du symbole et remonter dans le passé (touche Début).");
     }
   if(g_isTester)
      return;
   datetime now = TimeCurrent();
   if(now - g_lastHistReq < 60 || FindMyPosition() != 0)
      return;
   g_lastHistReq = now;
   if(bars <= 0 || bars >= maxBars)
      return;
   MqlRates older[];
   ResetLastError();
   int got = CopyRates(_Symbol, PERIOD_M1, bars, 100, older);   // demander au-delà du disponible déclenche le téléchargement
   if(got < 0)
      ResetLastError();
  }

// Prépare la journée : calendrier, table de bruit, ouverture, écart d'ouverture, sens autorisé, distances.
bool PrepareDay()
  {
   g_ready = false;
   g_side = 0;
   g_slDist = 0.0;
   g_tpDist = 0.0;
   if(g_kind != 0)
     {
      g_dayNote = (g_kind == 1) ? "Marché américain fermé aujourd'hui" :
                  (g_kind == 2) ? "Clôture anticipée : pas de trade aujourd'hui" : "Jour exclu (InpSkipDates)";
      g_ready = true;
      return true;
     }
   if(!BuildNoise(g_day))
     {
      g_dayNote = StringFormat("Historique M1 insuffisant : %d séance(s) complète(s) sur %d nécessaires", g_histFound, InpNoiseDays);
      RequestHistory();
      return false;
     }
   int sh = iBarShift(_Symbol, PERIOD_M1, g_openSrv, false);
   if(sh < 0)
     {
      g_dayNote = "Ouverture du jour indisponible";
      return false;
     }
   if(iTime(_Symbol, PERIOD_M1, sh) == g_openSrv)
      g_open = iOpen(_Symbol, PERIOD_M1, sh);
   else
      g_open = iClose(_Symbol, PERIOD_M1, sh);
   if(g_open <= 0.0 || g_prevClose <= 0.0 || g_dayMove <= 0.0)
     {
      g_dayNote = "Données du jour incomplètes";
      return false;
     }
   g_gapRatio = (g_open / g_prevClose - 1.0) / g_dayMove;
   if(g_gapRatio >= InpGapMin)
      g_side = 1;
   else
      if(g_gapRatio <= -InpGapMin)
         g_side = -1;
   if(g_side > 0 && InpSideMode == SIDE_SHORT_ONLY)
      g_side = 0;
   if(g_side < 0 && InpSideMode == SIDE_LONG_ONLY)
      g_side = 0;
   g_slDist = InpStopMult * g_dayMove * g_open;
   g_tpDist = InpTargetMult * g_dayMove * g_open;
   g_ready = true;
   g_dayNote = StringFormat("Écart d'ouverture %+.2f x mouvement typique -> %s", g_gapRatio,
                            (g_side > 0 ? "achats seulement" : (g_side < 0 ? "ventes seulement" : "pas de trade aujourd'hui")));
   PrintFormat("IABot NAS100: %s | ouverture %s, veille %s, mouvement typique %.2f%% | stop %s pts%s",
               g_dayNote, DoubleToString(g_open, SymDigits()), DoubleToString(g_prevClose, SymDigits()),
               g_dayMove * 100.0, DoubleToString(g_slDist, SymDigits()),
               (g_tpDist > 0.0 ? ", objectif " + DoubleToString(g_tpDist, SymDigits()) + " pts" : ""));
   return true;
  }

// État de la séance au contrôle `tt` (minutes après 09:30) : dernier cours `cl` (clôture M1, ou cours actuel si la
// décision est anticipée), moyenne de séance `avg` du prix typique, et si la dernière bougie est réellement cotée.
bool SessionState(const int tt, const bool anticipated, double &cl, double &avg, bool &realBar)
  {
   cl = 0.0;
   avg = 0.0;
   realBar = false;
   datetime tLast = g_openSrv + (tt - 1) * 60;
   int shA = iBarShift(_Symbol, PERIOD_M1, g_openSrv, false);
   int shB = anticipated ? 0 : iBarShift(_Symbol, PERIOD_M1, tLast, false);
   if(shA < 0 || shB < 0 || shB > shA)
      return false;
   int count = shA - shB + 1;
   MqlRates r[];
   int n = CopyRates(_Symbol, PERIOD_M1, shB, count, r);
   if(n <= 0)
      return false;
   int j = 0;
   while(j < n && r[j].time < g_openSrv)
      j++;
   double prev = g_open;
   double sum = 0.0;
   for(int m = 0; m < tt; m++)
     {
      datetime bt = g_openSrv + m * 60;
      double typ = prev;
      bool real = false;
      if(j < n && r[j].time == bt)
        {
         typ = (r[j].high + r[j].low + r[j].close) / 3.0;
         prev = r[j].close;
         j++;
         real = true;
        }
      sum += typ;
      if(m == tt - 1)
         realBar = real;
     }
   cl = prev;
   avg = sum / (double)tt;
   return (cl > 0.0);
  }

//+------------------------------------------------------------------+
//| Protections du compte                                             |
//+------------------------------------------------------------------+
bool IsFundsDeal(const ENUM_DEAL_TYPE t)
  {
   return (t == DEAL_TYPE_BALANCE || t == DEAL_TYPE_CREDIT || t == DEAL_TYPE_CORRECTION || t == DEAL_TYPE_BONUS);
  }

double DealAmount(const ulong deal)
  {
   return HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) +
          HistoryDealGetDouble(deal, DEAL_COMMISSION) + HistoryDealGetDouble(deal, DEAL_FEE);
  }

// Dépôts et retraits : un retrait n'est pas une perte, un dépôt n'est pas un gain. À chaque mouvement de fonds, le
// sommet de capitaux et le capital de début de journée sont mis à l'échelle (solde après / solde avant), si bien que
// le drawdown en % reste celui du trading. Les mouvements faits robot arrêté sont rattrapés au redémarrage.
// Tant que l'historique n'explique pas une variation du solde (il arrive avec un léger retard), g_fundsPending
// suspend la mise à jour du sommet et les coupe-circuits, 15 secondes au plus.
void SyncFunds(const bool force)
  {
   if(g_isTester)
      return;                                    // pas de mouvement de fonds dans le testeur
   double funds = AccountInfoDouble(ACCOUNT_BALANCE) + AccountInfoDouble(ACCOUNT_CREDIT);
   if(!force && !g_fundsPending && g_lastFundsSeen >= 0.0 && MathAbs(funds - g_lastFundsSeen) < 0.005)
      return;
   double mark = GVGet("fundid", -1.0);          // ticket du dernier mouvement de fonds déjà pris en compte
   datetime from = 0;
   if(mark >= 0.0)
      from = (datetime)GVGet("fundt", 0.0) - 2 * 86400;
   if(from < 0)
      from = 0;
   datetime srv = TimeTradeServer();
   if(!HistorySelect(from, srv + 2 * 86400))
      return;                                    // historique indisponible : nouvel essai au prochain battement
   int total = HistoryDealsTotal();

   // 1) l'historique explique-t-il la variation du solde depuis le dernier contrôle ?
   double sumNew = 0.0;
   double maxDeal = g_lastDealSeen;
   for(int i = 0; i < total; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0 || (double)deal <= g_lastDealSeen)
         continue;
      sumNew += DealAmount(deal);
      if((double)deal > maxDeal)
         maxDeal = (double)deal;
     }
   if(g_lastFundsSeen >= 0.0 && MathAbs(funds - g_lastFundsSeen - sumNew) > 0.02)
     {
      if(g_fundsPendingSince == 0)
         g_fundsPendingSince = srv;
      if(srv - g_fundsPendingSince < 15)
        {
         g_fundsPending = true;
         return;
        }
     }
   g_fundsPending = false;
   g_fundsPendingSince = 0;
   g_lastFundsSeen = funds;
   g_lastDealSeen = maxDeal;

   // 2) nouveaux mouvements de fonds, du plus récent au plus ancien (on reconstitue le solde avant / après)
   double after = funds;
   double factor = 1.0;
   double moved = 0.0;
   double maxId = MathMax(mark, 0.0);
   bool reset = false;
   for(int i = total - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      double amount = DealAmount(deal);
      if(IsFundsDeal((ENUM_DEAL_TYPE)HistoryDealGetInteger(deal, DEAL_TYPE)) && (double)deal > mark)
        {
         if((double)deal > maxId)
            maxId = (double)deal;
         if(mark >= 0.0)                         // toute première exécution : simple repère, aucun ajustement
           {
            double before = after - amount;
            if(before > 0.0 && after > 0.0)
               factor *= after / before;
            else
               reset = true;
            moved += amount;
           }
        }
      after -= amount;
     }
   GVSet("fundid", maxId);
   GVSet("fundt", (double)srv);
   if(MathAbs(moved) < 0.005 && !reset)
      return;
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double dayEq = GVGet("dayeq", 0.0);
   if(reset)
     {
      if(g_peakEquity > 0.0)
         g_peakEquity = eq;
      if(g_dayStartEquity > 0.0)
         g_dayStartEquity = eq;
      if(dayEq > 0.0)
         GVSet("dayeq", eq);
     }
   else
     {
      if(g_peakEquity > 0.0)
         g_peakEquity *= factor;
      if(g_dayStartEquity > 0.0)
         g_dayStartEquity *= factor;
      if(dayEq > 0.0)
         GVSet("dayeq", dayEq * factor);
     }
   if(g_peakEquity > 0.0)
     {
      GVSet("peak", g_peakEquity);
      g_peakSaved = g_peakEquity;
     }
   g_ddSince = 0;
   g_dailySince = 0;
   PrintFormat("IABot NAS100: mouvement de fonds détecté (%s) - sommet de capitaux ajusté à %s, le drawdown en %% est inchangé",
               FmtMoney(moved), FmtMoney(g_peakEquity));
  }

void InitPeakEquity()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0)
      return;                                    // compte pas encore synchronisé : nouvel essai au prochain tick
   g_peakEquity = GVGet("peak", 0.0);
   g_peakSaved = g_peakEquity;
   SyncFunds(true);                              // dépôts / retraits faits pendant que le robot était arrêté
   g_peakEquity = MathMax(g_peakEquity, eq);
   g_peakSaved = g_peakEquity;
   GVSet("peak", g_peakEquity);
   g_peakReady = true;
  }

// Un seuil franchi n'arrête le robot que s'il le reste 3 secondes (en réel) : le temps de vérifier dans l'historique
// qu'il ne s'agit pas d'un retrait. Dans le testeur, l'arrêt est immédiat.
bool Confirmed(datetime &since, const bool crossed, const datetime clock)
  {
   if(!crossed)
     {
      since = 0;
      return false;
     }
   if(g_isTester)
      return true;
   if(since == 0)
     {
      since = clock;
      return false;
     }
   return (clock - since >= 3);
  }

void UpdateProtections()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0)
      return;
   if(!g_peakReady)
      InitPeakEquity();
   SyncFunds(g_ddSince != 0 || g_dailySince != 0);
   if(g_fundsPending)
      return;                                    // variation du solde pas encore expliquée par l'historique
   if(eq > g_peakEquity)
     {
      g_peakEquity = eq;
      if(g_peakEquity > g_peakSaved * 1.001)
        {
         GVSet("peak", g_peakEquity);
         g_peakSaved = g_peakEquity;
        }
     }
   datetime clock = TimeTradeServer();
   // coupe-circuit drawdown
   if(InpMaxDrawdownPct > 0.0 && g_peakEquity > 0.0 && !g_ddHalt)
     {
      double dd = (g_peakEquity - eq) / g_peakEquity * 100.0;
      if(Confirmed(g_ddSince, dd >= InpMaxDrawdownPct, clock))
        {
         g_ddHalt = true;
         GVSet("halt", 1.0);
         string m = StringFormat("IABot NAS100: DRAWDOWN MAXIMAL ATTEINT (%.2f%%) - robot arrêté", dd);
         Print(m);
         if(!g_isTester)
            Alert(m);
         if(InpCloseOnMaxDD)
           {
            ulong t = FindMyPosition();
            if(t != 0)
               CloseOrQueue(t, "drawdown maximal");
           }
        }
     }
   // perte journalière
   if(InpMaxDailyLossPct > 0.0 && g_dayStartEquity > 0.0 && !g_dailyHalt)
     {
      double loss = (g_dayStartEquity - eq) / g_dayStartEquity * 100.0;
      if(Confirmed(g_dailySince, loss >= InpMaxDailyLossPct, clock))
        {
         g_dailyHalt = true;
         PrintFormat("IABot NAS100: perte journalière maximale atteinte (%.2f%%) - plus de trade aujourd'hui", loss);
         ulong t = FindMyPosition();
         if(t != 0)
            CloseOrQueue(t, "perte journalière maximale");
        }
     }
  }

double CurrentDrawdownPct()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(g_peakEquity <= 0.0)
      return 0.0;
   return MathMax(0.0, (g_peakEquity - eq) / g_peakEquity * 100.0);
  }

bool TradingAllowed(string &why)
  {
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED))
     {
      why = "Trading automatique désactivé dans le terminal (bouton Algo Trading)";
      return false;
     }
   if(!MQLInfoInteger(MQL_TRADE_ALLOWED))
     {
      why = "Trading non autorisé pour ce robot (cocher « Autoriser le trading algorithmique »)";
      return false;
     }
   if(!AccountInfoInteger(ACCOUNT_TRADE_ALLOWED))
     {
      why = "Trading interdit sur ce compte";
      return false;
     }
   if(!AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
     {
      why = "Robots de trading interdits par le courtier";
      return false;
     }
   ENUM_SYMBOL_TRADE_MODE mode = (ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE);
   if(mode == SYMBOL_TRADE_MODE_DISABLED || mode == SYMBOL_TRADE_MODE_CLOSEONLY)
     {
      why = "Symbole non négociable actuellement";
      return false;
     }
   if(g_ddHalt)
     {
      why = "Robot à l'arrêt (drawdown maximal atteint) - réarmer avec InpResetProtection";
      return false;
     }
   if(g_dailyHalt)
     {
      why = "Perte journalière maximale atteinte";
      return false;
     }
   return true;
  }

// nombre d'entrées du robot depuis l'ouverture de la séance (reprise après redémarrage)
int CountEntriesSince(const datetime fromSrv)
  {
   int cnt = 0;
   if(!HistorySelect(fromSrv, TimeCurrent() + 86400))
      return 0;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      if(HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol)
         continue;
      if((ulong)HistoryDealGetInteger(deal, DEAL_MAGIC) != InpMagic)
         continue;
      if((ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
         cnt++;
     }
   return cnt;
  }

//+------------------------------------------------------------------+
//| Panneau d'état                                                    |
//+------------------------------------------------------------------+
void UpdatePanel(const datetime now, const datetime ny)
  {
   if(!InpShowPanel)
      return;
   if(now - g_lastPanel < (g_isTester ? 60 : 1))
      return;
   g_lastPanel = now;
   string s = "IABot NAS100 - " + _Symbol + "\n";
   s += "Heure de New York : " + TimeToString(ny, TIME_DATE | TIME_SECONDS) + "\n";
   s += "État : " + g_status + "\n";
   if(g_dayNote != "")
      s += g_dayNote + "\n";
   if(g_ready && g_kind == 0)
     {
      s += StringFormat("Ouverture %s | veille %s | mouvement typique %.2f%%\n", DoubleToString(g_open, SymDigits()),
                        DoubleToString(g_prevClose, SymDigits()), g_dayMove * 100.0);
      if(g_lastUpper > 0.0)
         s += StringFormat("Bande : %s / %s | moyenne de séance %s\n", DoubleToString(g_lastLower, SymDigits()),
                           DoubleToString(g_lastUpper, SymDigits()), DoubleToString(g_lastAvg, SymDigits()));
      s += StringFormat("Trades du jour : %d / %d | stop %s pts\n", g_tradesToday, InpMaxTradesPerDay,
                        DoubleToString(g_slDist, SymDigits()));
     }
   s += StringFormat("Capitaux %s | drawdown %.2f%% (limite %.1f%%)\n", FmtMoney(AccountInfoDouble(ACCOUNT_EQUITY)),
                     CurrentDrawdownPct(), InpMaxDrawdownPct);
   if(g_ddHalt)
      s += "ROBOT À L'ARRÊT : drawdown maximal atteint (réarmer avec InpResetProtection)\n";
   string ex = ExecSummary();
   if(ex != "")
      s += "Exécution : " + ex + "\n";
   Comment(s);
  }

//+------------------------------------------------------------------+
//| Journée et contrôles                                              |
//+------------------------------------------------------------------+
void StartDay(const datetime day, const int elapsed)
  {
   g_day = day;
   g_openSrv = NYToServer(day + NAS_OPEN_SEC);
   g_kind = SessionKind(day);
   g_ready = false;
   g_side = 0;
   g_lastPrepTry = 0;
   g_dailyHalt = false;
   g_dailySince = 0;
   g_lastUpper = 0.0;
   g_lastLower = 0.0;
   g_lastAvg = 0.0;
   g_dayNote = "";
   g_exFileWarned = false;
   // contrôles déjà passés au démarrage : seul le plus récent sera réévalué (sortie suiveuse)
   int step = InpCheckMinutes * 60;
   int lastMark = (elapsed / step) * InpCheckMinutes;
   g_lastCheck = MathMax(0, lastMark - InpCheckMinutes);
   g_tradesToday = CountEntriesSince(g_openSrv);
   // capital de début de journée (persistant : un redémarrage ne remet pas la perte du jour à zéro)
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double key = GVGet("daykey", 0.0);
   double stored = GVGet("dayeq", 0.0);
   if(MathAbs(key - (double)day) < 0.5 && stored > 0.0)
      g_dayStartEquity = stored;
   else
     {
      g_dayStartEquity = eq;
      GVSet("daykey", (double)day);
      GVSet("dayeq", eq);
     }
  }

void ProcessCheck(const int tt, const bool anticipated, const bool late)
  {
   if(!g_ready || g_kind != 0)
      return;
   double cl = 0.0;
   double avg = 0.0;
   bool realBar = false;
   if(!SessionState(tt, anticipated, cl, avg, realBar))
      return;
   if(!late)
      ExecSampleSpread();
   int t = tt - 1;
   if(t < 0 || t >= NAS_BARS)
      return;
   double ub = g_open * (1.0 + InpBandK * g_sig[t]);
   double lb = g_open * (1.0 - InpBandK * g_sig[t]);
   g_lastUpper = ub;
   g_lastLower = lb;
   g_lastAvg = avg;

   ulong ticket = FindMyPosition();
   if(ticket != 0)
     {
      g_status = "Position suivie";
      // position ouverte à ce contrôle même (contrôle rejoué après un redémarrage) : la sortie suiveuse ne s'évalue
      // qu'à partir du contrôle suivant
      datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
      if(opened >= g_openSrv + (datetime)(tt * 60 - InpAnticipationSec - 2))
         return;
      // sortie suiveuse : le cours est repassé sous max(bande, moyenne) (achat) ou au-dessus de min(bande, moyenne) (vente)
      ENUM_POSITION_TYPE ptype = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      if(ptype == POSITION_TYPE_BUY && cl < MathMax(ub, avg))
         CloseOrQueue(ticket, "sortie suiveuse");
      else
         if(ptype == POSITION_TYPE_SELL && cl > MathMin(lb, avg))
            CloseOrQueue(ticket, "sortie suiveuse");
      return;                                    // pas de nouvelle entrée au contrôle où une position existait
     }
   if(late || !realBar)
      return;
   if(tt < InpFirstEntryMin || tt > InpLastEntryMin)
      return;
   if(g_side == 0)
     {
      g_status = "Pas de trade aujourd'hui (écart d'ouverture trop faible ou sens non autorisé)";
      return;
     }
   if(g_tradesToday >= InpMaxTradesPerDay)
     {
      g_status = "Nombre maximal de trades du jour atteint";
      return;
     }
   int want = 0;
   if(g_side > 0 && cl > ub)
      want = 1;
   else
      if(g_side < 0 && cl < lb)
         want = -1;
   if(want == 0)
     {
      g_status = "En attente : cours dans la bande de bruit";
      return;
     }
   string why = "";
   if(!TradingAllowed(why))
     {
      g_status = "Signal ignoré - " + why;
      if(why != g_lastWhy || g_day != g_lastWhyDay)   // une fois par jour et par motif : pas de journal inondé
        {
         Print("IABot NAS100: " + g_status);
         g_lastWhy = why;
         g_lastWhyDay = g_day;
        }
      return;
     }
   string msg = "";
   if(OpenPosition(want, msg))
      g_status = msg;
   else
     {
      g_status = "Signal non exécuté - " + msg;
      Print("IABot NAS100: " + g_status);
     }
  }

// Caractéristiques du contrat chez ce courtier, affichées une fois : elles changent d'un courtier à l'autre
// (valeur du point, lot minimal, niveau de stops), et c'est d'elles que dépend la taille des positions.
void PrintContract()
  {
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(bid <= 0.0)
      return;
   g_contractShown = true;
   double perPoint = LossPerLot(ORDER_TYPE_BUY, bid, bid - 1.0) - MathMax(InpCommissionPerLot, 0.0);
   long em = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_EXEMODE);
   string exec = "bourse";
   if(em == SYMBOL_TRADE_EXECUTION_MARKET)
      exec = "au marché";
   if(em == SYMBOL_TRADE_EXECUTION_INSTANT)
      exec = "instantanée";
   if(em == SYMBOL_TRADE_EXECUTION_REQUEST)
      exec = "sur demande";
   PrintFormat("IABot NAS100: contrat %s - 1 point d'indice sur 1 lot = %s | lot minimal %s, pas %s | niveau de stops %d point(s) | exécution %s",
               _Symbol, (perPoint > 0.0 ? FmtMoney(perPoint) : "inconnu"),
               DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), VolumeDigits()),
               DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), VolumeDigits()),
               (int)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL), exec);
   string up = _Symbol;
   StringToUpper(up);
   if(StringFind(up, "NAS") < 0 && StringFind(up, "TEC") < 0 && StringFind(up, "US100") < 0 && StringFind(up, "NDX") < 0
      && StringFind(up, "NQ") < 0)
      Print("IABot NAS100: ATTENTION - ce symbole ne ressemble pas à un Nasdaq 100. Le robot n'a été étudié que sur cet indice.");
  }

void Heartbeat()
  {
   datetime now = TimeCurrent();
   if(now <= 0)
      return;
   RefreshAutoOffset();
   UpdateProtections();
   if(!g_contractShown)
      PrintContract();

   datetime ny = ToNY(now);
   datetime day = DayStart(ny);
   int elapsed = (int)(ny - day) - NAS_OPEN_SEC;          // secondes depuis 09:30 (New York)
   int exitDue = InpExitMin * 60 - InpAnticipationSec;

   // une position du robot ne doit exister qu'en séance : hors horaires ou d'un autre jour, elle est soldée
   ulong ticket = FindMyPosition();
   if(ticket != 0)
     {
      TrackPosition(ticket);
      datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
      bool stale = (DayStart(ToNY(opened)) != day) || elapsed < 0 || elapsed >= exitDue;
      if(stale && now - g_lastCloseTry >= 2)
        {
         g_lastCloseTry = now;
         ClosePosition(ticket, (elapsed >= exitDue && elapsed < 6 * 3600 + 1800) ? "sortie horaire" : "position hors séance");
        }
      else
         if(g_closePending && now - g_lastCloseTry >= 2)
           {
            g_lastCloseTry = now;
            if(ClosePosition(ticket, g_closeWhy))
               g_closePending = false;
           }
     }
   else
     {
      g_closePending = false;
      if(g_trkTicket != 0)
         ExecBrokerClose();
     }
   if(elapsed < 0 || elapsed >= 7 * 3600)
     {
      if(day != g_day)
         g_status = "En attente de l'ouverture de New York (09:30)";
      UpdatePanel(now, ny);
      return;
     }
   if(day != g_day)
      StartDay(day, elapsed);
   if(!g_ready && now - g_lastPrepTry >= 5)
     {
      g_lastPrepTry = now;
      PrepareDay();
      if(!g_ready)
         g_status = g_dayNote;
     }

   // contrôles : décision prise InpAnticipationSec secondes avant l'heure pile (ou au premier tick suivant)
   int lastCheckMin = ((InpExitMin - 1) / InpCheckMinutes) * InpCheckMinutes;
   while(true)
     {
      int nextTT = g_lastCheck + InpCheckMinutes;
      if(nextTT > lastCheckMin)
         break;
      int mark = nextTT * 60;
      if(elapsed < mark - InpAnticipationSec)
         break;
      bool anticipated = (elapsed < mark);
      bool late = (elapsed >= mark + 60);
      ProcessCheck(nextTT, anticipated, late);
      g_lastCheck = nextTT;
     }
   UpdatePanel(now, ny);
  }

//+------------------------------------------------------------------+
//| Événements                                                        |
//+------------------------------------------------------------------+
bool ValidateInputs()
  {
   bool ok = true;
   if(InpBandK <= 0.0 || InpBandK > 5.0)
     {
      Print("IABot NAS100: InpBandK doit être compris entre 0 et 5");
      ok = false;
     }
   if(InpNoiseDays < 5 || InpNoiseDays > 120)
     {
      Print("IABot NAS100: InpNoiseDays doit être compris entre 5 et 120");
      ok = false;
     }
   if(InpGapMin < 0.0)
     {
      Print("IABot NAS100: InpGapMin doit être positif ou nul");
      ok = false;
     }
   if(InpStopMult <= 0.0)
     {
      Print("IABot NAS100: InpStopMult doit être strictement positif (le stop est obligatoire)");
      ok = false;
     }
   if(InpTargetMult < 0.0)
     {
      Print("IABot NAS100: InpTargetMult doit être positif ou nul");
      ok = false;
     }
   if(InpMaxTradesPerDay < 1 || InpMaxTradesPerDay > 10)
     {
      Print("IABot NAS100: InpMaxTradesPerDay doit être compris entre 1 et 10");
      ok = false;
     }
   if(InpCheckMinutes < 1 || InpCheckMinutes > 120)
     {
      Print("IABot NAS100: InpCheckMinutes doit être compris entre 1 et 120");
      ok = false;
     }
   if(InpExitMin < 30 || InpExitMin > 389 || InpLastEntryMin >= InpExitMin || InpFirstEntryMin < 1 || InpFirstEntryMin > InpLastEntryMin)
     {
      Print("IABot NAS100: horaires incohérents (1 <= première entrée <= dernière entrée < sortie <= 389)");
      ok = false;
     }
   if(InpAnticipationSec < 0 || InpAnticipationSec > 30)
     {
      Print("IABot NAS100: InpAnticipationSec doit être compris entre 0 et 30 secondes");
      ok = false;
     }
   if(InpRiskMode != RISK_FIXED_LOT && (InpRiskPercent <= 0.0 || InpRiskPercent > 5.0))
     {
      Print("IABot NAS100: InpRiskPercent doit être compris entre 0 et 5 % par trade");
      ok = false;
     }
   if(InpRiskMode == RISK_FIXED_LOT && InpFixedLot <= 0.0)
     {
      Print("IABot NAS100: InpFixedLot doit être strictement positif");
      ok = false;
     }
   if(InpMaxLot <= 0.0 || InpMaxDailyLossPct < 0.0 || InpMaxDrawdownPct < 0.0 || InpMaxSpreadPctStop < 0.0 || InpMaxSlipPctStop < 0.0)
     {
      Print("IABot NAS100: paramètres de risque invalides (valeurs négatives)");
      ok = false;
     }
   if(InpNYOffsetHours < 0 || InpNYOffsetHours > 16 || InpGMTOffsetWinter < -12 || InpGMTOffsetWinter > 14)
     {
      Print("IABot NAS100: décalages horaires invalides");
      ok = false;
     }
   return ok;
  }

int OnInit()
  {
   if(!ValidateInputs())
      return INIT_PARAMETERS_INCORRECT;
   g_isTester = (MQLInfoInteger(MQL_TESTER) != 0);
   g_filling = DetectFilling();
   g_gvPrefix = "IABN_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString((long)InpMagic) + "_";
   g_clock = InpServerClock;
   if(g_clock == CLOCK_AUTO && g_isTester)
      g_clock = CLOCK_NY_PLUS;                    // le testeur ne connaît pas l'heure GMT réelle
   g_autoOffset = InpNYOffsetHours * 3600;
   g_autoLastCheck = 0;
   ArrayResize(g_sig, NAS_BARS);
   ArrayResize(g_sum, NAS_BARS);
   ArrayResize(g_closes, NAS_BARS);
   ArrayInitialize(g_sig, 0.0);
   ArrayInitialize(g_exN, 0);
   ArrayInitialize(g_exSlipSum, 0.0);
   ArrayInitialize(g_exSlipMax, 0.0);
   g_exSpreadN = 0;
   g_exSpreadSum = 0.0;
   g_exSpreadMax = 0.0;
   g_exDelayN = 0;
   g_exDelaySum = 0.0;
   g_trkTicket = 0;
   g_trkLostAt = 0;
   g_exFileWarned = false;
   g_contractShown = false;
   if(g_isTester && ExecJournalOn())
      FileDelete(ExecFileName());            // au testeur, chaque test repart d'un journal vide
   ParseSkipDates();

   if(InpResetProtection)
     {
      GVDel("halt");
      GVDel("peak");
      Print("IABot NAS100: protection drawdown réarmée");
     }
   g_ddHalt = (GVGet("halt", 0.0) > 0.5);
   g_peakReady = false;
   InitPeakEquity();
   g_day = 0;
   g_lastPanel = 0;
   RefreshAutoOffset();

   PrintFormat("IABot NAS100: démarré sur %s | k=%.2f mémoire=%d séances écart>=%.2f stop=%.2f objectif=%.2f | %d trade(s)/jour | risque %.2f%% | décision %d s avant l'heure pile",
               _Symbol, InpBandK, InpNoiseDays, InpGapMin, InpStopMult, InpTargetMult, InpMaxTradesPerDay,
               (InpRiskMode == RISK_FIXED_LOT ? 0.0 : InpRiskPercent), InpAnticipationSec);
   if(g_ddHalt)
      Print("IABot NAS100: ATTENTION - robot à l'arrêt (drawdown maximal atteint précédemment). Réglez InpResetProtection sur true pour reprendre.");
   if(!g_isTester)
      EventSetTimer(1);
   g_status = "En attente de l'ouverture de New York (09:30)";
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(g_peakEquity > 0.0)
      GVSet("peak", g_peakEquity);
   Comment("");
   string ex = ExecSummary();
   if(ex != "")
      Print("IABot NAS100: exécution mesurée - " + ex);
   PrintFormat("IABot NAS100: arrêté (raison %d)", reason);
  }

void OnTimer()
  {
   Heartbeat();
  }

void OnTick()
  {
   Heartbeat();
  }

//+------------------------------------------------------------------+
//| Testeur : critère d'optimisation et export des trades             |
//+------------------------------------------------------------------+
void ExportTrades()
  {
   if(!HistorySelect(0, TimeCurrent() + 86400))
      return;
   string name = "IABot_NAS100_trades.csv";
   int h = FileOpen(name, FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ',');
   if(h == INVALID_HANDLE)
     {
      PrintFormat("IABot NAS100: export impossible (%s), erreur %d", name, GetLastError());
      return;
     }
   FileWrite(h, "close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl");
   int total = HistoryDealsTotal();
   // commission d'entrée par position
   ulong ids[];
   double comm[];
   ArrayResize(ids, 0);
   ArrayResize(comm, 0);
   int rows = 0;
   for(int i = 0; i < total; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      if(HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol)
         continue;
      if((ulong)HistoryDealGetInteger(deal, DEAL_MAGIC) != InpMagic)
         continue;
      ENUM_DEAL_ENTRY entry = (ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY);
      ulong pid = (ulong)HistoryDealGetInteger(deal, DEAL_POSITION_ID);
      double c = HistoryDealGetDouble(deal, DEAL_COMMISSION) + HistoryDealGetDouble(deal, DEAL_FEE);
      if(entry == DEAL_ENTRY_IN)
        {
         int k = ArraySize(ids);
         ArrayResize(ids, k + 1, 1024);
         ArrayResize(comm, k + 1, 1024);
         ids[k] = pid;
         comm[k] = c;
         continue;
        }
      if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_OUT_BY)
         continue;
      double cin = 0.0;
      for(int k = ArraySize(ids) - 1; k >= 0; k--)
         if(ids[k] == pid)
           {
            cin = comm[k];
            comm[k] = 0.0;
            break;
           }
      double gross = HistoryDealGetDouble(deal, DEAL_PROFIT);
      double swap = HistoryDealGetDouble(deal, DEAL_SWAP);
      double commission = c + cin;
      ENUM_DEAL_TYPE dtype = (ENUM_DEAL_TYPE)HistoryDealGetInteger(deal, DEAL_TYPE);
      datetime ct = (datetime)HistoryDealGetInteger(deal, DEAL_TIME);
      FileWrite(h, TimeToString(ct, TIME_DATE | TIME_SECONDS), (dtype == DEAL_TYPE_SELL ? "BUY" : "SELL"),
                DoubleToString(HistoryDealGetDouble(deal, DEAL_VOLUME), 2), DoubleToString(gross, 2),
                DoubleToString(commission, 2), DoubleToString(swap, 2), DoubleToString(gross + commission + swap, 2));
      rows++;
     }
   FileClose(h);
   PrintFormat("IABot NAS100: %d trades exportés dans le dossier commun (%s)", rows, name);
  }

double OnTester()
  {
   if(InpExportTrades)
      ExportTrades();
   double trades = TesterStatistics(STAT_TRADES);
   double profit = TesterStatistics(STAT_PROFIT);
   double pf = TesterStatistics(STAT_PROFIT_FACTOR);
   double ddPct = TesterStatistics(STAT_EQUITY_DDREL_PERCENT);
   if(trades < 30.0 || profit <= 0.0)
      return 0.0;
   // récompense la régularité : profit factor, nombre de trades et faible drawdown
   return (pf - 1.0) * MathSqrt(trades) * (100.0 - MathMin(ddPct, 99.0)) / 100.0;
  }
//+------------------------------------------------------------------+
