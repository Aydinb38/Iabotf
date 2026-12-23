//+------------------------------------------------------------------+
//|                                                    IABot_OPR.mq5 |
//|      Robot de trading autonome : OPR dynamique sur indice US     |
//|                                                                  |
//|  OPR = « Opening Range » : le range d'ouverture de Wall Street   |
//|  (09h30 New York = 15h30 Paris). Le robot trade la cassure de ce |
//|  range sur le Nasdaq 100 (US100 / USTEC / NAS100 selon courtier).|
//|                                                                  |
//|  Méthode retenue après test de l'OPR classique (range figé       |
//|  15h30-15h45) : l'OPR dynamique. Le range part du cours          |
//|  d'ouverture et s'élargit au fil de la séance de la distance que |
//|  le prix a parcourue en moyenne, à la même heure, pendant les    |
//|  dernières séances (Zarattini, Aziz & Barbon 2024, dans l'esprit |
//|  de l'« opening range breakout » d'origine de Toby Crabel).      |
//|   - à l'intérieur de la zone : bruit, aucun trade ;              |
//|   - clôture au-dessus : achat ; clôture en dessous : vente ;     |
//|   - décisions toutes les 30 minutes sur bougie clôturée, de      |
//|     10h00 à 15h30 New York (16h00 à 21h30 Paris) ;               |
//|   - sortie quand le prix revient dans la zone ou repasse son     |
//|     prix moyen de séance ; tout est fermé avant la clôture ;     |
//|   - taille de position ajustée à la volatilité du moment ;       |
//|     stop de protection chez le courtier sur chaque position.     |
//|                                                                  |
//|  Le robot apprend seul : zone de bruit et volatilité sont        |
//|  recalculées chaque jour à partir des dernières séances.         |
//|  À placer sur un graphique M5 de l'indice. Aucune position n'est |
//|  gardée la nuit. Calendrier de Wall Street intégré (jours        |
//|  fériés, demi-séances, heure d'été).                             |
//+------------------------------------------------------------------+
#property copyright   "IABot"
#property version     "1.00"
#property description "Robot autonome OPR dynamique sur indice US (Nasdaq 100) : cassure du range d'ouverture de Wall Street,"
#property description "zone de bruit apprise sur les dernières séances, décisions toutes les 30 minutes sur bougie clôturée,"
#property description "sortie suiveuse, taille selon la volatilité, stop de protection, aucune position gardée la nuit."

//+------------------------------------------------------------------+
//| Constantes : séance de Wall Street en heure de New York           |
//+------------------------------------------------------------------+
#define NY_OPEN_MIN   570      // 09h30 : ouverture (15h30 à Paris)
#define NY_CLOSE_MIN  960      // 16h00 : clôture
#define NY_EARLY_MIN  780      // 13h00 : clôture des demi-séances
#define VOL_DAYS      14       // rendements journaliers utilisés pour la volatilité

//+------------------------------------------------------------------+
//| Enumerations                                                      |
//+------------------------------------------------------------------+
enum ENUM_OPR_MODE
  {
   OPR_MODE_DYNAMIC = 0, // OPR dynamique : range d'ouverture adaptatif (recommandé)
   OPR_MODE_CLASSIC = 1  // OPR classique : range figé des premières minutes (comparaison)
  };

enum ENUM_OPR_EXIT
  {
   OPR_EXIT_NONE     = 0, // Aucune : position gardée jusqu'à la fin de séance
   OPR_EXIT_BAND     = 1, // Retour à l'intérieur de la borne cassée
   OPR_EXIT_AVERAGE  = 2, // Retour derrière le prix moyen de la séance
   OPR_EXIT_BOTH     = 3, // La plus serrée des deux (recommandé)
   OPR_EXIT_OPPOSITE = 4  // Cassure de la borne opposée
  };

enum ENUM_OPR_DIRECTION
  {
   OPR_DIR_BOTH  = 0, // Achats et ventes
   OPR_DIR_LONG  = 1, // Achats uniquement
   OPR_DIR_SHORT = 2  // Ventes uniquement
  };

enum ENUM_RISK_MODE
  {
   RISK_PCT_BALANCE = 0, // Solde du compte
   RISK_PCT_EQUITY  = 1, // Fonds propres (equity)
   RISK_FIXED_LOT   = 2  // Lot fixe
  };

enum ENUM_RISK_PROFILE
  {
   RISK_PROFILE_PRUDENT  = 0, // Prudent : volatilité visée 1 % par jour, exposition max x2
   RISK_PROFILE_BALANCED = 1, // Équilibré : volatilité visée 2 % par jour, exposition max x4
   RISK_PROFILE_DYNAMIC  = 2, // Dynamique : volatilité visée 3 % par jour, exposition max x6
   RISK_PROFILE_MAXIMUM  = 3  // Maximum : volatilité visée 4 % par jour, exposition max x8
  };

enum ENUM_DST_RULE
  {
   DST_RULE_US   = 0, // Américaine (serveur = New York + 7 h, cas le plus courant)
   DST_RULE_EU   = 1, // Européenne
   DST_RULE_NONE = 2  // Aucune (décalage GMT fixe toute l'année)
  };

//+------------------------------------------------------------------+
//| Parametres                                                        |
//+------------------------------------------------------------------+
input group "=== Général ==="
input ulong               InpMagic              = 26111604;            // Numéro magique (identifiant des trades du robot)
input string              InpTradeComment       = "IABot_OPR";         // Commentaire des ordres

input group "=== Stratégie OPR ==="
input ENUM_OPR_MODE       InpMode               = OPR_MODE_DYNAMIC;    // Méthode
input int                 InpLookbackDays       = 14;                  // OPR dynamique : nombre de séances apprises
input double              InpBandMult           = 1.0;                 // OPR dynamique : largeur de la zone (x mouvement moyen)
input bool                InpUseGap             = true;                // OPR dynamique : zone ancrée sur l'ouverture et la clôture de la veille
input int                 InpRangeMinutes       = 15;                  // OPR classique : durée du range d'ouverture (minutes)
input int                 InpFirstDecisionMin   = 30;                  // Première décision : minutes après l'ouverture (30 = 16h00 Paris)
input int                 InpStepMin            = 30;                  // Minutes entre deux décisions
input int                 InpNoEntryLastMin     = 0;                   // Pas de nouvelle entrée dans les X dernières minutes (0 = sans limite)
input int                 InpFlatBeforeCloseMin = 5;                   // Tout fermer X minutes avant la clôture de Wall Street
input ENUM_OPR_EXIT       InpExitMode           = OPR_EXIT_BOTH;       // Sortie suiveuse (vérifiée à chaque décision)
input bool                InpEntryNeedsAvg      = true;                // Entrée : prix du bon côté du prix moyen de séance
input ENUM_OPR_DIRECTION  InpDirection          = OPR_DIR_BOTH;        // Sens des trades
input int                 InpMaxTradesPerDay    = 0;                   // Trades max par jour (0 = illimité)
input int                 InpDecisionWindowSec  = 60;                  // Délai max pour exécuter une décision (secondes)

input group "=== Gestion du risque ==="
input ENUM_RISK_MODE      InpRiskMode           = RISK_PCT_BALANCE;    // Capital de référence pour la taille
input ENUM_RISK_PROFILE   InpRiskProfile        = RISK_PROFILE_BALANCED; // Profil de risque
input double              InpVolTargetPct       = 0.0;                 // Volatilité journalière visée en % (0 = selon le profil)
input double              InpMaxLeverage        = 0.0;                 // Exposition max en multiple du capital (0 = selon le profil)
input double              InpStopVolMult        = 1.0;                 // Stop de protection = x volatilité journalière (0 = aucun, déconseillé)
input double              InpFixedLot           = 0.10;                // Lot fixe (mode lot fixe)
input double              InpMaxLot             = 500.0;               // Lot maximum
input double              InpMaxDailyLossPct    = -1.0;                // Perte journalière max en % (-1 = selon le profil, 0 = off)
input bool                InpCloseOnDailyLoss   = true;                // Fermer la position si la perte journalière est atteinte
input double              InpMaxDrawdownPct     = -1.0;                // Drawdown max depuis le sommet en % (-1 = selon le profil, 0 = off)
input bool                InpCloseOnMaxDD       = true;                // Fermer la position si le drawdown max est atteint
input bool                InpResetProtection    = false;               // Réarmer le robot après un arrêt drawdown
input double              InpMaxSpreadPct       = 0.05;                // Spread max à l'entrée en % du prix (0 = off)
input double              InpMaxSlippagePct     = 0.03;                // Glissement max accepté en % du prix

input group "=== Horaires ==="
input bool                InpAutoGMT            = true;                // Détecter le décalage GMT du serveur (compte réel ou démo)
input int                 InpServerGMTWinter    = 2;                   // Décalage GMT du serveur en hiver (testeur ou réglage manuel)
input ENUM_DST_RULE       InpServerDST          = DST_RULE_US;         // Heure d'été appliquée par le serveur du courtier
input string              InpExtraHolidays      = "";                  // Jours fermés supplémentaires (AAAA.MM.JJ séparés par ;)

input group "=== Affichage ==="
input bool                InpShowPanel          = true;                // Afficher le panneau d'information
input bool                InpVerboseLog         = false;               // Journal détaillé (une ligne par décision)

//+------------------------------------------------------------------+
//| Variables globales                                                |
//+------------------------------------------------------------------+
bool     g_isTester        = false;
bool     g_isHedging       = true;
ENUM_ORDER_TYPE_FILLING g_filling = ORDER_FILLING_FOK;
string   g_gvPrefix        = "";

// horloge
int      g_winterOffsetSec = 7200;    // décalage GMT du serveur en hiver (secondes)
bool     g_offsetKnown     = false;   // décalage mesuré sur le serveur (hors testeur)
datetime g_clockServerDay  = 0;       // jour serveur pour lequel le décalage New York est calculé
int      g_nyShiftSec      = -25200;  // heure de New York = heure serveur + ce décalage
datetime g_extraHolidays[];           // jours fermés ajoutés par l'utilisateur (minuit)

// séance du jour (heure de New York)
datetime g_nyDay           = 0;       // jour en cours (minuit, horloge de New York)
int      g_closeMin        = 0;       // minute de clôture de la séance (0 = marché fermé)
int      g_flatMin         = 0;       // minute à partir de laquelle tout est fermé
datetime g_openServer      = 0;       // heure serveur de l'ouverture de Wall Street
bool     g_sessionReady    = false;   // niveaux du jour calculés
bool     g_sessionInvalid  = false;   // séance inexploitable : aucune décision aujourd'hui
datetime g_lastPrepareTry  = 0;
int      g_histCount       = 0;       // séances précédentes trouvées dans l'historique
double   g_sessOpen        = 0.0;     // cours d'ouverture de la séance
double   g_prevClose       = 0.0;     // clôture de la séance précédente
double   g_dailyVol        = 0.0;     // volatilité journalière (écart-type des rendements)
double   g_bandHi          = 0.0;     // ancre haute de la zone
double   g_bandLo          = 0.0;     // ancre basse de la zone
int      g_nMarks          = 0;       // nombre de repères de décision de la séance
double   g_sigma[];                   // mouvement moyen appris depuis l'ouverture, par repère (-1 = indisponible)
bool     g_rangeTried      = false;   // OPR classique : range calculé (ou tentative faite)
bool     g_rangeReady      = false;
double   g_rangeHigh       = 0.0;
double   g_rangeLow        = 0.0;
double   g_avgSum          = 0.0;     // prix moyen de séance : somme des prix typiques M1
int      g_avgCount        = 0;
datetime g_avgThrough      = 0;       // dernière bougie M1 comptée
int      g_markDone        = -1;      // dernier repère traité (minute de New York)
int      g_blockLogMark    = -1;      // dernier repère dont le blocage d'un signal a été journalisé
int      g_lastMark        = -1;      // dernier repère évalué (affichage)
double   g_lastUB          = 0.0;
double   g_lastLB          = 0.0;
double   g_lastAvg         = 0.0;
double   g_lastClose       = 0.0;

// positions
bool     g_hadPosition     = false;
bool     g_exitPending     = false;   // une sortie décidée n'a pas pu être exécutée : nouvel essai
datetime g_noStopDay       = 0;       // jour où le courtier a refusé le stop de protection : plus d'entrée ce jour-là
int      g_fillCount       = 0;       // exécutions mesurées (entrées et sorties), mémorisées d'un lancement à l'autre
double   g_fillSpreadBp    = 0.0;     // somme des écarts achat-vente constatés à l'exécution (points de base)
double   g_fillSlipBp      = 0.0;     // somme des glissements (prix obtenu moins bon que le prix demandé = positif)
datetime g_lastCloseTry    = 0;

// compte
datetime g_dayStart        = 0;       // journée en cours des limites journalières (minuit, horloge de New York)
datetime g_dayStartServer  = 0;       // la même, en heure du serveur
double   g_dayStartBalance = 0.0;
bool     g_dailyHalt       = false;
bool     g_ddHalt          = false;
double   g_peakEquity      = 0.0;
double   g_peakSaved       = 0.0;
bool     g_peakReady       = false;
int      g_tradesToday     = 0;
double   g_closedPLToday   = 0.0;
double   g_monthPL         = 0.0;
double   g_prevMonthPL     = 0.0;
int      g_monthTrades     = 0;

string   g_status          = "Initialisation";
uint     g_lastPanelMs     = 0;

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

// distance minimale (prix) imposée par le courtier entre le prix et le stop
double StopsMinDistance()
  {
   long lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   return (double)(lvl + 1) * SymPoint();
  }

string FmtMoney(const double v)
  {
   return DoubleToString(v, 2) + " " + AccountInfoString(ACCOUNT_CURRENCY);
  }

string FmtPrice(const double v)
  {
   return DoubleToString(v, SymDigits());
  }

//+------------------------------------------------------------------+
//| Outils : temps                                                    |
//+------------------------------------------------------------------+
datetime DayStart(const datetime t)
  {
   return t - (t % 86400);
  }

int SecondOfDay(const datetime t)
  {
   return (int)(t % 86400);
  }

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

int DaysInMonth(const int year, const int month)
  {
   if(month == 2)
      return (((year % 4 == 0) && (year % 100 != 0)) || (year % 400 == 0)) ? 29 : 28;
   if(month == 4 || month == 6 || month == 9 || month == 11)
      return 30;
   return 31;
  }

// jour (du mois) du n-ième jour de semaine `dow` du mois (0 = dimanche ... 6 = samedi)
int NthWeekdayDay(const int year, const int month, const int dow, const int n)
  {
   int first = DowOf(MakeDate(year, month, 1));
   return 1 + ((dow - first + 7) % 7) + 7 * (n - 1);
  }

// jour (du mois) du dernier jour de semaine `dow` du mois
int LastWeekdayDay(const int year, const int month, const int dow)
  {
   int last = DaysInMonth(year, month);
   int lastDow = DowOf(MakeDate(year, month, last));
   return last - ((lastDow - dow + 7) % 7);
  }

// heure d'été américaine : du 2e dimanche de mars au 1er dimanche de novembre
bool IsUSDST(const datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   if(dt.mon < 3 || dt.mon > 11)
      return false;
   if(dt.mon > 3 && dt.mon < 11)
      return true;
   if(dt.mon == 3)
      return dt.day >= NthWeekdayDay(dt.year, 3, 0, 2);
   return dt.day < NthWeekdayDay(dt.year, 11, 0, 1);
  }

// heure d'été européenne : du dernier dimanche de mars au dernier dimanche d'octobre
bool IsEUDST(const datetime t)
  {
   MqlDateTime dt;
   TimeToStruct(t, dt);
   if(dt.mon < 3 || dt.mon > 10)
      return false;
   if(dt.mon > 3 && dt.mon < 10)
      return true;
   if(dt.mon == 3)
      return dt.day >= LastWeekdayDay(dt.year, 3, 0);
   return dt.day < LastWeekdayDay(dt.year, 10, 0);
  }

// heure d'été du serveur du courtier, selon la règle choisie
bool ServerDST(const datetime serverTime)
  {
   if(InpServerDST == DST_RULE_US)
      return IsUSDST(serverTime);
   if(InpServerDST == DST_RULE_EU)
      return IsEUDST(serverTime);
   return false;
  }

// décalage (secondes) entre l'heure du serveur et GMT à une date donnée
int ServerGMTOffsetSec(const datetime serverTime)
  {
   return g_winterOffsetSec + (ServerDST(serverTime) ? 3600 : 0);
  }

// heure de New York (horloge murale) correspondant à une heure serveur
datetime ServerToNY(const datetime serverTime)
  {
   datetime gmt = serverTime - ServerGMTOffsetSec(serverTime);
   datetime est = gmt - 18000;
   return est + (IsUSDST(est) ? 3600 : 0);
  }

// heure serveur correspondant à une heure de New York (horloge murale)
datetime NYToServer(const datetime nyTime)
  {
   datetime gmt = nyTime + 18000 - (IsUSDST(nyTime) ? 3600 : 0);
   datetime approx = gmt + g_winterOffsetSec;
   return gmt + ServerGMTOffsetSec(approx);
  }

// "HHhMM" pour une minute de la journée
string FmtMinute(const int minuteOfDay)
  {
   return StringFormat("%02dh%02d", minuteOfDay / 60, minuteOfDay % 60);
  }

// mesure le décalage GMT du serveur (compte réel ou démo) ou applique le réglage manuel (testeur)
void UpdateWinterOffset()
  {
   if(g_isTester || !InpAutoGMT)
     {
      g_winterOffsetSec = InpServerGMTWinter * 3600;
      return;
     }
   datetime srv = TimeTradeServer();
   datetime gmt = TimeGMT();
   if(srv <= 0 || gmt <= 0)
      return;
   long diff = (long)(srv - gmt);
   int measured = (int)(MathRound((double)diff / 1800.0) * 1800.0);
   if(measured < -43200 || measured > 50400)
      return;                          // horloge incohérente : on garde le réglage précédent
   int winter = measured - (ServerDST(srv) ? 3600 : 0);
   if(!g_offsetKnown || winter != g_winterOffsetSec)
      PrintFormat("IABot: serveur du courtier à GMT%+.1f h actuellement (GMT%+.1f h en hiver)",
                  (double)measured / 3600.0, (double)winter / 3600.0);
   g_winterOffsetSec = winter;
   g_offsetKnown = true;
  }

// décalage New York - serveur, recalculé une fois par jour serveur
void RefreshClock(const datetime now)
  {
   datetime sd = DayStart(now);
   if(sd == g_clockServerDay)
      return;
   g_clockServerDay = sd;
   UpdateWinterOffset();
   g_nyShiftSec = (int)(ServerToNY(now) - now);
  }

//+------------------------------------------------------------------+
//| Calendrier de Wall Street (règles du NYSE / Nasdaq)               |
//+------------------------------------------------------------------+
// un jour férié tombant un samedi est chômé le vendredi, un dimanche le lundi
datetime ObservedHoliday(const datetime day)
  {
   int dow = DowOf(day);
   if(dow == 6)
      return day - 86400;
   if(dow == 0)
      return day + 86400;
   return day;
  }

// dimanche de Pâques (calendrier grégorien)
datetime EasterSunday(const int year)
  {
   int a = year % 19;
   int b = year / 100;
   int c = year % 100;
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
   int day = (h + l - 7 * m + 114) % 31 + 1;
   return MakeDate(year, month, day);
  }

// jour sans séance à Wall Street (hors week-end) ; `day` = minuit du jour de New York
bool IsUSMarketHoliday(const datetime day)
  {
   int y = YearOf(day);
   // Nouvel An (un 1er janvier tombant un samedi n'est pas chômé)
   datetime newYear = MakeDate(y, 1, 1);
   if(DowOf(newYear) != 6 && day == ObservedHoliday(newYear))
      return true;
   if(day == MakeDate(y, 1, NthWeekdayDay(y, 1, 1, 3)))      // Martin Luther King : 3e lundi de janvier
      return true;
   if(day == MakeDate(y, 2, NthWeekdayDay(y, 2, 1, 3)))      // Presidents' Day : 3e lundi de février
      return true;
   if(day == EasterSunday(y) - 2 * 86400)                    // Vendredi saint
      return true;
   if(day == MakeDate(y, 5, LastWeekdayDay(y, 5, 1)))        // Memorial Day : dernier lundi de mai
      return true;
   if(y >= 2022 && day == ObservedHoliday(MakeDate(y, 6, 19)))   // Juneteenth (depuis 2022)
      return true;
   if(day == ObservedHoliday(MakeDate(y, 7, 4)))             // Fête nationale
      return true;
   if(day == MakeDate(y, 9, NthWeekdayDay(y, 9, 1, 1)))      // Labor Day : 1er lundi de septembre
      return true;
   if(day == MakeDate(y, 11, NthWeekdayDay(y, 11, 4, 4)))    // Thanksgiving : 4e jeudi de novembre
      return true;
   if(day == ObservedHoliday(MakeDate(y, 12, 25)))           // Noël
      return true;
   // fermetures exceptionnelles passées (ouragan Sandy, journées de deuil national)
   if(day == MakeDate(2012, 10, 29) || day == MakeDate(2012, 10, 30) || day == MakeDate(2018, 12, 5) || day == MakeDate(2025, 1, 9))
      return true;
   for(int n = 0; n < ArraySize(g_extraHolidays); n++)
      if(g_extraHolidays[n] == day)
         return true;
   return false;
  }

// demi-séance (clôture à 13h00) : lendemain de Thanksgiving, veille de Noël, veille de la fête nationale
bool IsUSEarlyClose(const datetime day)
  {
   int y = YearOf(day);
   if(day == MakeDate(y, 11, NthWeekdayDay(y, 11, 4, 4)) + 86400)
      return true;
   datetime eve = MakeDate(y, 12, 24);
   int dowEve = DowOf(eve);
   if(day == eve && dowEve >= 1 && dowEve <= 4)              // du lundi au jeudi
      return true;
   datetime july4 = MakeDate(y, 7, 4);
   int dow4 = DowOf(july4);
   if(dow4 >= 2 && dow4 <= 5 && day == july4 - 86400)        // 4 juillet du mardi au vendredi : le 3 ferme à 13h
      return true;
   return false;
  }

// minute de clôture de la séance (heure de New York) : 0 = fermé, 780 = demi-séance, 960 = séance normale
int SessionCloseMinute(const datetime nyDay)
  {
   int dow = DowOf(nyDay);
   if(dow == 0 || dow == 6)
      return 0;
   if(IsUSMarketHoliday(nyDay))
      return 0;
   if(IsUSEarlyClose(nyDay))
      return NY_EARLY_MIN;
   return NY_CLOSE_MIN;
  }

// lit la liste des jours fermés supplémentaires saisie par l'utilisateur
void LoadExtraHolidays()
  {
   ArrayResize(g_extraHolidays, 0);
   string txt = InpExtraHolidays;
   StringReplace(txt, " ", "");
   StringReplace(txt, ",", ";");
   StringReplace(txt, "-", ".");
   StringReplace(txt, "/", ".");
   if(StringLen(txt) == 0)
      return;
   string parts[];
   int n = StringSplit(txt, ';', parts);
   for(int i = 0; i < n; i++)
     {
      if(StringLen(parts[i]) == 0)
         continue;
      string f[];
      int nf = StringSplit(parts[i], '.', f);
      int y = (nf == 3) ? (int)StringToInteger(f[0]) : 0;
      int mo = (nf == 3) ? (int)StringToInteger(f[1]) : 0;
      int d = (nf == 3) ? (int)StringToInteger(f[2]) : 0;
      if(y < 2000 || y > 2100 || mo < 1 || mo > 12 || d < 1 || d > DaysInMonth(y, mo))
        {
         PrintFormat("IABot: jour fermé illisible ignoré : '%s' (format attendu AAAA.MM.JJ)", parts[i]);
         continue;
        }
      int sz = ArraySize(g_extraHolidays);
      ArrayResize(g_extraHolidays, sz + 1);
      g_extraHolidays[sz] = MakeDate(y, mo, d);
     }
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
   return ((ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic);
  }

int CountMyPositions()
  {
   int count = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      count++;
     }
   return count;
  }

int CountSymbolPositions()
  {
   int count = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol)
         count++;
     }
   return count;
  }

// position du robot la plus récente : ticket et sens (+1 achat, -1 vente)
bool FindMyPosition(ulong &ticket, int &dir)
  {
   ticket = 0;
   dir = 0;
   long bestTime = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      long tm = PositionGetInteger(POSITION_TIME_MSC);
      if(ticket == 0 || tm >= bestTime)
        {
         ticket = t;
         bestTime = tm;
         dir = ((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
        }
     }
   return (ticket != 0);
  }

//+------------------------------------------------------------------+
//| Compte / historique                                               |
//+------------------------------------------------------------------+
// trades et résultat clôturé du jour (journée de New York)
void ComputeTodayStats()
  {
   g_tradesToday = 0;
   g_closedPLToday = 0.0;
   if(!HistorySelect(g_dayStartServer, TimeCurrent() + 86400))
      return;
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
      g_closedPLToday += HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_COMMISSION)
                         + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_FEE);
      if((ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
         g_tradesToday++;
     }
  }

// La "journée" des limites (perte max, nombre de trades) est celle de New York : une séance = un jour, quel que soit
// le fuseau horaire du serveur du courtier.
void UpdateDayAnchor(const datetime now)
  {
   datetime ny = now + g_nyShiftSec;
   datetime today = DayStart(ny);
   if(today == g_dayStart)
      return;
   g_dayStart = today;
   g_dayStartServer = now - (ny - today);
   g_dailyHalt = false;
   double savedDay = GVGet("day", 0.0);
   double savedBal = GVGet("daybal", 0.0);
   if((datetime)(long)savedDay == today && savedBal > 0.0)
      g_dayStartBalance = savedBal;
   else
     {
      g_dayStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
      GVSet("day", (double)today);
      GVSet("daybal", g_dayStartBalance);
     }
   ComputeTodayStats();
  }

// gains clôturés du mois en cours et du mois précédent (positions du robot)
void ComputeMonthStats()
  {
   g_monthPL = 0.0;
   g_prevMonthPL = 0.0;
   g_monthTrades = 0;
   MqlDateTime d;
   TimeToStruct(TimeCurrent(), d);
   d.day = 1;
   d.hour = 0;
   d.min = 0;
   d.sec = 0;
   datetime monthStart = StructToTime(d);
   d.mon -= 1;
   if(d.mon < 1)
     {
      d.mon = 12;
      d.year -= 1;
     }
   datetime prevStart = StructToTime(d);
   if(!HistorySelect(prevStart, TimeCurrent() + 86400))
      return;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      if(HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol || (ulong)HistoryDealGetInteger(deal, DEAL_MAGIC) != InpMagic)
         continue;
      datetime dt = (datetime)HistoryDealGetInteger(deal, DEAL_TIME);
      double pl = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_COMMISSION)
                  + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_FEE);
      if(dt >= monthStart)
        {
         g_monthPL += pl;
         if((ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
            g_monthTrades++;
        }
      else
         g_prevMonthPL += pl;
     }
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

// glissement maximal accepté, en points, pour un prix donné
ulong DeviationPoints(const double price)
  {
   double pt = SymPoint();
   if(pt <= 0.0 || price <= 0.0)
      return 0;
   double pts = MathCeil(price * InpMaxSlippagePct / 100.0 / pt);
   if(pts < 1.0)
      pts = 1.0;
   return (ulong)pts;
  }

// prix réel de la dernière exécution d'une position (0 = pas encore dans l'historique du terminal)
double LastDealPrice(const long positionId, const ENUM_DEAL_ENTRY entry)
  {
   if(positionId <= 0 || !HistorySelectByPosition(positionId))
      return 0.0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      if((ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY) == entry)
         return HistoryDealGetDouble(deal, DEAL_PRICE);
     }
   return 0.0;
  }

// Coût réel d'une exécution : écart achat-vente au moment de l'ordre et glissement entre le prix demandé et le prix
// obtenu, en points de base (1 pb = 0,01 % du prix). C'est LE chiffre à comparer aux hypothèses des tests.
string RecordFill(const bool isBuy, const double asked, const double got)
  {
   MqlTick tk;
   if(asked <= 0.0 || !SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask < tk.bid)
      return "";
   double spreadBp = (tk.ask - tk.bid) / tk.bid * 10000.0;
   double slipBp = 0.0;
   if(got > 0.0)
      slipBp = (isBuy ? got - asked : asked - got) / asked * 10000.0;
   g_fillCount++;
   g_fillSpreadBp += spreadBp;
   g_fillSlipBp += slipBp;
   GVSet("fills", (double)g_fillCount);
   GVSet("fillsp", g_fillSpreadBp);
   GVSet("fillsl", g_fillSlipBp);
   return StringFormat("  | écart %.2f pb, glissement %+.2f pb", spreadBp, slipBp);
  }

// envoie une requête avec nouvelles tentatives (requote, prix modifié, mode de remplissage...)
bool SendRequest(MqlTradeRequest &req, MqlTradeResult &res, const string what)
  {
   for(int attempt = 0; attempt < 5; attempt++)
     {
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
            Sleep(250 * (attempt + 1));
         continue;
        }
      PrintFormat("IABot: échec %s (envoyé=%s) retcode=%u (%s) erreur=%d",
                  what, (sent ? "oui" : "non"), rc, res.comment, GetLastError());
      return false;
     }
   PrintFormat("IABot: échec %s après plusieurs tentatives, dernier retcode=%u (%s)",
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
   bool ok = SendRequest(req, res, "modification du stop (" + why + ")");
   if(ok)
      PrintFormat("IABot: #%I64u %s -> SL=%s", ticket, why, FmtPrice(sl));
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
   long posId = PositionGetInteger(POSITION_IDENTIFIER);
   double vol = NormalizeVolume(PositionGetDouble(POSITION_VOLUME));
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
   req.deviation = DeviationPoints(req.price);
   req.magic = InpMagic;
   req.type_filling = g_filling;
   req.type_time = ORDER_TIME_GTC;
   req.comment = InpTradeComment;
   bool ok = SendRequest(req, res, "clôture (" + why + ")");
   if(ok)
     {
      double got = (res.price > 0.0) ? res.price : LastDealPrice(posId, DEAL_ENTRY_OUT);
      string cost = RecordFill(req.type == ORDER_TYPE_BUY, req.price, got);
      PrintFormat("IABot: #%I64u clôturé %s lot(s) @ %s - raison : %s%s", ticket, DoubleToString(vol, VolumeDigits()),
                  FmtPrice(got > 0.0 ? got : req.price), why, cost);
     }
   return ok;
  }

void CloseAllMine(const string why)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(!IsMyPosition(ticket))
         continue;
      ClosePosition(ticket, why);
     }
  }

//+------------------------------------------------------------------+
//| Profils de risque et calcul du volume                             |
//+------------------------------------------------------------------+
// volatilité journalière visée (% du capital)
double EffVolTargetPct()
  {
   if(InpVolTargetPct > 0.0)
      return InpVolTargetPct;
   if(InpRiskProfile == RISK_PROFILE_PRUDENT)
      return 1.0;
   if(InpRiskProfile == RISK_PROFILE_DYNAMIC)
      return 3.0;
   if(InpRiskProfile == RISK_PROFILE_MAXIMUM)
      return 4.0;
   return 2.0;
  }

// exposition maximale (valeur de la position / capital)
double EffMaxLeverage()
  {
   if(InpMaxLeverage > 0.0)
      return InpMaxLeverage;
   return 2.0 * EffVolTargetPct();
  }

// perte journalière maximale (%) : 0 = désactivée
double EffDailyLossPct()
  {
   if(InpMaxDailyLossPct >= 0.0)
      return InpMaxDailyLossPct;
   return 3.0 * EffVolTargetPct();
  }

// drawdown maximal (%) avant arrêt du robot : 0 = désactivé
double EffMaxDrawdownPct()
  {
   if(InpMaxDrawdownPct >= 0.0)
      return InpMaxDrawdownPct;
   return MathMin(15.0 * EffVolTargetPct(), 60.0);
  }

string ProfileName()
  {
   if(InpVolTargetPct > 0.0 || InpMaxLeverage > 0.0)
      return "Personnalisé";
   if(InpRiskProfile == RISK_PROFILE_PRUDENT)
      return "Prudent";
   if(InpRiskProfile == RISK_PROFILE_DYNAMIC)
      return "Dynamique";
   if(InpRiskProfile == RISK_PROFILE_MAXIMUM)
      return "Maximum";
   return "Équilibré";
  }

// exposition voulue aujourd'hui : la volatilité visée divisée par la volatilité de l'indice, plafonnée
double TargetExposure()
  {
   if(g_dailyVol <= 0.0)
      return 0.0;
   return MathMin(EffMaxLeverage(), EffVolTargetPct() / 100.0 / g_dailyVol);
  }

// valeur (devise du compte) d'un lot de l'indice au prix indiqué
double NotionalPerLot(const double price)
  {
   double profit = 0.0;
   if(OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, price, price * 1.01, profit) && profit > 0.0)
      return profit * 100.0;
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double ts = TickSize();
   if(tickValue > 0.0 && ts > 0.0)
      return price / ts * tickValue;
   return 0.0;
  }

// distance (prix) du stop de protection : x fois la volatilité journalière ; 0 = pas de stop
double StopDistance()
  {
   if(InpStopVolMult <= 0.0 || g_dailyVol <= 0.0 || g_sessOpen <= 0.0)
      return 0.0;
   return InpStopVolMult * g_dailyVol * g_sessOpen;
  }

double CalcLots(const ENUM_ORDER_TYPE type, const double price, double &exposure, string &msg)
  {
   exposure = 0.0;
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
   double capital = (InpRiskMode == RISK_PCT_EQUITY) ? AccountInfoDouble(ACCOUNT_EQUITY)
                    : AccountInfoDouble(ACCOUNT_BALANCE);
   if(capital <= 0.0)
     {
      msg = "Capital nul";
      return 0.0;
     }
   double notional = NotionalPerLot(price);
   if(notional <= 0.0)
     {
      msg = "Valeur d'un lot impossible à évaluer";
      return 0.0;
     }

   double lots = 0.0;
   if(InpRiskMode == RISK_FIXED_LOT)
      lots = InpFixedLot;
   else
     {
      double expo = TargetExposure();
      if(expo <= 0.0)
        {
         msg = "Volatilité journalière indisponible";
         return 0.0;
        }
      lots = capital * expo / notional;
     }
   lots = MathMin(lots, InpMaxLot);
   lots = MathMin(lots, vmax);
   lots = MathFloor(lots / step + 1e-7) * step;

   if(lots < vmin - 1e-9)
     {
      double expoMin = vmin * notional / capital;
      if(InpRiskMode != RISK_FIXED_LOT && expoMin <= EffMaxLeverage())
         lots = vmin;
      else
        {
         msg = StringFormat("Lot minimum %s = exposition x%.2f (max x%.2f) : capital trop faible",
                            DoubleToString(vmin, VolumeDigits()), expoMin, EffMaxLeverage());
         return 0.0;
        }
     }

   // limite de volume total du symbole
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
   lots = NormalizeVolume(lots);
   exposure = lots * notional / capital;
   return lots;
  }

//+------------------------------------------------------------------+
//| Ouverture d'une position                                          |
//+------------------------------------------------------------------+
bool OpenPosition(const int dir, string &msg)
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask <= 0.0)
     {
      msg = "Prix indisponible";
      return false;
     }
   ENUM_ORDER_TYPE type = (dir > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double price = (dir > 0) ? tk.ask : tk.bid;
   double slDist = StopDistance();
   double sl = 0.0;
   if(slDist > 0.0)
     {
      sl = NormalizePrice((dir > 0) ? price - slDist : price + slDist);
      double minDist = StopsMinDistance();
      if((dir > 0 && tk.bid - sl < minDist) || (dir < 0 && sl - tk.ask < minDist))
        {
         msg = "Stop trop proche du prix (stops level du courtier)";
         return false;
        }
     }

   double exposure = 0.0;
   double lots = CalcLots(type, price, exposure, msg);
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
   req.tp = 0.0;
   req.deviation = DeviationPoints(price);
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

   if(!SendRequest(req, res, (dir > 0 ? "ACHAT" : "VENTE")))
     {
      msg = StringFormat("Échec de l'ouverture : retcode %u", res.retcode);
      return false;
     }

   ulong ticket = 0;
   int posDir = 0;
   if(res.order > 0 && PositionSelectByTicket(res.order))
      ticket = res.order;
   else
      FindMyPosition(ticket, posDir);
   if(ticket == 0 || !PositionSelectByTicket(ticket))
     {
      msg = "Position ouverte mais introuvable";
      return true;
     }
   double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
   double posSL = PositionGetDouble(POSITION_SL);
   double posVol = PositionGetDouble(POSITION_VOLUME);

   // sécurité : le stop de protection doit être présent sur la position
   if(slDist > 0.0 && posSL == 0.0)
     {
      double fixSL = NormalizePrice((dir > 0) ? openPrice - slDist : openPrice + slDist);
      if(!ModifyStops(ticket, fixSL, 0.0, "pose du stop"))
        {
         Print("IABot: stop impossible à poser -> fermeture immédiate par sécurité, plus d'entrée aujourd'hui");
         ClosePosition(ticket, "stop non posé");
         g_noStopDay = g_nyDay;
         msg = "Stop impossible à poser";
         return false;
        }
      posSL = fixSL;
     }

   double riskPct = 0.0;
   double capital = (InpRiskMode == RISK_PCT_EQUITY) ? AccountInfoDouble(ACCOUNT_EQUITY) : AccountInfoDouble(ACCOUNT_BALANCE);
   if(slDist > 0.0 && capital > 0.0 && openPrice > 0.0)
      riskPct = exposure * slDist / openPrice * 100.0;
   string cost = RecordFill(dir > 0, req.price, openPrice);
   PrintFormat("IABot: %s %s lot(s) @ %s  SL=%s  (exposition x%.2f, volatilité %.2f%%/jour, risque au stop %.2f%%)%s",
               (dir > 0 ? "ACHAT" : "VENTE"), DoubleToString(posVol, VolumeDigits()), FmtPrice(openPrice),
               FmtPrice(posSL), exposure, g_dailyVol * 100.0, riskPct, cost);
   msg = "Position ouverte";
   return true;
  }

//+------------------------------------------------------------------+
//| Protections du capital                                            |
//+------------------------------------------------------------------+
// sommet d'equity mémorisé. Un sommet incohérent (le compte a baissé de plus que le drawdown max alors que le robot
// ne tournait pas : dépôt modifié, retrait, compte démo recréé) est réinitialisé, sinon le robot s'arrêterait à tort.
void InitPeakEquity()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0)
      return;                         // compte pas encore synchronisé : nouvel essai au prochain tick
   double stored = GVGet("peak", 0.0);
   double maxDD = EffMaxDrawdownPct();
   if(!g_ddHalt && maxDD > 0.0 && stored > 0.0 && CountMyPositions() == 0 &&
      (stored - eq) / stored * 100.0 >= maxDD)
     {
      PrintFormat("IABot: sommet d'equity mémorisé (%s) incohérent avec le compte (%s) - dépôt, retrait ou compte modifié : sommet réinitialisé",
                  FmtMoney(stored), FmtMoney(eq));
      stored = eq;
     }
   g_peakEquity = MathMax(stored, eq);
   g_peakSaved = g_peakEquity;
   GVSet("peak", g_peakEquity);
   g_peakReady = true;
  }

void UpdateProtections()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0)
      return;
   if(!g_peakReady)
      InitPeakEquity();

   // sommet d'equity (persistant)
   if(eq > g_peakEquity)
     {
      g_peakEquity = eq;
      if(g_peakEquity > g_peakSaved * 1.001)
        {
         GVSet("peak", g_peakEquity);
         g_peakSaved = g_peakEquity;
        }
     }

   // coupe-circuit drawdown
   double maxDD = EffMaxDrawdownPct();
   if(maxDD > 0.0 && g_peakEquity > 0.0 && !g_ddHalt)
     {
      double dd = (g_peakEquity - eq) / g_peakEquity * 100.0;
      if(dd >= maxDD)
        {
         g_ddHalt = true;
         GVSet("halt", 1.0);
         string m = StringFormat("IABot: DRAWDOWN MAX ATTEINT (%.2f%%) - robot arrêté", dd);
         Print(m);
         if(!g_isTester)
            Alert(m);
         if(InpCloseOnMaxDD)
            CloseAllMine("drawdown max");
        }
     }

   // perte journalière
   double maxDay = EffDailyLossPct();
   if(maxDay > 0.0 && g_dayStartBalance > 0.0 && !g_dailyHalt)
     {
      double loss = (g_dayStartBalance - eq) / g_dayStartBalance * 100.0;
      if(loss >= maxDay)
        {
         g_dailyHalt = true;
         PrintFormat("IABot: perte journalière max atteinte (%.2f%%) - plus de trade aujourd'hui", loss);
         if(InpCloseOnDailyLoss)
            CloseAllMine("perte journalière max");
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
      why = "Trading non autorisé pour ce robot (cocher 'Autoriser le trading algorithmique')";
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
   return true;
  }

// toutes les conditions d'ouverture hors signal ; `retry` = le blocage peut disparaître dans les secondes qui suivent
bool CanOpenNewTrade(const int dir, string &why, bool &retry)
  {
   retry = false;
   if(!TradingAllowed(why))
      return false;
   if(g_ddHalt)
     {
      why = "ARRÊT : drawdown max atteint (réarmer avec 'Réarmer le robot')";
      return false;
     }
   if(g_dailyHalt)
     {
      why = "Pause : perte journalière max atteinte";
      return false;
     }
   if(g_noStopDay != 0 && g_noStopDay == g_nyDay)
     {
      why = "Pause : le courtier a refusé le stop de protection aujourd'hui";
      return false;
     }
   if(InpMaxTradesPerDay > 0 && g_tradesToday >= InpMaxTradesPerDay)
     {
      why = "Pause : nombre max de trades du jour atteint";
      return false;
     }
   if(!g_isHedging && CountSymbolPositions() > 0)
     {
      why = "Compte netting : une autre position existe déjà sur ce symbole";
      return false;
     }
   ENUM_SYMBOL_TRADE_MODE mode = (ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE);
   if((dir > 0 && mode == SYMBOL_TRADE_MODE_SHORTONLY) || (dir < 0 && mode == SYMBOL_TRADE_MODE_LONGONLY))
     {
      why = "Sens non autorisé par le courtier sur ce symbole";
      return false;
     }
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask <= 0.0)
     {
      why = "Prix indisponible";
      retry = true;
      return false;
     }
   if(InpMaxSpreadPct > 0.0 && (tk.ask - tk.bid) > tk.bid * InpMaxSpreadPct / 100.0)
     {
      why = StringFormat("Spread trop large (%s, soit %.3f%% du prix)", FmtPrice(tk.ask - tk.bid), (tk.ask - tk.bid) / tk.bid * 100.0);
      retry = true;
      return false;
     }
   return true;
  }

//+------------------------------------------------------------------+
//| Données de séance : ouverture, clôtures, zone de bruit            |
//+------------------------------------------------------------------+
// cours d'ouverture d'une séance passée (bougie M5 de 09h30 New York) ; 0 = pas de séance exploitable
double SessionOpenPrice(const datetime nyDay)
  {
   datetime t = NYToServer(nyDay + NY_OPEN_MIN * 60);
   int sh = iBarShift(_Symbol, PERIOD_M5, t, true);
   if(sh < 0)
      return 0.0;
   return iOpen(_Symbol, PERIOD_M5, sh);
  }

// dernier cours connu d'une séance passée juste avant la minute `minuteEnd` (clôture de la bougie M5 qui s'y termine,
// ou de la dernière bougie de la séance avant elle s'il manque des cotations) ; 0 = indisponible
double SessionCloseAt(const datetime nyDay, const int minuteEnd)
  {
   datetime tOpen = NYToServer(nyDay + NY_OPEN_MIN * 60);
   datetime t = tOpen + (minuteEnd - 5 - NY_OPEN_MIN) * 60;
   if(t < tOpen)
      return 0.0;
   int sh = iBarShift(_Symbol, PERIOD_M5, t, false);
   if(sh < 0)
      return 0.0;
   datetime bt = iTime(_Symbol, PERIOD_M5, sh);
   if(bt < tOpen || bt > t)
      return 0.0;
   return iClose(_Symbol, PERIOD_M5, sh);
  }

// demande au terminal de charger l'historique utile : M5 pour les séances précédentes, M1 pour la séance du jour
// (sans effet si l'historique est déjà disponible)
void RequestHistory()
  {
   int want = (MathMax(InpLookbackDays, VOL_DAYS + 1) + 12) * 288 * 3 / 2;
   MqlRates rates[];
   ResetLastError();
   int got = CopyRates(_Symbol, PERIOD_M5, 0, want, rates);
   if(got < want && InpVerboseLog)
      PrintFormat("IABot: historique M5 en cours de chargement (%d bougies sur %d)", got, want);
   MqlRates ratesM1[];
   int gotM1 = CopyRates(_Symbol, PERIOD_M1, 0, 2880, ratesM1);
   if(gotM1 < 600 && InpVerboseLog)
      PrintFormat("IABot: historique M1 en cours de chargement (%d bougies)", gotM1);
  }

// calcule les niveaux de la séance du jour. 0 = prêt, 1 = cotation d'ouverture pas encore disponible,
// 2 = historique insuffisant, 3 = le marché n'a pas coté à l'ouverture (séance ignorée)
int PrepareSession(string &why)
  {
   why = "";
   // 1) ouverture du jour : première bougie M1 de la séance (09h30, à défaut 09h31)
   int sh = iBarShift(_Symbol, PERIOD_M1, g_openServer, true);
   if(sh < 0)
      sh = iBarShift(_Symbol, PERIOD_M1, g_openServer + 60, true);
   double o = (sh >= 0) ? iOpen(_Symbol, PERIOD_M1, sh) : 0.0;
   if(o <= 0.0)
     {
      // rien à 09h30 ni à 09h31 : soit le marché n'a pas coté, soit l'historique M1 n'est pas encore chargé
      datetime lastM1 = iTime(_Symbol, PERIOD_M1, 0);
      int before = iBarShift(_Symbol, PERIOD_M1, g_openServer - 60, false);
      datetime beforeTime = (before >= 0) ? iTime(_Symbol, PERIOD_M1, before) : 0;
      if(lastM1 >= g_openServer + 120 && beforeTime >= g_openServer - 5 * 86400 && beforeTime < g_openServer)
        {
         why = "Pas de cotation à l'ouverture de Wall Street";
         return 3;
        }
      why = "Ouverture de Wall Street : en attente de la première cotation";
      return 1;
     }

   // 2) séances précédentes (bougies M5), de la plus récente à la plus ancienne.
   //    Clôtures : toute séance cotée compte (clôture de la veille, volatilité journalière), même si son ouverture
   //    manque. Profil de mouvement : seulement les séances dont l'ouverture de 09h30 est connue.
   //    Au-delà d'un certain âge, l'historique est considéré comme troué : le robot attend plutôt que de calculer
   //    sur de vieilles séances.
   int wantProf = (InpMode == OPR_MODE_DYNAMIC) ? InpLookbackDays : 0;
   int backProf = 2 * wantProf + 40;
   int backVol = 2 * (VOL_DAYS + 1) + 40;
   datetime hDay[];
   double hOpen[];
   int hCloseMin[];
   double dClose[];
   ArrayResize(hDay, MathMax(wantProf, 1));
   ArrayResize(hOpen, MathMax(wantProf, 1));
   ArrayResize(hCloseMin, MathMax(wantProf, 1));
   ArrayResize(dClose, VOL_DAYS + 1);
   int found = 0;
   int nClose = 0;
   datetime day = g_nyDay;
   int maxBack = MathMax(backProf, backVol);
   for(int k = 1; k <= maxBack && (found < wantProf || nClose < VOL_DAYS + 1); k++)
     {
      day -= 86400;
      int cm = SessionCloseMinute(day);
      if(cm <= 0)
         continue;
      double cd = SessionCloseAt(day, cm);
      if(cd <= 0.0)
         continue;                     // aucune cotation ce jour-là
      if(nClose < VOL_DAYS + 1 && k <= backVol)
        {
         dClose[nClose] = cd;
         nClose++;
        }
      if(found >= wantProf || k > backProf)
         continue;
      double od = SessionOpenPrice(day);
      if(od <= 0.0)
         continue;                     // pas d'ouverture propre : la séance ne sert pas au profil
      hDay[found] = day;
      hOpen[found] = od;
      hCloseMin[found] = cm;
      found++;
     }
   g_histCount = nClose;

   // 3) volatilité journalière : écart-type des derniers rendements de clôture à clôture
   if(nClose < VOL_DAYS + 1)
     {
      why = StringFormat("Historique M5 insuffisant : %d séance(s) récente(s) trouvée(s), %d nécessaires", nClose, VOL_DAYS + 1);
      return 2;
     }
   double sum = 0.0;
   double sum2 = 0.0;
   for(int i = 0; i < VOL_DAYS; i++)
     {
      double r = dClose[i] / dClose[i + 1] - 1.0;
      sum += r;
      sum2 += r * r;
     }
   double mean = sum / VOL_DAYS;
   double var = (sum2 - VOL_DAYS * mean * mean) / (VOL_DAYS - 1);
   if(var <= 0.0)
     {
      why = "Volatilité journalière nulle : historique à vérifier";
      return 2;
     }

   // 4) OPR dynamique : mouvement moyen depuis l'ouverture, à l'heure de chaque repère
   if(InpMode == OPR_MODE_DYNAMIC)
     {
      if(found < wantProf)
        {
         why = StringFormat("Historique M5 insuffisant pour la zone de bruit : %d séance(s) récente(s) trouvée(s), %d nécessaires", found, wantProf);
         return 2;
        }
      int first = NY_OPEN_MIN + InpFirstDecisionMin;
      for(int j = 0; j < g_nMarks; j++)
        {
         int mk = first + j * InpStepMin;
         double s = 0.0;
         int cnt = 0;
         for(int i = 0; i < found; i++)
           {
            // demi-séance : après sa clôture, son mouvement reste celui de sa clôture
            double c = SessionCloseAt(hDay[i], MathMin(mk, hCloseMin[i]));
            if(c <= 0.0)
               continue;
            s += MathAbs(c / hOpen[i] - 1.0);
            cnt++;
           }
         g_sigma[j] = (cnt == found) ? s / cnt : -1.0;
        }
     }

   g_sessOpen = o;
   g_prevClose = dClose[0];
   g_dailyVol = MathSqrt(var);
   g_bandHi = o;
   g_bandLo = o;
   if(InpUseGap && g_prevClose > 0.0)
     {
      g_bandHi = MathMax(o, g_prevClose);
      g_bandLo = MathMin(o, g_prevClose);
     }
   return 0;
  }

// OPR classique : plus haut et plus bas des premières minutes de la séance (bougies M1 clôturées)
void ComputeClassicRange()
  {
   g_rangeTried = true;
   datetime tEnd = g_openServer + InpRangeMinutes * 60;
   int sh = iBarShift(_Symbol, PERIOD_M1, tEnd - 60, false);
   if(sh < 0)
      return;
   double hi = 0.0;
   double lo = 0.0;
   int count = 0;
   for(int k = sh; k < sh + InpRangeMinutes + 5; k++)
     {
      datetime bt = iTime(_Symbol, PERIOD_M1, k);
      if(bt == 0 || bt < g_openServer)
         break;
      if(bt >= tEnd)
         continue;
      double h = iHigh(_Symbol, PERIOD_M1, k);
      double l = iLow(_Symbol, PERIOD_M1, k);
      if(h <= 0.0 || l <= 0.0)
         continue;
      if(count == 0 || h > hi)
         hi = h;
      if(count == 0 || l < lo)
         lo = l;
      count++;
     }
   if(count * 10 >= InpRangeMinutes * 6)
     {
      g_rangeHigh = hi;
      g_rangeLow = lo;
      g_rangeReady = true;
      PrintFormat("IABot: range d'ouverture %s - %s (%d minutes)", FmtPrice(lo), FmtPrice(hi), InpRangeMinutes);
     }
   else
      PrintFormat("IABot: range d'ouverture inexploitable (%d minute(s) cotée(s) sur %d)", count, InpRangeMinutes);
  }

// prix moyen de la séance : moyenne des prix typiques (haut + bas + clôture) / 3 des bougies M1 depuis l'ouverture,
// jusqu'à la bougie `through` incluse. Renvoie false tant qu'aucune bougie n'est disponible.
bool AdvanceAverage(const datetime through)
  {
   if(through < g_openServer)
      return false;
   if(g_avgThrough >= through)
      return (g_avgCount > 0);
   int sh = iBarShift(_Symbol, PERIOD_M1, through, false);
   if(sh < 0)
      return false;
   datetime last = iTime(_Symbol, PERIOD_M1, sh);
   if(last == 0)
      return false;
   for(int k = sh; k < sh + 1500; k++)
     {
      datetime bt = iTime(_Symbol, PERIOD_M1, k);
      if(bt == 0 || bt < g_openServer || bt <= g_avgThrough)
         break;
      double h = iHigh(_Symbol, PERIOD_M1, k);
      double l = iLow(_Symbol, PERIOD_M1, k);
      double c = iClose(_Symbol, PERIOD_M1, k);
      if(h <= 0.0 || l <= 0.0 || c <= 0.0)
         continue;
      g_avgSum += (h + l + c) / 3.0;
      g_avgCount++;
     }
   if(last > g_avgThrough)
      g_avgThrough = last;
   return (g_avgCount > 0);
  }

// bornes de la zone au repère j : false = indisponibles
bool BandsAtMark(const int j, double &ub, double &lb)
  {
   ub = 0.0;
   lb = 0.0;
   if(InpMode == OPR_MODE_CLASSIC)
     {
      if(!g_rangeReady)
         return false;
      ub = g_rangeHigh;
      lb = g_rangeLow;
      return true;
     }
   if(j < 0 || j >= g_nMarks || g_sigma[j] < 0.0)
      return false;
   ub = g_bandHi * (1.0 + InpBandMult * g_sigma[j]);
   lb = g_bandLo * (1.0 - InpBandMult * g_sigma[j]);
   return true;
  }

// nouveau jour de New York : calendrier et remise à zéro de la séance
void StartNewDay(const datetime nyDay)
  {
   g_nyDay = nyDay;
   g_closeMin = SessionCloseMinute(nyDay);
   g_flatMin = (g_closeMin > 0) ? g_closeMin - InpFlatBeforeCloseMin : 0;
   g_openServer = nyDay + NY_OPEN_MIN * 60 - g_nyShiftSec;
   g_sessionReady = false;
   g_sessionInvalid = false;
   g_lastPrepareTry = 0;
   g_rangeTried = false;
   g_rangeReady = false;
   g_avgSum = 0.0;
   g_avgCount = 0;
   g_avgThrough = 0;
   g_markDone = -1;
   g_blockLogMark = -1;
   g_lastMark = -1;
   g_exitPending = false;
   int first = NY_OPEN_MIN + InpFirstDecisionMin;
   g_nMarks = (g_flatMin > first) ? (g_flatMin - 1 - first) / InpStepMin + 1 : 0;
   ArrayResize(g_sigma, g_nMarks);
   for(int j = 0; j < g_nMarks; j++)
      g_sigma[j] = -1.0;
  }

//+------------------------------------------------------------------+
//| Décision à un repère : sortie suiveuse puis entrée                |
//+------------------------------------------------------------------+
// renvoie true quand le repère est traité ; false = nouvel essai au tick suivant (dans la limite du délai).
// allowEntry = false : le délai d'exécution est dépassé (coupure, redémarrage), seule la sortie suiveuse est vérifiée.
bool ProcessDecision(const int mk, const int j, const bool allowEntry)
  {
   // dernière bougie M1 clôturée avant le repère
   datetime markServer = g_openServer + (mk - NY_OPEN_MIN) * 60;
   int sh = iBarShift(_Symbol, PERIOD_M1, markServer - 60, false);
   if(sh < 0)
     {
      g_status = "Historique M1 du jour indisponible";
      return false;
     }
   datetime pt = iTime(_Symbol, PERIOD_M1, sh);
   double pc = iClose(_Symbol, PERIOD_M1, sh);
   if(pt < g_openServer || pt >= markServer || pc <= 0.0)
     {
      g_status = "Pas de cotation depuis l'ouverture : décision de " + FmtMinute(mk) + " ignorée";
      return true;
     }
   bool haveAvg = AdvanceAverage(pt);
   double avg = haveAvg ? g_avgSum / g_avgCount : 0.0;
   double ub = 0.0;
   double lb = 0.0;
   bool haveBands = BandsAtMark(j, ub, lb);
   g_lastMark = mk;
   g_lastUB = ub;
   g_lastLB = lb;
   g_lastAvg = avg;
   g_lastClose = pc;
   string text = "New York " + FmtMinute(mk) + " : clôture " + FmtPrice(pc);
   if(haveBands)
      text += ", zone " + FmtPrice(lb) + " - " + FmtPrice(ub);
   if(haveAvg)
      text += ", prix moyen " + FmtPrice(avg);

   // 1) sortie suiveuse de la position en cours
   ulong ticket = 0;
   int dir = 0;
   bool closedNow = false;
   if(FindMyPosition(ticket, dir))
     {
      bool backBand = haveBands && ((dir > 0) ? (pc < ub) : (pc > lb));
      bool backAvg = haveAvg && ((dir > 0) ? (pc < avg) : (pc > avg));
      bool oppBand = haveBands && ((dir > 0) ? (pc < lb) : (pc > ub));
      bool out = false;
      string reason = "";
      if(InpExitMode == OPR_EXIT_BAND && backBand)
        {
         out = true;
         reason = "retour dans la zone";
        }
      if(InpExitMode == OPR_EXIT_AVERAGE && backAvg)
        {
         out = true;
         reason = "retour derrière le prix moyen";
        }
      if(InpExitMode == OPR_EXIT_BOTH && (backBand || backAvg))
        {
         out = true;
         reason = backBand ? "retour dans la zone" : "retour derrière le prix moyen";
        }
      if(InpExitMode == OPR_EXIT_OPPOSITE && oppBand)
        {
         out = true;
         reason = "cassure de la borne opposée";
        }
      if(!out)
        {
         g_status = text + " -> position conservée";
         if(InpVerboseLog)
            Print("IABot: " + g_status);
         return true;
        }
      CloseAllMine(reason);
      if(CountMyPositions() > 0)
        {
         g_exitPending = true;          // nouvel essai à chaque tick jusqu'à la clôture effective
         g_status = text + " -> sortie en attente d'exécution";
         return true;
        }
      closedNow = true;
      g_hadPosition = false;
      ComputeTodayStats();
      ComputeMonthStats();
     }

   if(!allowEntry)
     {
      g_status = text + (closedNow ? " -> position clôturée" : " -> décision manquée (délai dépassé), pas d'entrée");
      if(InpVerboseLog || closedNow)
         Print("IABot: " + g_status);
      return true;
     }

   // 2) entrée : clôture hors de la zone, du bon côté du prix moyen
   int signalDir = 0;
   if(haveBands)
     {
      if(pc > ub && (!InpEntryNeedsAvg || (haveAvg && pc > avg)))
         signalDir = 1;
      else
         if(pc < lb && (!InpEntryNeedsAvg || (haveAvg && pc < avg)))
            signalDir = -1;
     }
   if(signalDir > 0 && InpDirection == OPR_DIR_SHORT)
      signalDir = 0;
   if(signalDir < 0 && InpDirection == OPR_DIR_LONG)
      signalDir = 0;
   if(InpNoEntryLastMin > 0 && mk >= g_closeMin - InpNoEntryLastMin)
      signalDir = 0;
   if(signalDir == 0)
     {
      g_status = text + (closedNow ? " -> position clôturée" : (haveBands ? " -> dans la zone, pas de trade" : " -> zone indisponible"));
      if(InpVerboseLog)
         Print("IABot: " + g_status);
      return true;
     }
   string why = "";
   bool retry = false;
   if(!CanOpenNewTrade(signalDir, why, retry))
     {
      g_status = "Signal " + (signalDir > 0 ? "d'achat" : "de vente") + (retry ? " en attente - " : " ignoré - ") + why;
      if(g_blockLogMark != mk)
        {
         g_blockLogMark = mk;         // une seule ligne par repère
         Print("IABot: " + text + " -> " + g_status);
        }
      return !retry;
     }
   Print("IABot: " + text + " -> signal " + (signalDir > 0 ? "d'ACHAT (cassure par le haut)" : "de VENTE (cassure par le bas)"));
   string msg = "";
   if(OpenPosition(signalDir, msg))
     {
      g_hadPosition = true;
      ComputeTodayStats();
      ComputeMonthStats();
      g_status = text + " -> " + msg;
     }
   else
     {
      g_status = "Signal non exécuté - " + msg;
      Print("IABot: " + g_status);
     }
   return true;
  }

//+------------------------------------------------------------------+
//| Panneau d'information                                             |
//+------------------------------------------------------------------+
void UpdatePanel(const bool force)
  {
   if(!InpShowPanel || (g_isTester && !MQLInfoInteger(MQL_VISUAL_MODE)))
      return;
   uint nowMs = GetTickCount();
   if(!force && nowMs - g_lastPanelMs < 1000)
      return;
   g_lastPanelMs = nowMs;

   datetime now = TimeCurrent();
   datetime ny = now + g_nyShiftSec;
   int m = SecondOfDay(ny) / 60;
   int openSrvMin = SecondOfDay(g_openServer) / 60;
   MqlTick tk;
   double bid = 0.0;
   double spread = 0.0;
   if(SymbolInfoTick(_Symbol, tk))
     {
      bid = tk.bid;
      spread = tk.ask - tk.bid;
     }

   string s = "";
   s += "IABot OPR  |  " + _Symbol + "  |  " + (InpMode == OPR_MODE_DYNAMIC ? "OPR dynamique" : "OPR classique") +
        "  |  compte " + (g_isHedging ? "hedging" : "netting") + "  |  magic " + IntegerToString((long)InpMagic) + "\n";
   s += "New York " + FmtMinute(m) + "  |  ";
   if(g_closeMin <= 0)
      s += "Wall Street fermé aujourd'hui (week-end ou jour férié)\n";
   else
     {
      s += "séance " + FmtMinute(NY_OPEN_MIN) + " - " + FmtMinute(g_closeMin) + " (ouverture à " + FmtMinute(openSrvMin) + " heure serveur)";
      int first = NY_OPEN_MIN + InpFirstDecisionMin;
      int nextMark = -1;
      for(int j = 0; j < g_nMarks; j++)
        {
         int mk = first + j * InpStepMin;
         if(mk > m)
           {
            nextMark = mk;
            break;
           }
        }
      if(m < g_flatMin && nextMark >= 0)
         s += "  |  prochaine décision " + FmtMinute(nextMark) + StringFormat(" (dans %d min)", nextMark - m);
      else
         if(m >= g_flatMin)
            s += "  |  séance terminée pour le robot";
      s += "\n";
     }
   if(g_sessionReady)
     {
      s += "Ouverture " + FmtPrice(g_sessOpen) + "  |  clôture veille " + FmtPrice(g_prevClose) +
           "  |  volatilité " + DoubleToString(g_dailyVol * 100.0, 2) + " %/jour  |  spread " + FmtPrice(spread) + "\n";
      if(g_lastMark >= 0)
        {
         s += "Dernière décision (" + FmtMinute(g_lastMark) + ") : clôture " + FmtPrice(g_lastClose);
         if(g_lastUB > 0.0)
            s += "  |  zone " + FmtPrice(g_lastLB) + " - " + FmtPrice(g_lastUB);
         if(g_lastAvg > 0.0)
            s += "  |  prix moyen " + FmtPrice(g_lastAvg);
         if(g_lastUB > 0.0 && bid > 0.0)
            s += "  |  prix actuel " + (bid > g_lastUB ? "AU-DESSUS" : (bid < g_lastLB ? "EN DESSOUS" : "dans la zone"));
         s += "\n";
        }
     }
   else
      if(g_closeMin > 0 && m >= NY_OPEN_MIN && m < g_closeMin)
         s += "Niveaux du jour : " + (g_sessionInvalid ? "séance ignorée" : "en préparation") +
              StringFormat(" (%d séance(s) d'historique trouvée(s))\n", g_histCount);
   s += "Profil " + ProfileName() + " : volatilité visée " + DoubleToString(EffVolTargetPct(), 2) + " %/jour";
   if(InpRiskMode == RISK_FIXED_LOT)
      s += "  |  lot fixe " + DoubleToString(InpFixedLot, VolumeDigits());
   else
      if(g_dailyVol > 0.0)
         s += "  |  exposition x" + DoubleToString(TargetExposure(), 2) + " (max x" + DoubleToString(EffMaxLeverage(), 1) + ")";
   s += "  |  stop " + (InpStopVolMult > 0.0 ? DoubleToString(InpStopVolMult, 2) + " x volatilité" : "aucun");
   s += "  |  trades du jour : " + IntegerToString(g_tradesToday) + (InpMaxTradesPerDay > 0 ? "/" + IntegerToString(InpMaxTradesPerDay) : "") + "\n";
   s += "Ce mois-ci : " + FmtMoney(g_monthPL) + StringFormat(" (%d trades)", g_monthTrades) + "   |   Mois précédent : " + FmtMoney(g_prevMonthPL) + "\n";
   s += "Résultat du jour : " + FmtMoney(g_closedPLToday) + "   |   Drawdown : " + DoubleToString(CurrentDrawdownPct(), 2) + "%" +
        (EffMaxDrawdownPct() > 0.0 ? " (max " + DoubleToString(EffMaxDrawdownPct(), 1) + "%)" : "") + "\n";
   if(g_fillCount > 0)
      s += StringFormat("Coût constaté sur %d exécution(s) : écart moyen %.2f pb, glissement moyen %+.2f pb (tests : 0,50 pb, sans glissement)\n",
                        g_fillCount, g_fillSpreadBp / g_fillCount, g_fillSlipBp / g_fillCount);

   ulong ticket = 0;
   int dir = 0;
   if(FindMyPosition(ticket, dir) && PositionSelectByTicket(ticket))
      s += "Position : " + (dir > 0 ? "ACHAT " : "VENTE ") + DoubleToString(PositionGetDouble(POSITION_VOLUME), VolumeDigits()) +
           " @ " + FmtPrice(PositionGetDouble(POSITION_PRICE_OPEN)) + "  SL " + FmtPrice(PositionGetDouble(POSITION_SL)) +
           "  (" + FmtMoney(PositionGetDouble(POSITION_PROFIT)) + ")\n";
   s += "Statut : " + g_status;
   if(StringLen(s) > 2000)
      s = StringSubstr(s, 0, 2000);   // limite d'affichage de Comment()
   Comment(s);
  }

//+------------------------------------------------------------------+
//| Validation des paramètres                                         |
//+------------------------------------------------------------------+
bool ValidateInputs()
  {
   bool ok = true;
   if(InpLookbackDays < 3 || InpLookbackDays > 250)
     {
      Print("IABot: le nombre de séances apprises doit être compris entre 3 et 250");
      ok = false;
     }
   if(InpBandMult <= 0.0 || InpBandMult > 10.0)
     {
      Print("IABot: largeur de la zone invalide (entre 0 et 10)");
      ok = false;
     }
   if(InpFirstDecisionMin < 5 || InpFirstDecisionMin > 360 || InpFirstDecisionMin % 5 != 0 ||
      InpStepMin < 5 || InpStepMin > 360 || InpStepMin % 5 != 0)
     {
      Print("IABot: première décision et intervalle entre décisions doivent être des multiples de 5 minutes (5 à 360)");
      ok = false;
     }
   if(InpMode == OPR_MODE_CLASSIC && (InpRangeMinutes < 1 || InpRangeMinutes > 240 || InpFirstDecisionMin < InpRangeMinutes))
     {
      Print("IABot: OPR classique - le range doit durer de 1 à 240 minutes et se terminer avant la première décision");
      ok = false;
     }
   if(InpFlatBeforeCloseMin < 1 || InpFlatBeforeCloseMin > 120 || InpNoEntryLastMin < 0 || InpNoEntryLastMin > 360)
     {
      Print("IABot: réglages de fin de séance invalides");
      ok = false;
     }
   if(InpDecisionWindowSec < 5 || InpDecisionWindowSec > 290 || InpMaxTradesPerDay < 0)
     {
      Print("IABot: délai d'exécution (5 à 290 secondes) ou nombre de trades par jour invalide");
      ok = false;
     }
   if(InpVolTargetPct < 0.0 || InpVolTargetPct > 10.0 || InpMaxLeverage < 0.0 || InpMaxLeverage > 50.0)
     {
      Print("IABot: volatilité visée (0 à 10 %) ou exposition max (0 à 50) invalide");
      ok = false;
     }
   if(InpStopVolMult < 0.0 || InpStopVolMult > 10.0 || (InpStopVolMult > 0.0 && InpStopVolMult < 0.1))
     {
      Print("IABot: stop de protection invalide (0 = aucun, sinon entre 0,1 et 10 fois la volatilité journalière)");
      ok = false;
     }
   if(InpRiskMode == RISK_FIXED_LOT && InpFixedLot <= 0.0)
     {
      Print("IABot: lot fixe invalide");
      ok = false;
     }
   if(InpMaxLot <= 0.0 || InpMaxSpreadPct < 0.0 || InpMaxSlippagePct < 0.0)
     {
      Print("IABot: lot maximum, spread max ou glissement max invalide");
      ok = false;
     }
   if(InpMaxDailyLossPct > 100.0 || InpMaxDrawdownPct > 100.0)
     {
      Print("IABot: perte journalière max ou drawdown max invalide");
      ok = false;
     }
   if(InpServerGMTWinter < -12 || InpServerGMTWinter > 14)
     {
      Print("IABot: décalage GMT du serveur invalide (-12 à +14)");
      ok = false;
     }
   return ok;
  }

//+------------------------------------------------------------------+
//| Événements                                                        |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(!ValidateInputs())
      return INIT_PARAMETERS_INCORRECT;

   g_isTester = (MQLInfoInteger(MQL_TESTER) != 0);
   ENUM_ACCOUNT_MARGIN_MODE mm = (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE);
   g_isHedging = (mm == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   g_filling = DetectFilling();
   g_gvPrefix = "IAB_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString((long)InpMagic) + "_";
   LoadExtraHolidays();

   // horloge : le premier tick recalcule le décalage de New York et la séance du jour
   g_winterOffsetSec = InpServerGMTWinter * 3600;
   g_offsetKnown = false;
   g_clockServerDay = 0;
   g_nyDay = 0;
   UpdateWinterOffset();

   // protections persistantes
   if(InpResetProtection)
     {
      GVDel("halt");
      GVDel("peak");
      Print("IABot: protection drawdown réarmée");
     }
   g_ddHalt = (GVGet("halt", 0.0) > 0.5);
   g_fillCount = (int)GVGet("fills", 0.0);
   g_fillSpreadBp = GVGet("fillsp", 0.0);
   g_fillSlipBp = GVGet("fillsl", 0.0);
   if(g_fillCount <= 0)
     {
      g_fillCount = 0;
      g_fillSpreadBp = 0.0;
      g_fillSlipBp = 0.0;
     }
   g_peakReady = false;
   InitPeakEquity();
   g_dayStart = 0;
   g_tradesToday = 0;
   g_closedPLToday = 0.0;
   datetime started = TimeCurrent();
   if(started > 0)
     {
      RefreshClock(started);
      UpdateDayAnchor(started);
     }
   ComputeMonthStats();
   g_hadPosition = (CountMyPositions() > 0);
   g_exitPending = false;
   RequestHistory();

   if(_Period != PERIOD_M5)
      Print("IABot: info - le robot calcule sur les bougies M1 et M5 quel que soit le graphique ; M5 est conseillé");
   PrintFormat("IABot: démarré sur %s | %s | compte %s | profil %s : volatilité visée %.2f%%/jour, exposition max x%.1f | stop %.2f x volatilité | perte jour max %.1f%% | drawdown max %.1f%%",
               _Symbol, (InpMode == OPR_MODE_DYNAMIC ? "OPR dynamique" : "OPR classique"), (g_isHedging ? "hedging" : "netting"),
               ProfileName(), EffVolTargetPct(), EffMaxLeverage(), InpStopVolMult, EffDailyLossPct(), EffMaxDrawdownPct());
   if(InpStopVolMult <= 0.0)
      Print("IABot: ATTENTION - aucun stop de protection : en cas de coupure du terminal, la position reste sans protection");
   if(g_ddHalt)
      Print("IABot: ATTENTION - le robot est à l'arrêt (drawdown max atteint précédemment). Réglez 'Réarmer le robot' sur true pour reprendre.");

   EventSetTimer(30);
   g_status = "En attente de l'ouverture de Wall Street";
   UpdatePanel(true);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(g_peakEquity > 0.0)
      GVSet("peak", g_peakEquity);
   Comment("");
   PrintFormat("IABot: arrêté (raison %d)", reason);
  }

void OnTimer()
  {
   UpdatePanel(true);
  }

void OnTick()
  {
   datetime now = TimeCurrent();
   RefreshClock(now);
   UpdateDayAnchor(now);
   UpdateProtections();

   datetime ny = now + g_nyShiftSec;
   datetime nyDay = DayStart(ny);
   if(nyDay != g_nyDay)
      StartNewDay(nyDay);
   int sec = SecondOfDay(ny);
   int m = sec / 60;
   bool inSession = (g_closeMin > 0 && m >= NY_OPEN_MIN && m < g_flatMin);

   // suivi de la position : disparition (stop touché), fin de séance, sortie en attente
   int npos = (PositionsTotal() > 0) ? CountMyPositions() : 0;
   if(npos == 0 && g_hadPosition)
     {
      g_hadPosition = false;
      g_exitPending = false;
      ComputeTodayStats();
      ComputeMonthStats();
      Print("IABot: position clôturée hors décision (stop de protection ou intervention manuelle)");
     }
   if(npos > 0)
     {
      g_hadPosition = true;
      if((!inSession || g_exitPending) && now - g_lastCloseTry >= 5)
        {
         g_lastCloseTry = now;
         string reason = "sortie suiveuse";
         if(!inSession)
            reason = (g_closeMin > 0 && m >= g_flatMin) ? "fin de séance" : "position hors séance";
         CloseAllMine(reason);
         if(CountMyPositions() == 0)
           {
            g_hadPosition = false;
            g_exitPending = false;
            ComputeTodayStats();
            ComputeMonthStats();
           }
        }
     }

   if(!inSession)
     {
      if(g_closeMin <= 0)
         g_status = "Wall Street fermé aujourd'hui";
      else
         if(m < NY_OPEN_MIN)
            g_status = "En attente de l'ouverture de Wall Street (" + FmtMinute(NY_OPEN_MIN) + " New York)";
         else
            g_status = "Séance terminée - aucune position gardée la nuit";
      UpdatePanel(false);
      return;
     }

   // niveaux du jour : calculés dès l'ouverture (nouvel essai toutes les 10 secondes si l'historique n'est pas prêt)
   if(!g_sessionReady && !g_sessionInvalid && now - g_lastPrepareTry >= 10)
     {
      g_lastPrepareTry = now;
      string why = "";
      int rc = PrepareSession(why);
      if(rc == 0)
        {
         g_sessionReady = true;
         MqlDateTime d;
         TimeToStruct(g_nyDay, d);
         PrintFormat("IABot: séance du %04d.%02d.%02d prête - ouverture %s, clôture veille %s, volatilité %.2f%%/jour, exposition x%.2f%s",
                     d.year, d.mon, d.day, FmtPrice(g_sessOpen), FmtPrice(g_prevClose), g_dailyVol * 100.0, TargetExposure(),
                     (g_closeMin < NY_CLOSE_MIN ? " (demi-séance)" : ""));
         g_status = "Séance prête - première décision à " + FmtMinute(NY_OPEN_MIN + InpFirstDecisionMin) + " (New York)";
        }
      else
        {
         g_status = why;
         if(rc == 3)
           {
            g_sessionInvalid = true;
            Print("IABot: pas de cotation à l'ouverture de Wall Street - aucune décision aujourd'hui");
           }
         else
            RequestHistory();
        }
     }
   if(InpMode == OPR_MODE_CLASSIC && g_sessionReady && !g_rangeTried && m >= NY_OPEN_MIN + InpRangeMinutes)
      ComputeClassicRange();

   // repère de décision : première cotation de la minute du repère. Passé le délai d'exécution (coupure de connexion,
   // redémarrage), il n'y a plus d'entrée, mais la sortie suiveuse d'une position ouverte reste vérifiée.
   int first = NY_OPEN_MIN + InpFirstDecisionMin;
   if(g_sessionReady && m >= first)
     {
      int j = (m - first) / InpStepMin;
      int mk = first + j * InpStepMin;
      if(j < g_nMarks && g_markDone != mk)
        {
         bool inTime = (sec - mk * 60 < InpDecisionWindowSec);
         if(inTime || (PositionsTotal() > 0 && CountMyPositions() > 0))
           {
            if(ProcessDecision(mk, j, inTime))
               g_markDone = mk;
           }
         else
            g_markDone = mk;
        }
     }
   UpdatePanel(false);
  }

//+------------------------------------------------------------------+
//| Critère personnalisé pour l'optimisation (testeur de stratégie)   |
//+------------------------------------------------------------------+
double OnTester()
  {
   double trades = TesterStatistics(STAT_TRADES);
   double profit = TesterStatistics(STAT_PROFIT);
   double pf = TesterStatistics(STAT_PROFIT_FACTOR);
   double ddPct = TesterStatistics(STAT_EQUITY_DDREL_PERCENT);
   if(trades < 30.0 || profit <= 0.0)
      return 0.0;
   // récompense la régularité : PF, nombre de trades et faible drawdown
   return (pf - 1.0) * MathSqrt(trades) * (100.0 - MathMin(ddPct, 99.0)) / 100.0;
  }
//+------------------------------------------------------------------+
