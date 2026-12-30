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
#property version     "1.10"
#property description "Robot autonome OPR dynamique sur indice US (Nasdaq 100) : cassure du range d'ouverture de Wall Street,"
#property description "zone de bruit apprise sur les dernières séances, décisions toutes les 30 minutes sur bougie clôturée,"
#property description "sortie suiveuse, taille selon la volatilité, stop de protection, aucune position gardée la nuit."

//+------------------------------------------------------------------+
//| Constantes : séance de Wall Street en heure de New York           |
//+------------------------------------------------------------------+
#define NY_OPEN_MIN   570      // 09h30 : ouverture (15h30 à Paris)
#define NY_CLOSE_MIN  960      // 16h00 : clôture
#define NY_EARLY_MIN  780      // 13h00 : clôture des demi-séances
#define FLOW_SETTLE_SEC 30     // délai laissé à l'historique du compte pour montrer un dépôt ou un retrait
#define CLOCK_TOL_SEC 1200     // écart toléré entre une mesure d'horloge et l'heure entière la plus proche
#define VOL_DAYS      14       // rendements journaliers utilisés pour la volatilité
#define DST_TEST_DAYS 3        // séances concordantes exigées pour corriger la règle d'heure d'été du serveur...
#define DST_TEST_WINDOW 6      // ...parmi les dernières séances lisibles où deux règles diffèrent, sans qu'aucune ne montre l'inverse
#define DST_SCAN_DAYS 250      // jours parcourus en arrière pour trouver ces séances (les règles américaine et européenne ne diffèrent que 3 à 4 semaines par an)
#define DST_TEST_HI   0.4      // test d'ouverture : au-dessus, Wall Street a ouvert à l'heure testée
#define DST_TEST_LO   0.0      // au-dessous, une heure plus tard
#define DST_OPEN_CUT  -0.3     // côté ouverture seul (heure testée contre heure suivante) : au-dessus, la séance a commencé à l'heure testée
#define DST_HOUR_BARS 9        // bougies M5 (sur 12) qu'une heure de séance doit compter pour être lue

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
input bool                InpUseGap             = true;                // OPR dynamique : ancrage ouverture + clôture de la veille
input int                 InpRangeMinutes       = 15;                  // OPR classique : durée du range d'ouverture (minutes)
input int                 InpFirstDecisionMin   = 30;                  // Première décision : min après l'ouverture (30 = 16h00 Paris)
input int                 InpStepMin            = 30;                  // Minutes entre deux décisions
input int                 InpNoEntryLastMin     = 0;                   // Pas d'entrée dans les X dernières minutes (0 = sans limite)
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
input double              InpStopVolMult        = 1.0;                 // Stop = x volatilité journalière (0 = aucun, déconseillé)
input double              InpFixedLot           = 0.10;                // Lot fixe (mode lot fixe)
input double              InpMaxLot             = 500.0;               // Lot maximum
input double              InpMaxDailyLossPct    = -1.0;                // Perte journalière max en % (-1 = selon le profil, 0 = off)
input bool                InpCloseOnDailyLoss   = true;                // Fermer la position si la perte journalière est atteinte
input double              InpMaxDrawdownPct     = -1.0;                // Drawdown max depuis le sommet en % (-1 = profil, 0 = off)
input bool                InpCloseOnMaxDD       = true;                // Fermer la position si le drawdown max est atteint
input bool                InpResetProtection    = false;               // Réarmer après un arrêt drawdown (puis remettre sur false)
input double              InpMaxSpreadPct       = 0.05;                // Spread max à l'entrée en % du prix (0 = off)
input double              InpMaxSlippagePct     = 0.03;                // Glissement max en % du prix (exécution instantanée seulement)

input group "=== Horaires ==="
input bool                InpAutoGMT            = true;                // Détecter le décalage GMT du serveur (compte réel ou démo)
input int                 InpServerGMTWinter    = 2;                   // Décalage GMT du serveur en hiver (testeur ou réglage manuel)
input ENUM_DST_RULE       InpServerDST          = DST_RULE_US;         // Heure d'été appliquée par le serveur du courtier
input bool                InpAutoDST            = true;                // Corriger cette règle d'après les cotations (indices US)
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
long     g_login           = 0;       // compte pour lequel les valeurs mémorisées ont été relues

// horloge
int      g_winterOffsetSec = 7200;    // décalage GMT du serveur en hiver (secondes)
int      g_dstRule         = 0;       // règle d'heure d'été du serveur en vigueur : 0 États-Unis, 1 Europe, 2 aucune (le réglage, corrigé d'après les cotations)
datetime g_dstCheckDay     = 0;       // jour de New York du dernier contrôle de cette règle (testeur, réglage manuel)
int      g_clockOddMonth   = 0;       // mois (année x 12 + mois) du dernier avertissement « l'heure ne correspond pas aux cotations »
bool     g_offsetKnown     = false;   // décalage mesuré sur le serveur (hors testeur)
datetime g_clockServerDay  = 0;       // jour serveur pour lequel le décalage New York est calculé
int      g_nyShiftSec      = -25200;  // heure de New York = heure serveur + ce décalage
datetime g_extraHolidays[];           // jours fermés ajoutés par l'utilisateur (minuit)
datetime g_clockWarnDay    = 0;       // jour serveur du dernier avertissement d'horloge (une ligne par jour)
bool     g_clockDoubt      = false;   // décalage GMT du serveur non confirmé par les cotations : aucune nouvelle entrée
int      g_clockBadTicks   = 0;       // cotations successives sans confirmation du décalage GMT
datetime g_clockBadSince   = 0;       // heure de la première de ces cotations
int      g_knownWinterSec  = 0;       // dernier décalage d'hiver confirmé
bool     g_clockLogged     = false;   // l'heure d'ouverture utilisée a été écrite dans le journal
int      g_clockLogKey     = -1;      // heures d'ouverture (serveur et Paris) et saison annoncées par la dernière de ces lignes
datetime g_clockLogDay     = 0;       // réglage manuel : dernier jour de New York où cette ligne a été réexaminée
bool     g_clockFirst      = true;    // aucun relevé d'horloge confirmé depuis le démarrage (lignes d'information)
double   g_winterSaved     = 0.0;     // décalage d'hiver mémorisé, tel qu'écrit dans les variables du terminal (0 = aucun)
datetime g_blindAlertDay   = 0;       // jour de la dernière alerte « position non surveillée, heure inconnue »
datetime g_prevTick        = 0;       // heure de la cotation précédente
datetime g_tickGmt         = 0;       // heure GMT de l'ordinateur à la dernière cotation (mesure du temps écoulé depuis)

// séance du jour (heure de New York)
datetime g_nyDay           = 0;       // jour en cours (minuit, horloge de New York)
int      g_closeMin        = 0;       // minute de clôture de la séance (0 = marché fermé)
int      g_flatMin         = 0;       // minute à partir de laquelle tout est fermé
int      g_flatCutMin      = 0;       // minutes dont la fermeture du jour est avancée : le courtier s'arrête avant Wall Street
datetime g_openServer      = 0;       // heure serveur de l'ouverture de Wall Street
bool     g_sessionReady    = false;   // niveaux du jour calculés
bool     g_sessionInvalid  = false;   // séance inexploitable : aucune décision aujourd'hui
datetime g_lastPrepareTry  = 0;
datetime g_notReadyLogDay  = 0;       // jour pour lequel la raison des niveaux indisponibles a été journalisée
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
datetime g_lastStopTry     = 0;       // dernière tentative de pose d'un stop manquant
datetime g_lastCloseAlert  = 0;       // dernière alerte « fermeture impossible »
datetime g_closeFailSince  = 0;       // début d'une série d'échecs de fermeture (0 = aucun)
datetime g_openAlertDay    = 0;       // jour pour lequel l'alerte de position encore ouverte après la fermeture est partie
bool     g_dupWarned       = false;   // plusieurs positions du robot à la fois : avertissement déjà donné
ulong    g_closedTicket    = 0;       // compte netting : position dont le serveur a confirmé la clôture complète
ulong    g_closeSentTicket = 0;       // compte netting : position dont un ordre de clôture est parti, résultat incertain
datetime g_closeSentTime   = 0;
datetime g_closeAckTime    = 0;       // ordre de clôture du robot accepté, ou resté sans réponse, la position étant encore listée
string   g_posGvName       = "";      // variable globale du terminal, commune à tous les comptes : compte qui porte une
bool     g_posMarked       = false;   // position du robot (pour voir que le terminal a changé de compte en cours de position)
string   g_prevSymbol      = "";      // symbole et numéro magique de l'initialisation précédente : ils ne sont jamais
ulong    g_prevMagic       = 0;       // remis à zéro, pour reconnaître un changement fait en cours de position

// compte
datetime g_dayStart        = 0;       // journée en cours des limites journalières (minuit, horloge de New York)
datetime g_dayStartServer  = 0;       // la même, en heure du serveur
double   g_dayStartBalance = 0.0;     // fonds (solde + crédit) au début de la journée
bool     g_dailyHalt       = false;
bool     g_ddHalt          = false;
double   g_peakEquity      = 0.0;
double   g_peakSaved       = 0.0;
bool     g_peakReady       = false;
long     g_dayBalMsc       = 0;       // instant (ms) du relevé du solde de début de journée
long     g_peakMsc         = 0;       // instant (ms) du sommet d'equity mémorisé
long     g_lastFlowMsc     = 0;       // dernière opération de solde (dépôt, retrait) vue dans l'historique
long     g_dayFlowTk       = -1;      // numéro de la dernière opération de solde connue au relevé du solde du jour (-1 = inconnu)
long     g_peakFlowTk      = -1;      // idem pour le sommet d'equity
long     g_lastFlowTk      = 0;       // numéro de la dernière opération de solde vue dans l'historique (0 = aucune)
double   g_flowBalance     = -1.0;    // fonds (solde + crédit) lors de la dernière lecture des dépôts et retraits
datetime g_balChangeTime   = 0;       // dernière variation des fonds constatée
bool     g_lossCheckPending = false;  // limite de perte franchie juste après une variation des fonds : contrôle différé
double   g_dayFlow         = 0.0;     // dépôts - retraits depuis le relevé du solde de début de journée
double   g_peakFlow        = 0.0;     // dépôts - retraits depuis le sommet d'equity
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
   // nombre de décimales nécessaires pour écrire le pas exactement (0.25 -> 2, 0.1 -> 1, 1 -> 0)
   int d = 0;
   double scaled = step;
   while(d < 8 && MathAbs(scaled - MathRound(scaled)) > 1e-7)
     {
      scaled *= 10.0;
      d++;
     }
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

// heure d'été d'un serveur à une date donnée, selon une règle : 0 États-Unis, 1 Europe, 2 aucune
bool RuleDST(const int rule, const datetime serverTime)
  {
   if(rule == 0)
      return IsUSDST(serverTime);
   if(rule == 1)
      return IsEUDST(serverTime);
   return false;
  }

string RuleName(const int rule)
  {
   if(rule == 0)
      return "américaine";
   if(rule == 1)
      return "européenne";
   return "aucune";
  }

// heure d'été du serveur du courtier, selon la règle en vigueur
bool ServerDST(const datetime serverTime)
  {
   return RuleDST(g_dstRule, serverTime);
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

// arrondit un écart d'horloge (secondes) à l'heure entière la plus proche ; `resid` = ce qui dépasse
int RoundToHour(const long diff, long &resid)
  {
   int h = (int)(MathRound((double)diff / 3600.0) * 3600.0);
   resid = diff - h;
   return h;
  }

// écart (secondes) entre l'heure de l'ordinateur et l'heure du serveur, arrondi au quart d'heure ; 0 dans le testeur
int LocalMinusServerSec()
  {
   if(g_isTester)
      return 0;
   datetime loc = TimeLocal();
   datetime srv = TimeTradeServer();
   if(loc <= 0 || srv <= 0)
      return 0;
   return (int)(MathRound((double)(loc - srv) / 900.0) * 900.0);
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

// activité d'une heure de cotations : somme des amplitudes (haut - bas) des bougies M5 commencées dans [from, from + 1 h) ;
// bars = nombre de ces bougies (12 pour une heure cotée sans interruption)
double HourActivity(const datetime from, int &bars)
  {
   bars = 0;
   int sh = iBarShift(_Symbol, PERIOD_M5, from + 3300, false);
   if(sh < 0)
      return 0.0;
   double sum = 0.0;
   for(int k = sh; k < sh + 13; k++)
     {
      datetime bt = iTime(_Symbol, PERIOD_M5, k);
      if(bt == 0 || bt < from)
         break;
      if(bt >= from + 3600)
         continue;
      double h = iHigh(_Symbol, PERIOD_M5, k);
      double l = iLow(_Symbol, PERIOD_M5, k);
      if(h > 0.0 && l > 0.0 && h >= l)
        {
         sum += h - l;
         bars++;
        }
     }
   return sum;
  }

// Ce que montrent les cotations d'une journée passée sur l'ouverture de Wall Street, supposée à l'instant `e` (heure
// serveur) : 1 = ouvert à `e`, -1 = ouvert une heure plus tard, 0 = rien de net, -2 = journée illisible.
// Quatre heures sont lues : celle qui suit `e`, la suivante, celle qui précède la clôture supposée (e + 6 h 30) et
// celle qui la suit. Deux mesures doivent s'accorder.
// - Le test d'ouverture `t` : log(1re heure / 2e heure) + log(heure avant la clôture / heure après). Ouverture à `e` :
//   la 1re heure de séance est la plus active et le marché se calme après la clôture, résultat nettement positif
//   (médiane +2,0 sur 2013-2023 ; +1,2 les jours où le flux cote jusqu'à 17h00 New York, 1 % des séances sous +0,2).
//   Ouverture une heure plus tard : l'heure qui suit `e` est encore l'avant-séance et l'heure qui suit « la clôture »
//   est la dernière heure de séance, résultat négatif (médiane -1,0 ; 1 % des séances au-dessus de +0,1).
// - Le côté ouverture seul (1er terme) : +0,3 en médiane quand la séance commence à `e` (1 % des séances sous -0,2),
//   -0,9 quand l'heure testée est encore l'avant-séance. Il ne dépend pas de ce que le courtier cote après la clôture :
//   un flux coupé avant la clôture, qui gonfle le 2e terme, ne passe pas pour une ouverture plus tôt.
// Une heure de séance trouée (moins de 9 bougies M5 sur 12) ne prouve rien : les heures qui sont en séance dans
// l'hypothèse retenue doivent toutes être lisibles.
int OpenEvidence(const datetime e, double &t)
  {
   t = 0.0;
   int nb = 0;
   int nb2 = 0;
   int ncp = 0;
   int nc = 0;
   double b = HourActivity(e, nb);
   double b2 = HourActivity(e + 3600, nb2);
   double cp = HourActivity(e + 330 * 60, ncp);
   double c = HourActivity(e + 390 * 60, nc);
   // ces deux heures sont en séance dans les deux hypothèses : sans elles la journée ne dit rien
   if(nb2 < DST_HOUR_BARS || ncp < DST_HOUR_BARS || b2 <= 0.0 || cp <= 0.0)
      return -2;
   double fl = 0.02 * (b + b2 + cp);     // une heure sans cotation compte pour une activité très faible, pas nulle
   double a = MathLog((b + fl) / (b2 + fl));
   t = a - MathLog((c + fl) / (cp + fl));
   if(t > DST_TEST_HI && a > DST_OPEN_CUT && nb >= DST_HOUR_BARS)
      return 1;                          // l'heure qui suit `e` est la 1re heure de séance
   if(t < DST_TEST_LO && a < DST_OPEN_CUT && nc >= DST_HOUR_BARS)
      return -1;                         // l'heure qui suit « la clôture » est la dernière heure de séance
   return 0;
  }

// L'heure de départ (décalage GMT d'hiver du réglage, ou décalage mesuré sur un compte) est-elle contredite par les
// cotations ? Les séances que la règle en vigueur et la règle `r` placent à la même heure ne départagent pas ces
// règles, mais elles montrent si cette heure est juste. Renvoie true quand, sur les 6 dernières de ces séances, au
// moins 2 montrent l'ouverture de Wall Street une heure plus tôt, ou au moins 2 une heure plus tard : aucune règle
// d'heure d'été ne corrige cela. Sur 2013-2023, une horloge juste n'est jamais contredite ainsi (aucune fenêtre sur
// 2 799), une horloge fausse d'une heure l'est presque toujours (2 fenêtres sur 2 796 y échappent).
bool BaseClockContradicted(const datetime today, const int r, const int wCur, const int wAlt)
  {
   int n = 0;
   int nLate = 0;
   int nEarly = 0;
   datetime day = today;
   for(int k = 1; k <= DST_SCAN_DAYS && n < DST_TEST_WINDOW; k++)
     {
      day -= 86400;
      if(SessionCloseMinute(day) != NY_CLOSE_MIN)
         continue;                       // séances complètes seulement
      datetime gmtOpen = day + NY_OPEN_MIN * 60 + 18000 - (IsUSDST(day) ? 3600 : 0);
      int offCur = wCur + (RuleDST(g_dstRule, gmtOpen + wCur) ? 3600 : 0);
      int offAlt = wAlt + (RuleDST(r, gmtOpen + wAlt) ? 3600 : 0);
      if(offCur != offAlt)
         continue;
      double t = 0.0;
      int at = OpenEvidence(gmtOpen + offCur, t);
      int before = OpenEvidence(gmtOpen + offCur - 3600, t);
      if(at == -2 && before == -2)
         continue;                       // journée illisible
      n++;
      if(at == -1)
         nLate++;
      if(before == 1)
         nEarly++;
     }
   return (nLate >= 2 || nEarly >= 2);
  }

// Règle d'heure d'été du serveur, contrôlée dans les cotations. Le testeur ne peut pas mesurer l'heure du serveur, et
// sur un compte la mesure ne dit rien des séances passées : une règle mal choisie (serveur à l'heure d'été européenne
// lu avec la règle américaine, par exemple) décale d'une heure les séances de quelques semaines par an. Chaque autre
// règle est comparée à la règle en vigueur sur les dernières séances lisibles où elles placent Wall Street à une
// heure d'écart, de la plus récente à la plus ancienne : elle est adoptée quand 3 de ces séances, parmi les 6
// dernières, montrent l'ouverture à son heure. Une seule séance qui la montre à l'heure de la règle en vigueur arrête
// l'examen : rien ne change. Rien ne change non plus quand les séances que les deux règles placent à la même heure
// montrent une ouverture décalée d'une heure : c'est alors le décalage GMT lui-même qui est faux (réglage dans le
// testeur, fuseau horaire de l'ordinateur sur un compte), et CheckClockAgainstQuotes dit à l'utilisateur quoi vérifier.
// anchored = le décalage GMT du moment est mesuré (compte) : toute règle doit le redonner, seules les séances passées
// les départagent. Sinon (testeur, réglage manuel) le décalage d'hiver est celui du réglage.
// Renvoie true quand la règle vient de changer.
bool CheckDstRule(const datetime now, const bool anchored, const int measuredOff)
  {
   int offNow = anchored ? measuredOff : ServerGMTOffsetSec(now);
   int wCur = anchored ? offNow - (RuleDST(g_dstRule, now) ? 3600 : 0) : g_winterOffsetSec;
   datetime est = now - offNow - 18000;
   datetime today = DayStart(est + (IsUSDST(est) ? 3600 : 0));
   for(int r = 0; r < 3; r++)
     {
      if(r == g_dstRule)
         continue;
      int wAlt = anchored ? offNow - (RuleDST(r, now) ? 3600 : 0) : g_winterOffsetSec;
      double sum = 0.0;
      int n = 0;                         // séances lisibles examinées
      int nFor = 0;                      // séances qui montrent l'ouverture à l'heure de l'autre règle
      int altEarly = -1;                 // 1 = l'autre règle place l'ouverture une heure plus tôt, 0 = une heure plus tard
      bool clear = true;
      datetime day = today;
      for(int k = 1; k <= DST_SCAN_DAYS && n < DST_TEST_WINDOW && nFor < DST_TEST_DAYS && clear; k++)
        {
         day -= 86400;
         if(SessionCloseMinute(day) != NY_CLOSE_MIN)
            continue;                    // séances complètes seulement
         datetime gmtOpen = day + NY_OPEN_MIN * 60 + 18000 - (IsUSDST(day) ? 3600 : 0);
         int offCur = wCur + (RuleDST(g_dstRule, gmtOpen + wCur) ? 3600 : 0);
         int offAlt = wAlt + (RuleDST(r, gmtOpen + wAlt) ? 3600 : 0);
         if(offCur == offAlt)
            continue;                    // les deux règles placent cette séance à la même heure : elle ne départage rien
         if(MathAbs(offCur - offAlt) != 3600)
           {
            clear = false;
            break;
           }
         double t = 0.0;
         int ev = OpenEvidence(gmtOpen + MathMin(offCur, offAlt), t);
         if(ev == -2)
            continue;                    // cotations incomplètes : la séance ne compte pas
         int ae = (offAlt < offCur) ? 1 : 0;
         if(altEarly < 0)
            altEarly = ae;
         int want = (ae == 1) ? 1 : -1;  // ce que la séance doit montrer pour donner raison à l'autre règle
         if(ev == -1 && want == 1)
           {
            // « ouvert une heure plus tard » donnerait raison à la règle en vigueur, mais ne vaut que si l'heure
            // testée a été cotée : sans elle, rien ne distingue une avant-séance d'un trou dans les cotations, et
            // la séance ne compte pas
            int firstBars = 0;
            HourActivity(gmtOpen + MathMin(offCur, offAlt), firstBars);
            if(firstBars < DST_HOUR_BARS)
               continue;
           }
         // une séance qui donne raison à la règle en vigueur : rien ne change
         if(altEarly != ae || ev == -want)
           {
            clear = false;
            break;
           }
         n++;
         if(ev == want)
           {
            sum += t;
            nFor++;
           }
        }
      if(!clear || nFor < DST_TEST_DAYS)
         continue;
      if(BaseClockContradicted(today, r, wCur, wAlt))
         continue;                       // l'heure de départ est fausse : changer de règle n'y changerait rien
      PrintFormat("IABot: heure d'été du serveur - sur %d des %d dernières séances où les règles %s et %s placent Wall Street à une heure d'écart, les cotations montrent l'ouverture à l'heure de la règle %s, et sur aucune à l'heure de l'autre (test d'ouverture %+.2f) : elle est adoptée. Pour ne plus voir cette ligne, réglez 'Heure d'été appliquée par le serveur' sur cette règle.",
                  nFor, n, RuleName(g_dstRule), RuleName(r), RuleName(r), sum / nFor);
      g_dstRule = r;
      if(!anchored)
         g_winterOffsetSec = wAlt;
      g_clockLogged = false;             // la ligne de contrôle de l'heure est réécrite avec la nouvelle règle
      return true;
     }
   return false;
  }

// Contrôle de cohérence : sur les 3 dernières séances lisibles, les cotations doivent montrer l'ouverture de Wall
// Street à l'heure où le robot la place. Si toutes la montrent une heure plus tôt, ou toutes une heure plus tard,
// aucune règle d'heure d'été ne l'explique (décalage GMT du serveur mal réglé dans le testeur ou en réglage manuel,
// fuseau horaire de l'ordinateur faux sur un compte) : l'utilisateur est prévenu, une fois par mois.
void CheckClockAgainstQuotes(const datetime nyToday)
  {
   int n = 0;
   int nLate = 0;
   int nEarly = 0;
   datetime day = nyToday;
   for(int k = 1; k <= 12 && n < DST_TEST_DAYS; k++)
     {
      day -= 86400;
      if(SessionCloseMinute(day) != NY_CLOSE_MIN)
         continue;
      datetime e = NYToServer(day + NY_OPEN_MIN * 60);
      double t = 0.0;
      int at = OpenEvidence(e, t);
      int before = OpenEvidence(e - 3600, t);
      if(at == -2 && before == -2)
         continue;                       // journée illisible
      n++;
      if(at == -1)
         nLate++;
      if(before == 1)
         nEarly++;
     }
   if(n < DST_TEST_DAYS)
      return;
   string when = "";
   if(nEarly == n)
      when = "une heure plus tôt";
   else
      if(nLate == n)
         when = "une heure plus tard";
   if(when == "")
      return;
   MqlDateTime d;
   TimeToStruct(nyToday, d);
   if(g_clockOddMonth == d.year * 12 + d.mon)
      return;
   g_clockOddMonth = d.year * 12 + d.mon;
   string m = StringFormat("IABot: ATTENTION - d'après les cotations des %d dernières séances, Wall Street ouvre %s que l'heure calculée par le robot (%s heure serveur). %s",
               n, when, FmtMinute(SecondOfDay(NYToServer(nyToday + NY_OPEN_MIN * 60)) / 60),
               ((g_isTester || !InpAutoGMT) ? "Vérifiez les paramètres 'Horaires' (décalage GMT du serveur en hiver, heure d'été du serveur) en les comparant au graphique de votre courtier : l'ouverture de 09h30 à New York est la bougie où l'activité bondit."
                : "Vérifiez l'heure et le fuseau horaire de l'ordinateur."));
   Print(m);
   if(!g_isTester)
      Alert(m);
  }

// l'heure de New York est-elle connue ? Toujours dans le testeur ou en réglage manuel ; sur un compte, dès que le
// décalage GMT du serveur a été confirmé une fois par une cotation (à ce lancement, ou à un lancement précédent :
// il est alors relu dans les variables du terminal, et reste à reconfirmer avant toute nouvelle entrée)
bool ClockTrusted()
  {
   return (g_isTester || !InpAutoGMT || g_offsetKnown);
  }

// Mesure le décalage GMT du serveur (compte réel ou démo) ou applique le réglage manuel (testeur).
// tickTime = heure serveur de la cotation en cours de traitement (OnTick) ; 0 = pas de cotation (OnInit) : la mesure
// est alors provisoire. Renvoie true quand le décalage est confirmé pour ce jour serveur ; false = nouvelle mesure à la
// cotation suivante, et aucune nouvelle entrée d'ici là.
// Deux lectures sont comparées : l'heure serveur estimée par le terminal (TimeTradeServer, calculée à partir de
// l'horloge de l'ordinateur) et l'heure de la cotation, donnée par le serveur lui-même. Elles doivent tomber sur la
// même heure entière, à 20 minutes près (les serveurs des courtiers sont réglés sur des heures entières) : une horloge
// d'ordinateur en avance ou en retard de quelques minutes est donc sans effet.
bool UpdateWinterOffset(const datetime tickTime)
  {
   if(g_isTester || !InpAutoGMT)
     {
      g_winterOffsetSec = InpServerGMTWinter * 3600;
      g_clockDoubt = false;
      return true;
     }
   if(!TerminalInfoInteger(TERMINAL_CONNECTED))
      return false;                    // pas de connexion : l'heure serveur estimée n'est pas fiable
   datetime srv = TimeTradeServer();
   datetime gmt = TimeGMT();
   if(srv <= 0 || gmt <= 0)
      return false;
   long residT = 0;
   int measured = RoundToHour((long)(srv - gmt), residT);
   bool cleanT = (residT >= -CLOCK_TOL_SEC && residT <= CLOCK_TOL_SEC && measured >= -43200 && measured <= 50400);
   int winter = measured - (ServerDST(srv) ? 3600 : 0);
   if(tickTime <= 0)
     {
      // OnInit : aucune cotation pour confirmer. Mesure provisoire, qui ne sert qu'à l'affichage
      if(cleanT && !g_offsetKnown)
         g_winterOffsetSec = winter;
      return false;
     }
   long residQ = 0;
   int byTick = RoundToHour((long)(tickTime - gmt), residQ);
   bool cleanQ = (residQ >= -CLOCK_TOL_SEC && residQ <= CLOCK_TOL_SEC);
   if(!cleanT || !cleanQ || byTick != measured)
     {
      // pas de confirmation : le décalage déjà confirmé reste en vigueur, aucune nouvelle entrée en attendant
      g_clockDoubt = true;
      if(g_clockBadTicks == 0)
         g_clockBadSince = tickTime;
      g_clockBadTicks++;
      if(cleanT && !g_offsetKnown)
         g_winterOffsetSec = winter;
      // un désaccord passager est banal (dernière cotation connue reçue à la connexion, terminal pas encore synchronisé) :
      // on ne prévient que s'il dure plus d'une minute, une fois par jour
      if(g_clockBadTicks >= 3 && tickTime - g_clockBadSince >= 60 && g_clockWarnDay != DayStart(tickTime))
        {
         g_clockWarnDay = DayStart(tickTime);
         string m = StringFormat("IABot: ATTENTION - heure du serveur non confirmée : écart avec l'heure GMT de l'ordinateur de %+d min d'après le terminal, de %+d min d'après les cotations (attendu : le même nombre entier d'heures)",
                                 (int)((srv - gmt) / 60), (int)((tickTime - gmt) / 60));
         Print(m);
         Print("IABot: aucune nouvelle entrée tant que l'heure n'est pas confirmée. Vérifiez l'heure et le fuseau horaire de l'ordinateur ; si l'écart persiste, désactivez 'Détecter le décalage GMT du serveur' et réglez le décalage à la main");
         Alert(m);
        }
      return false;
     }
   // règle d'heure d'été contrôlée dans les cotations, la mesure servant de point fixe : un serveur qui change d'heure à
   // d'autres dates que la règle choisie n'est plus pris pour un changement de son décalage d'hiver
   if(InpAutoDST)
     {
      for(int pass = 0; pass < 3 && CheckDstRule(tickTime, true, measured); pass++)
         winter = measured - (ServerDST(srv) ? 3600 : 0);
     }
   bool changed = (g_offsetKnown && winter != g_knownWinterSec);
   if(changed)
     {
      string m = StringFormat("IABot: ATTENTION - le décalage GMT d'hiver du serveur a changé (GMT%+d h, GMT%+d h auparavant)",
                              winter / 3600, g_knownWinterSec / 3600);
      m += ". Deux causes possibles. 1) L'heure ou le fuseau horaire de cet ordinateur a été modifié depuis la dernière mesure : même si vous venez de le corriger, refaites le contrôle de l'heure avec la ligne « Wall Street ouvre aujourd'hui » que le robot réécrit dans le journal, au plus tard au prochain jour de séance (une heure réglée à la main sans corriger le fuseau horaire fausse la mesure).";
      m += " 2) Le serveur vient de changer d'heure (mars, fin octobre ou début novembre) à une date que le réglage 'Heure d'été appliquée par le serveur' ne prévoit pas : corrigez ce réglage, sinon les séances précédentes sont lues avec une heure de décalage";
      Print(m);
      Alert(m);
      g_clockLogged = false;           // la ligne de contrôle de l'heure est réécrite avec la nouvelle mesure
     }
   if(g_clockFirst || winter != g_knownWinterSec)
      PrintFormat("IABot: serveur du courtier à GMT%+d h actuellement (GMT%+d h en hiver)", measured / 3600, winter / 3600);
   if(g_clockFirst && !changed && winter != InpServerGMTWinter * 3600)
     {
      PrintFormat("IABot: info - décalage mesuré (GMT%+d h en hiver) différent du réglage 'Décalage GMT du serveur en hiver' (GMT%+d h)",
                  winter / 3600, InpServerGMTWinter);
      Print("IABot: info - le testeur de stratégie ne peut pas mesurer l'heure : il utilise ce réglage et la règle d'heure d'été. Reportez-y les valeurs de votre courtier avant un backtest");
     }
   g_winterOffsetSec = winter;
   g_knownWinterSec = winter;
   g_offsetKnown = true;
   g_clockDoubt = false;
   g_clockBadTicks = 0;
   g_clockFirst = false;
   return true;
  }

// Décalage New York - serveur, recalculé une fois par jour serveur. freshTick = `now` est l'heure de la cotation en
// cours de traitement (OnTick) : seule occasion de confirmer le décalage GMT du serveur.
void RefreshClock(const datetime now, const bool freshTick)
  {
   datetime sd = DayStart(now);
   if(sd == g_clockServerDay)
      return;
   int oldShift = g_nyShiftSec;
   if(UpdateWinterOffset(freshTick ? now : (datetime)0))
      g_clockServerDay = sd;           // décalage établi pour ce jour serveur ; sinon nouvelle mesure à la cotation suivante
   g_nyShiftSec = (int)(ServerToNY(now) - now);
   if(g_nyShiftSec != oldShift && g_nyDay != 0)
     {
      g_nyDay = 0;                     // l'heure de New York a changé : la séance du jour est recalculée
      g_dayStart = 0;
     }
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
   // la saisie d'un paramètre texte est limitée par MetaTrader (une vingtaine de dates) : ce que le robot a
   // réellement lu est écrit dans le journal
   int nb = ArraySize(g_extraHolidays);
   if(nb > 0)
     {
      string liste = "";
      for(int k = 0; k < nb; k++)
         liste += (k > 0 ? " " : "") + TimeToString(g_extraHolidays[k], TIME_DATE);
      PrintFormat("IABot: %d jour(s) fermé(s) supplémentaire(s) pris en compte : %s", nb, liste);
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

// Écrit tout de suite les variables globales sur le disque. Sans cela le terminal ne les enregistre qu'à sa fermeture
// normale : après une coupure brutale (panne, redémarrage forcé du VPS), l'arrêt drawdown et le solde de début de
// journée seraient oubliés.
void GVFlush()
  {
   if(!g_isTester)
      GlobalVariablesFlush();
  }

// les deux réglages d'horloge du mode manuel en un nombre : (décalage d'hiver en heures + 20) x 10 + règle réglée + 1
int ManualClockKey()
  {
   return (InpServerGMTWinter + 20) * 10 + (int)InpServerDST + 1;
  }

// Dernier décalage d'hiver confirmé, mémorisé avec la règle d'heure d'été qui a servi à le calculer et le réglage qui
// était en place : une seule valeur, (réglage + 1) dizaines de millions + (règle + 1) millions + décalage en secondes.
// Relu au démarrage, il permet de gérer tout de suite une position déjà ouverte, et de voir que le serveur a changé
// d'heure pendant que le robot était arrêté.
double WinterCode(const int winterSec)
  {
   return 10000000.0 * ((int)InpServerDST + 1) + 1000000.0 * (g_dstRule + 1) + winterSec;
  }

void SaveWinterOffset()
  {
   if(g_isTester || !InpAutoGMT || !g_offsetKnown || g_clockDoubt)
      return;
   double code = WinterCode(g_knownWinterSec);
   if(code == g_winterSaved)
      return;
   GVSet("winter", code);
   GVFlush();
   g_winterSaved = code;
  }

// relit le décalage d'hiver mémorisé : il vaut tant que le réglage de l'heure d'été n'a pas été changé. La règle
// mémorisée avec lui est reprise aussi : c'est celle du réglage, ou celle que les cotations ont fait adopter.
void RestoreWinterOffset()
  {
   g_winterSaved = 0.0;
   if(g_isTester)
      return;
   if(!InpAutoGMT)
     {
      // réglage manuel : rien n'est mesuré, mais la règle d'heure d'été que les cotations ont fait adopter est
      // mémorisée. Elle est reprise tant que les deux réglages d'horloge n'ont pas changé : au lancement suivant,
      // elle ne dépend plus de l'historique que le terminal a déjà chargé
      int saved = (int)MathRound(GVGet("rule", 0.0));
      if(InpAutoDST && saved / 10 == ManualClockKey() && saved % 10 >= 1 && saved % 10 <= 3 && saved % 10 - 1 != g_dstRule)
        {
         g_dstRule = saved % 10 - 1;
         PrintFormat("IABot: heure d'été du serveur - règle %s reprise : les cotations l'ont fait adopter lors d'un lancement précédent, à la place de la règle %s du réglage. Pour ne plus voir cette ligne, réglez 'Heure d'été appliquée par le serveur' sur cette règle.",
                     RuleName(g_dstRule), RuleName((int)InpServerDST));
        }
      return;
     }
   double code = GVGet("winter", 0.0);
   int setting = (int)MathFloor((code + 500000.0) / 10000000.0);     // 0 = valeur écrite par une version antérieure
   double rest = code - 10000000.0 * setting;
   int rule = (int)MathRound(rest / 1000000.0);
   int winterSec = (int)MathRound(rest - 1000000.0 * rule);
   bool ruleOk = (rule == (int)InpServerDST + 1);
   if(InpAutoDST && setting == (int)InpServerDST + 1)
      ruleOk = (rule >= 1 && rule <= 3);
   if(!ruleOk || (setting != 0 && setting != (int)InpServerDST + 1) || winterSec < -46800 || winterSec > 50400 || winterSec % 3600 != 0)
      return;
   g_dstRule = rule - 1;
   g_winterSaved = code;
   g_winterOffsetSec = winterSec;
   g_knownWinterSec = winterSec;
   g_offsetKnown = true;
   g_clockDoubt = true;                // à reconfirmer par une cotation avant toute nouvelle entrée
  }

// Le terminal peut être connecté à un autre compte pendant qu'une position du robot est ouverte (compte démo et compte
// réel dans le même terminal) : le robot repart aussitôt sur le nouveau compte et la position de l'ancien n'est plus
// surveillée. Pour le voir, le compte qui porte une position du robot est noté dans une variable globale du terminal
// qui ne dépend pas du compte ; elle est effacée dès que la position est fermée.
void MarkPositionAccount(const bool hasPosition)
  {
   if(g_isTester || g_login == 0 || hasPosition == g_posMarked)
      return;
   if(hasPosition)
      GlobalVariableSet(g_posGvName, (double)g_login);
   else
      GlobalVariableDel(g_posGvName);
   GVFlush();
   g_posMarked = hasPosition;
  }

// au démarrage (compte connu) : une position du robot était-elle ouverte sur un autre compte ?
void CheckAccountChange()
  {
   g_posMarked = false;
   if(g_isTester || g_login == 0 || !GlobalVariableCheck(g_posGvName))
      return;
   long was = (long)GlobalVariableGet(g_posGvName);
   if(was == g_login)
     {
      g_posMarked = true;
      return;
     }
   GlobalVariableDel(g_posGvName);     // l'utilisateur est prévenu une fois
   GVFlush();
   string m = StringFormat("IABot: ATTENTION - le terminal est maintenant connecté au compte %I64d, alors que le robot avait une position ouverte sur %s sur le compte %I64d. Si elle y est toujours ouverte, elle n'est plus surveillée (ni sortie suiveuse, ni fermeture de fin de séance), il ne lui reste que son stop : reconnectez le terminal au compte %I64d ou fermez-la à la main",
                           g_login, _Symbol, was, was);
   Print(m);
   Alert(m);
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

// positions ouvertes sous un symbole et un numéro magique donnés (réglage précédent du robot)
int CountPositionsOf(const string symbol, const ulong magic)
  {
   int count = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) == symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == magic)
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

// Dépôts (+) et retraits (-) : ni gain ni perte. Ils sont relus dans l'historique du compte quand les fonds varient,
// pour être ajoutés au solde de début de journée et au sommet d'equity. Sans cela un retrait serait pris pour une
// perte (pause ou arrêt drawdown à tort) et un dépôt masquerait les pertes du jour. Chaque référence est datée : seules
// les opérations postérieures à sa date lui sont ajoutées.
// fonds propres du compte hors positions ouvertes : solde + crédit accordé par le courtier
double AccountFunds()
  {
   return AccountInfoDouble(ACCOUNT_BALANCE) + AccountInfoDouble(ACCOUNT_CREDIT);
  }

// opération qui n'est ni un gain ni une perte de trading : dépôt, retrait, crédit, bonus, correction du courtier
bool IsBalanceFlow(const ENUM_DEAL_TYPE t)
  {
   return (t == DEAL_TYPE_BALANCE || t == DEAL_TYPE_CREDIT || t == DEAL_TYPE_CORRECTION || t == DEAL_TYPE_BONUS);
  }

// Une opération de solde est-elle postérieure à une référence relevée à l'instant `refMsc` ? Les références sont datées
// à la seconde près (heure de la dernière cotation) : à l'intérieur de cette seconde, l'heure ne permet pas de trancher.
// C'est alors le numéro de l'opération qui décide : elle est postérieure si elle est plus récente que la dernière
// opération connue au moment du relevé (`refTicket` ; -1 = inconnu : rien n'est compté dans cette seconde).
bool FlowIsAfter(const long msc, const long ticket, const long refMsc, const long refTicket)
  {
   long sec = msc / 1000;
   long refSec = refMsc / 1000;
   if(sec != refSec)
      return (sec > refSec);
   return (refTicket >= 0 && ticket > refTicket);
  }

void RefreshBalanceFlows(const bool force)
  {
   if(g_isTester)
      return;                          // ni dépôt ni retrait pendant un backtest
   datetime now = TimeCurrent();
   if(now <= 0)
      return;
   double bal = AccountFunds();
   if(bal != g_flowBalance)
     {
      if(g_flowBalance >= 0.0)
         g_balChangeTime = now;
      g_flowBalance = bal;
     }
   else
      if(!force && now - g_balChangeTime > 4 * FLOW_SETTLE_SEC)
         return;                       // fonds inchangés depuis un moment : rien de nouveau à lire
   long fromMsc = g_dayBalMsc;         // la plus ancienne des deux références connues
   if(g_peakMsc > 0 && (fromMsc <= 0 || g_peakMsc < fromMsc))
      fromMsc = g_peakMsc;
   // Aucune référence encore (premier démarrage) : tout l'historique est relu, pour connaître la dernière opération de
   // solde déjà comprise dans les fonds. L'heure de la dernière cotation ne suffit pas : après un dépôt fait le week-end,
   // elle est antérieure à ce dépôt, qui serait alors compté une seconde fois.
   datetime from = (fromMsc > 0) ? (datetime)(fromMsc / 1000 - 60) : 0;
   if(!HistorySelect(from, now + 604800))
      return;
   double dayFlow = 0.0;
   double peakFlow = 0.0;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      if(!IsBalanceFlow((ENUM_DEAL_TYPE)HistoryDealGetInteger(deal, DEAL_TYPE)))
         continue;
      long msc = HistoryDealGetInteger(deal, DEAL_TIME_MSC);
      double amount = HistoryDealGetDouble(deal, DEAL_PROFIT);
      if(g_dayBalMsc > 0 && FlowIsAfter(msc, (long)deal, g_dayBalMsc, g_dayFlowTk))
         dayFlow += amount;
      if(g_peakMsc > 0 && FlowIsAfter(msc, (long)deal, g_peakMsc, g_peakFlowTk))
         peakFlow += amount;
      if(msc > g_lastFlowMsc)
         g_lastFlowMsc = msc;
      if((long)deal > g_lastFlowTk)
         g_lastFlowTk = (long)deal;
     }
   g_dayFlow = dayFlow;
   g_peakFlow = peakFlow;
  }

// instant présent en millisecondes, jamais antérieur à la dernière opération de solde connue
long FlowNowMsc()
  {
   long nowMsc = (long)TimeCurrent() * 1000 + 999;
   return (g_lastFlowMsc > nowMsc) ? g_lastFlowMsc : nowMsc;
  }

// La "journée" des limites (perte max, nombre de trades) est celle de New York : une séance = un jour, quel que soit
// le fuseau horaire du serveur du courtier.
void UpdateDayAnchor(const datetime now)
  {
   datetime ny = now + g_nyShiftSec;
   datetime today = DayStart(ny);
   if(today == g_dayStart)
      return;
   double savedDay = GVGet("day", 0.0);
   double savedBal = GVGet("daybal", 0.0);
   bool sameDay = ((datetime)(long)savedDay == today && savedBal > 0.0);
   double bal = AccountFunds();
   if(!sameDay && bal <= 0.0)
      return;                          // compte pas encore synchronisé : nouvel essai à la prochaine cotation
   g_dayStart = today;
   g_dayStartServer = now - (ny - today);
   // la pause « perte journalière » survit à un redémarrage le jour même
   g_dailyHalt = (InpMaxDailyLossPct != 0.0 && (datetime)(long)GVGet("dayhalt", 0.0) == today);
   if(sameDay)
     {
      g_dayStartBalance = savedBal;
      g_dayBalMsc = (long)GVGet("dayms", 0.0);
      g_dayFlowTk = (long)GVGet("daytk", -1.0);
      if(g_dayBalMsc <= 0)
        {
         g_dayBalMsc = FlowNowMsc();
         g_dayFlowTk = -1;
        }
     }
   else
     {
      RefreshBalanceFlows(true);       // la dernière opération de solde connue est déjà dans le solde relevé
      g_dayStartBalance = bal;
      g_dayBalMsc = FlowNowMsc();
      // fonds en train de varier (opération peut-être pas encore visible dans l'historique) : pas de départage par numéro
      g_dayFlowTk = (!g_isTester && g_balChangeTime > 0 && now - g_balChangeTime < FLOW_SETTLE_SEC) ? -1 : g_lastFlowTk;
      GVSet("day", (double)today);
      GVSet("daybal", g_dayStartBalance);
      GVSet("dayms", (double)g_dayBalMsc);
      GVSet("daytk", (double)g_dayFlowTk);
     }
   g_dayFlow = 0.0;
   RefreshBalanceFlows(true);
   // le terminal supprime une variable globale 4 semaines après son dernier accès : relecture une fois par jour
   GVGet("halt", 0.0);
   GVGet("peak", 0.0);
   GVGet("peakms", 0.0);
   GVGet("peaktk", 0.0);
   GVGet("winter", 0.0);
   GVGet("clk", 0.0);
   GVGet("rule", 0.0);
   GVGet("rearm", 0.0);
   GVGet("nostop", 0.0);
   GVGet("fills", 0.0);
   GVGet("fillsp", 0.0);
   GVGet("fillsl", 0.0);
   GVFlush();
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
   if(asked <= 0.0 || got <= 0.0 || !SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask < tk.bid)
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
         // réponse perdue (délai dépassé, connexion coupée) : le serveur a peut-être exécuté l'ordre. Une ouverture
         // n'est jamais renvoyée à l'aveugle (position en double) ; une clôture seulement si la position existe encore,
         // et jamais sur un compte netting.
         if((rc == TRADE_RETCODE_TIMEOUT || rc == TRADE_RETCODE_CONNECTION) && req.action == TRADE_ACTION_DEAL)
           {
            if(req.position == 0)
              {
               PrintFormat("IABot: %s - réponse du serveur perdue (retcode=%u) : ordre non renvoyé pour ne pas risquer une position en double", what, rc);
               return false;
              }
            if(!PositionSelectByTicket(req.position))
               return true;
            // réponse perdue alors que le terminal liste encore la position : si elle disparaît dans les minutes qui
            // suivent, c'est l'exécution de cet ordre (journal seulement)
            g_closeAckTime = TimeCurrent();
            if(!g_isHedging)
              {
               // compte netting : si le premier ordre a été exécuté, un second ouvrirait une position inverse. Pas de
               // renvoi à l'aveugle : le suivi réessaie dans quelques secondes si la position est toujours là
               PrintFormat("IABot: %s - réponse du serveur perdue (retcode=%u) : ordre non renvoyé (compte netting), nouvel essai dans quelques secondes si la position existe encore", what, rc);
               return false;
              }
           }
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

// La position a-t-elle été entièrement clôturée d'après l'historique du compte (volumes sortis >= volumes entrés) ?
bool ClosedInHistory(const long positionId)
  {
   if(positionId <= 0 || !HistorySelectByPosition(positionId))
      return false;
   double volIn = 0.0;
   double volOut = 0.0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      ENUM_DEAL_ENTRY entry = (ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY);
      if(entry == DEAL_ENTRY_IN)
         volIn += HistoryDealGetDouble(deal, DEAL_VOLUME);
      else
         if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_OUT_BY)
            volOut += HistoryDealGetDouble(deal, DEAL_VOLUME);
         else
            return false;              // position retournée : l'historique ne permet pas de trancher
     }
   return (volIn > 0.0 && volOut >= volIn - 1e-9);
  }

// Un ordre du robot attend-il encore d'être exécuté chez le courtier ? (Le robot ne place aucun ordre en attente : un
// ordre actif à son numéro magique est un ordre au marché accepté par le serveur et pas encore servi.)
bool MyOrderWorking()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      if(OrderGetTicket(i) == 0)
         continue;
      if(OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpMagic)
         return true;
     }
   return false;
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
   // Compte netting : une position y est désignée par son symbole, pas par son numéro. Si elle est déjà clôturée alors
   // que le terminal la liste encore, un nouvel ordre de sens opposé pourrait ouvrir une position inverse : rien n'est
   // envoyé tant qu'un ordre de clôture précédent a pu être exécuté.
   if(!g_isHedging)
     {
      if(ticket == g_closedTicket)
         return true;                  // clôture complète déjà prouvée (transaction du serveur ou historique du compte)
      if(ticket == g_closeSentTicket)
        {
         if(ClosedInHistory(posId))
           {
            g_closedTicket = ticket;   // l'ordre précédent a bien été exécuté
            return true;
           }
         // résultat pas encore connu du terminal, ou ordre précédent encore en attente d'exécution chez le courtier
         if(TimeCurrent() - g_closeSentTime < 5 || MyOrderWorking())
            return false;
        }
     }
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
   if(!g_isHedging)
     {
      if(ok || res.retcode == TRADE_RETCODE_TIMEOUT || res.retcode == TRADE_RETCODE_CONNECTION)
        {
         g_closeSentTicket = ticket;   // l'ordre a pu être exécuté
         g_closeSentTime = TimeCurrent();
        }
      // Clôture complète prouvée par un numéro de transaction : la position n'est plus touchée. Une réponse DONE sans
      // transaction dit seulement que l'ordre est accepté : s'il n'est finalement pas exécuté, le suivi le renvoie.
      if(ok && res.retcode == TRADE_RETCODE_DONE && res.deal > 0 && res.volume >= vol - 1e-9)
         g_closedTicket = ticket;
     }
   if(ok)
     {
      // ordre accepté alors que le terminal liste encore la position : sa disparition sera l'exécution de cet ordre
      if(PositionSelectByTicket(ticket))
         g_closeAckTime = TimeCurrent();
      double got = (res.price > 0.0) ? res.price : LastDealPrice(posId, DEAL_ENTRY_OUT);
      string cost = RecordFill(req.type == ORDER_TYPE_BUY, req.price, got);
      // sans numéro de transaction ni prix d'exécution, le serveur a seulement accepté l'ordre
      PrintFormat("IABot: #%I64u %s %s lot(s) @ %s - raison : %s%s", ticket,
                  ((res.deal > 0 || got > 0.0) ? "clôturé" : "ordre de clôture accepté par le serveur, exécution à confirmer :"),
                  DoubleToString(vol, VolumeDigits()), FmtPrice(got > 0.0 ? got : req.price), why, cost);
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

// après une fermeture demandée par une sécurité : s'il reste une position, nouvel essai à chaque tick (toutes les
// 5 secondes) jusqu'à la clôture effective ; sinon le suivi est remis à zéro
void AfterForcedClose()
  {
   if(CountMyPositions() > 0)
     {
      g_exitPending = true;
      return;
     }
   g_hadPosition = false;
   g_exitPending = false;
   ComputeTodayStats();
   ComputeMonthStats();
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
   double expo = 0.0;                  // exposition visée aujourd'hui (0 en lot fixe)
   if(InpRiskMode == RISK_FIXED_LOT)
      lots = MathMin(InpFixedLot, capital * EffMaxLeverage() / notional);   // jamais au-delà de l'exposition maximale
   else
     {
      expo = TargetExposure();
      if(expo <= 0.0)
        {
         msg = "Volatilité journalière indisponible";
         return 0.0;
        }
      lots = capital * expo / notional;
     }
   lots = MathMin(lots, InpMaxLot);
   lots = MathMin(lots, vmax);
   double wanted = lots;
   lots = MathFloor(lots / step + 1e-7) * step;
   // Volatilité visée : la taille est arrondie au pas de volume le plus proche, et non toujours vers le bas. Sur un
   // petit compte le pas du courtier pèse lourd (0,1 lot d'indice pour 2 000 EUR = 0,7 fois le capital) : arrondie vers
   // le bas, l'exposition restait en moyenne un demi-pas sous celle du profil. Jamais au-delà de l'exposition maximale
   // du profil ni du lot maximum ; l'arrondi vers le haut ajoute au plus un tiers à la taille voulue.
   if(InpRiskMode != RISK_FIXED_LOT && lots >= vmin - 1e-9 && wanted - lots >= 0.5 * step - 1e-9)
     {
      double up = lots + step;
      if(up <= MathMin(InpMaxLot, vmax) + 1e-9 && up * notional / capital <= EffMaxLeverage() + 1e-9)
         lots = up;
     }

   if(lots < vmin - 1e-9)
     {
      // Le lot minimum du courtier dépasse la taille voulue. Il n'est accepté que s'il ne dépasse pas la taille voulue
      // de plus de moitié (ni l'exposition maximale) : au-delà, pas de trade plutôt qu'un risque supérieur au profil.
      double expoMin = vmin * notional / capital;
      double expoCap = MathMin(EffMaxLeverage(), 1.5 * expo);
      if(InpRiskMode == RISK_FIXED_LOT && InpFixedLot < vmin - 1e-9)
        {
         msg = StringFormat("Lot fixe %s inférieur au lot minimum %s du courtier", DoubleToString(InpFixedLot, 2),
                            DoubleToString(vmin, VolumeDigits()));
         return 0.0;
        }
      if(InpMaxLot < vmin - 1e-9)
        {
         msg = StringFormat("Lot maximum %s (réglage) inférieur au lot minimum %s du courtier", DoubleToString(InpMaxLot, 2),
                            DoubleToString(vmin, VolumeDigits()));
         return 0.0;
        }
      if(InpRiskMode != RISK_FIXED_LOT && expoMin <= expoCap)
         lots = vmin;
      else
        {
         if(InpRiskMode == RISK_FIXED_LOT)
            expoCap = EffMaxLeverage();
         msg = StringFormat("Lot minimum %s = exposition x%.2f (x%.2f au plus aujourd'hui) : capital trop faible, il faudrait %s",
                            DoubleToString(vmin, VolumeDigits()), expoMin, expoCap, FmtMoney(vmin * notional / expoCap));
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
      if(sl <= 0.0)
        {
         msg = "Stop de protection incohérent (volatilité aberrante)";
         return false;
        }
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

   g_closeAckTime = 0;               // nouvelle position : plus aucune clôture précédente à confirmer (journal seulement)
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
      // la position n'est pas encore visible dans le terminal : son stop est contrôlé au tick suivant (EnsureStops)
      string cost0 = RecordFill(dir > 0, req.price, res.price);
      PrintFormat("IABot: %s %s lot(s) @ %s  SL demandé=%s  (exposition x%.2f) - position pas encore visible dans le terminal, stop contrôlé au prochain tick%s",
                  (dir > 0 ? "ACHAT" : "VENTE"), DoubleToString((res.volume > 0.0 ? res.volume : lots), VolumeDigits()),
                  FmtPrice(res.price > 0.0 ? res.price : req.price), FmtPrice(sl), exposure, cost0);
      msg = "Position ouverte";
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
         AfterForcedClose();
         g_noStopDay = g_nyDay;
         GVSet("nostop", (double)g_nyDay);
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

// Sécurité permanente : toute position du robot doit porter son stop de protection (courtier qui ne reprend pas le
// stop de l'ordre d'ouverture, position apparue dans le terminal après la réponse du serveur, ordre exécuté malgré
// une réponse perdue). Stop impossible à poser : fermeture, avec nouvel essai à chaque tick.
void EnsureStops(const datetime now)
  {
   double slDist = StopDistance();
   if(slDist <= 0.0)
      return;
   bool tried = false;
   bool closing = false;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !IsMyPosition(ticket))
         continue;
      if(!g_isHedging && (ticket == g_closedTicket || (ticket == g_closeSentTicket && now - g_closeSentTime < 5)))
         continue;                     // compte netting, clôture confirmée ou en cours : la position n'est peut-être plus là
      if(PositionGetDouble(POSITION_SL) != 0.0)
         continue;
      if(!tried && now - g_lastStopTry < 5)
         return;
      tried = true;
      g_lastStopTry = now;
      bool isBuy = ((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
      double fixSL = NormalizePrice(isBuy ? openPrice - slDist : openPrice + slDist);
      if(ModifyStops(ticket, fixSL, 0.0, "pose du stop"))
         continue;
      Print("IABot: stop impossible à poser -> fermeture immédiate par sécurité, plus d'entrée aujourd'hui");
      g_noStopDay = g_nyDay;
      GVSet("nostop", (double)g_nyDay);
      ClosePosition(ticket, "stop non posé");
      closing = true;
     }
   if(closing)
      AfterForcedClose();
  }

//+------------------------------------------------------------------+
//| Protections du capital                                            |
//+------------------------------------------------------------------+
// Sommet d'equity mémorisé, avec sa date : les dépôts et retraits enregistrés depuis sont relus dans l'historique et
// le décalent d'autant. Un sommet sans date (ancienne version du robot) qui paraît incohérent - le compte a baissé de
// plus que le drawdown max alors que le robot ne tournait pas - est réinitialisé, sinon le robot s'arrêterait à tort.
// mémorise le sommet d'equity avec sa date et le numéro de la dernière opération de solde connue
void SavePeak()
  {
   GVSet("peak", g_peakEquity);
   GVSet("peakms", (double)g_peakMsc);
   GVSet("peaktk", (double)g_peakFlowTk);
   g_peakSaved = g_peakEquity;
  }

void InitPeakEquity()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0 || TimeCurrent() <= 0)
      return;                         // compte pas encore synchronisé : nouvel essai au prochain tick
   double stored = GVGet("peak", 0.0);
   g_peakMsc = (long)GVGet("peakms", 0.0);
   g_peakFlowTk = (long)GVGet("peaktk", -1.0);
   bool dated = (stored > 0.0 && g_peakMsc > 0);
   // Premier relevé du sommet : pas pendant OnInit sur un compte, ni dans les secondes qui suivent la première
   // cotation. L'heure connue est celle de la dernière cotation, peut-être antérieure à un dépôt que l'historique ne
   // montre pas encore : il serait compté deux fois. Le relevé attend la fin du délai de contrôle des fonds.
   if(!dated && !g_isTester && (g_prevTick == 0 || TimeCurrent() - g_balChangeTime < FLOW_SETTLE_SEC))
     {
      g_peakEquity = 0.0;              // pas de sommet d'ici là : aucun drawdown calculé sur une valeur périmée
      g_peakMsc = 0;
      return;
     }
   if(dated)
     {
      RefreshBalanceFlows(true);
      if(g_peakFlow != 0.0)
        {
         PrintFormat("IABot: dépôts/retraits depuis le dernier sommet d'equity mémorisé : %s - le sommet est décalé d'autant", FmtMoney(g_peakFlow));
         stored = MathMax(stored + g_peakFlow, 0.0);
         if(g_lastFlowMsc > g_peakMsc)
            g_peakMsc = g_lastFlowMsc;  // seules les opérations postérieures restent à compter
         g_peakFlowTk = g_lastFlowTk;
        }
     }
   else
     {
      g_peakMsc = 0;
      g_peakFlowTk = -1;
      RefreshBalanceFlows(true);       // dernière opération de solde déjà comprise dans l'equity relevée
     }
   double maxDD = EffMaxDrawdownPct();
   if(!dated && !g_ddHalt && maxDD > 0.0 && stored > 0.0 && CountMyPositions() == 0 &&
      (stored - eq) / stored * 100.0 >= maxDD)
     {
      PrintFormat("IABot: sommet d'equity mémorisé (%s) incohérent avec le compte (%s) - dépôt, retrait ou compte modifié : sommet réinitialisé",
                  FmtMoney(stored), FmtMoney(eq));
      stored = eq;
     }
   // Sommet relevé maintenant (premier démarrage) : il est daté de maintenant. Sommet restauré : il garde sa valeur et
   // sa date, même si l'equity le dépasse, pour qu'un dépôt ou un retrait fait pendant l'arrêt du terminal, et que
   // l'historique ne montre pas encore, soit bien compté quand il apparaît. Un nouveau sommet est relevé ensuite par
   // UpdateProtections, après le délai de contrôle des fonds.
   if(!dated)
     {
      g_peakEquity = MathMax(stored, eq);
      g_peakMsc = FlowNowMsc();
      g_peakFlowTk = g_lastFlowTk;
     }
   else
      g_peakEquity = stored;
   g_peakSaved = g_peakEquity;
   g_peakFlow = 0.0;
   SavePeak();
   g_peakReady = true;
  }

void UpdateProtections()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0)
      return;
   if(!g_peakReady)
      InitPeakEquity();

   // dépôt ou retrait depuis le sommet : le sommet est décalé du même montant (ni gain ni perte)
   RefreshBalanceFlows(false);
   if(g_peakReady && g_peakFlow != 0.0)
     {
      PrintFormat("IABot: dépôt/retrait de %s pris en compte : le sommet d'equity et le solde de référence du jour sont décalés d'autant",
                  FmtMoney(g_peakFlow));
      g_peakEquity = MathMax(g_peakEquity + g_peakFlow, 0.0);
      if(g_lastFlowMsc > g_peakMsc)
         g_peakMsc = g_lastFlowMsc;     // seules les opérations postérieures restent à compter
      g_peakFlowTk = g_lastFlowTk;
      g_peakFlow = 0.0;
      SavePeak();
      GVFlush();
     }

   // Les fonds viennent de varier : c'est peut-être un dépôt ou un retrait que l'historique du terminal ne montre pas
   // encore. Pendant quelques secondes le sommet n'est pas relevé, et une limite franchie est recontrôlée avant d'agir
   // (aucune entrée entre-temps).
   bool settling = (!g_isTester && g_balChangeTime > 0 && TimeCurrent() - g_balChangeTime < FLOW_SETTLE_SEC);
   g_lossCheckPending = false;

   // sommet d'equity (persistant)
   if(eq > g_peakEquity && !settling)
     {
      g_peakEquity = eq;
      g_peakMsc = FlowNowMsc();
      g_peakFlowTk = g_lastFlowTk;
      if(g_peakEquity > g_peakSaved * 1.001)
         SavePeak();
     }

   // coupe-circuit drawdown
   double maxDD = EffMaxDrawdownPct();
   if(maxDD > 0.0 && g_peakEquity > 0.0 && !g_ddHalt)
     {
      double dd = (g_peakEquity - eq) / g_peakEquity * 100.0;
      if(dd >= maxDD && settling)
         g_lossCheckPending = true;
      else
         if(dd >= maxDD)
           {
            g_ddHalt = true;
            GVSet("halt", 1.0);
            SavePeak();
            GVFlush();
            string m = StringFormat("IABot: DRAWDOWN MAX ATTEINT (%.2f%%) - robot arrêté", dd);
            Print(m);
            if(!g_isTester)
               Alert(m);
            if(InpCloseOnMaxDD)
              {
               CloseAllMine("drawdown max");
               AfterForcedClose();
              }
           }
     }

   // perte journalière
   double maxDay = EffDailyLossPct();
   double dayRef = g_dayStartBalance + g_dayFlow;   // fonds au début de la journée, dépôts et retraits du jour compris
   if(maxDay > 0.0 && g_dayStartBalance > 0.0 && dayRef > 0.0 && !g_dailyHalt)
     {
      double loss = (dayRef - eq) / dayRef * 100.0;
      if(loss >= maxDay && settling)
         g_lossCheckPending = true;
      else
         if(loss >= maxDay)
           {
            g_dailyHalt = true;
            GVSet("dayhalt", (double)g_dayStart);
            GVFlush();
            PrintFormat("IABot: perte journalière max atteinte (%.2f%%) - plus de trade aujourd'hui", loss);
            if(InpCloseOnDailyLoss)
              {
               CloseAllMine("perte journalière max");
               AfterForcedClose();
              }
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
      why = "ARRÊT : drawdown max atteint (paramètre 'Réarmer après un arrêt drawdown' pour reprendre)";
      return false;
     }
   if(g_dailyHalt)
     {
      why = "Pause : perte journalière max atteinte";
      return false;
     }
   if(g_lossCheckPending)
     {
      why = "Contrôle des pertes en cours (les fonds du compte viennent de varier)";
      retry = true;
      return false;
     }
   if(g_clockDoubt)
     {
      why = "Heure du serveur non confirmée par les cotations (voir le journal)";
      retry = true;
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
// 2 = historique insuffisant ou incohérent, 3 = le marché n'a pas coté à l'ouverture (séance ignorée tant qu'elle manque),
// 4 = bougies M1 inaccessibles dans le testeur (modélisation 'Prix d'ouverture uniquement') : aucune décision possible
int PrepareSession(string &why)
  {
   why = "";
   // 1) ouverture du jour : première bougie M1 de la séance (09h30, à défaut 09h31)
   int sh = iBarShift(_Symbol, PERIOD_M1, g_openServer, true);
   if(sh < 0)
     {
      sh = iBarShift(_Symbol, PERIOD_M1, g_openServer + 60, true);
      if(sh >= 0)
        {
         // la série M1 répond : la bougie de 09h30 est relue avant d'accepter l'ouverture de 09h31
         int again = iBarShift(_Symbol, PERIOD_M1, g_openServer, true);
         if(again >= 0)
            sh = again;
        }
     }
   double o = (sh >= 0) ? iOpen(_Symbol, PERIOD_M1, sh) : 0.0;
   if(o <= 0.0)
     {
      // rien à 09h30 ni à 09h31 : soit le marché n'a pas coté, soit l'historique M1 n'est pas encore chargé
      datetime lastM1 = iTime(_Symbol, PERIOD_M1, 0);
      if(g_isTester && lastM1 == 0 && TimeCurrent() >= g_openServer + 300)
        {
         why = "Bougies M1 inaccessibles dans le testeur";
         return 4;
        }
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
   if(var > 0.15 * 0.15)
     {
      // un indice ne varie pas de 15 % par jour en moyenne : une cotation fausse dans l'historique fausserait la taille et le stop
      why = StringFormat("Volatilité journalière aberrante (%.0f %% par jour) : cotation fausse dans l'historique M5", MathSqrt(var) * 100.0);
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
   datetime tEnd = g_openServer + InpRangeMinutes * 60;
   int sh = iBarShift(_Symbol, PERIOD_M1, tEnd - 60, false);
   if(sh < 0)
      return;                          // historique M1 momentanément indisponible : nouvel essai au tick suivant
   g_rangeTried = true;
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

// Fin (heure serveur) de la séance annoncée par le courtier pour le symbole qui est en cours à l'instant `t`, ou de la
// dernière commencée avant lui ce jour-là ; 0 = horaires non renseignés. trade = séances de négociation, sinon séances
// de cotation.
datetime DeclaredSessionEnd(const datetime t, const bool trade)
  {
   int sec = SecondOfDay(t);
   int dow = DowOf(t);
   long bestFrom = -1;
   long bestTo = 0;
   for(int i = 0; i < 16; i++)
     {
      datetime from = 0;
      datetime to = 0;
      bool ok = trade ? SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)dow, (uint)i, from, to)
                : SymbolInfoSessionQuote(_Symbol, (ENUM_DAY_OF_WEEK)dow, (uint)i, from, to);
      if(!ok)
         break;
      long f = (long)from % 86400;       // secondes depuis minuit ; la date renvoyée est à ignorer
      long e = (long)to % 86400;
      if(e <= f)
         e = 86400;                      // séance qui va jusqu'à minuit
      if(f > sec || f <= bestFrom)
         continue;
      bestFrom = f;
      bestTo = e;
     }
   if(bestFrom < 0)
      return 0;
   return DayStart(t) + (datetime)bestTo;
  }

// garde les deux plus petits écarts d'une série
void KeepTwoSmallest(const int gap, int &best, int &next, int &n)
  {
   n++;
   if(best < 0 || gap < best)
     {
      next = best;
      best = gap;
     }
   else
      if(next < 0 || gap < next)
         next = gap;
  }

// Secondes entre la dernière cotation d'une journée passée et l'instant `ref` (sa clôture de Wall Street) ;
// -1 = aucune cotation aux heures de séance ce jour-là (jour sans marché).
int LastQuoteGap(const datetime ref, const int sessLen)
  {
   int sh = iBarShift(_Symbol, PERIOD_M5, ref - 300, false);
   if(sh < 0)
      return -1;
   datetime bt = iTime(_Symbol, PERIOD_M5, sh);
   if(bt <= 0 || bt >= ref || bt < ref - sessLen)
      return -1;
   int gap = (int)(ref - bt) - 300;
   return (gap < 0) ? 0 : gap;
  }

// D'après les cotations des 8 dernières semaines : nombre de secondes avant la clôture de Wall Street où ce courtier
// cesse de coter ce jour de la semaine (0 = il cote jusqu'à la clôture, -1 = inconnu). Les journées où le serveur avait
// la même heure d'écart avec New York qu'aujourd'hui font foi : la comparaison y est sans ambiguïté. Mais juste après
// un changement d'heure, elles peuvent être antérieures à un arrêt apparu depuis : les 4 dernières journées cotées,
// lues à l'heure de New York, sont donc regardées aussi, et le résultat le plus prudent est retenu (cette lecture ne
// dépend pas de l'heure du serveur : un courtier qui cote jusqu'à la clôture y donne toujours 0). Quand moins de 3
// journées ont l'écart d'aujourd'hui (premières semaines après un changement d'heure que le serveur et New York ne
// font pas le même jour), les 4 dernières journées cotées sont regardées de deux façons, à la même heure du serveur
// et à la même heure de New York (un courtier règle ses horaires sur l'une ou sur l'autre), et la plus prudente est
// retenue. Dans chaque série, la deuxième journée la plus tardive fait foi : ni une demi-séance ou une coupure
// isolée, ni une journée exceptionnellement longue ne comptent. comparable = false quand moins de 3 journées avaient
// l'écart d'aujourd'hui.
int QuotesStopBeforeClose(const datetime closeServer, bool &comparable)
  {
   comparable = true;
   int sessLen = (g_closeMin - NY_OPEN_MIN) * 60;
   int bestSame = -1;                  // plus petit écart, puis le deuxième
   int nextSame = -1;
   int bestSrv = -1;
   int nextSrv = -1;
   int bestNY = -1;
   int nextNY = -1;
   int nSame = 0;
   int nSrv = 0;
   int nNY = 0;
   for(int w = 1; w <= 8; w++)
     {
      datetime refSrv = closeServer - w * 7 * 86400;
      datetime refNY = NYToServer(g_nyDay - w * 7 * 86400 + g_closeMin * 60);
      int gs = LastQuoteGap(refSrv, sessLen);
      int gn = (refNY == refSrv) ? gs : LastQuoteGap(refNY, sessLen);
      if(refNY == refSrv && gs >= 0 && nSame < 4)
         KeepTwoSmallest(gs, bestSame, nextSame, nSame);
      if(gs >= 0 && nSrv < 4)
         KeepTwoSmallest(gs, bestSrv, nextSrv, nSrv);
      if(gn >= 0 && nNY < 4)
         KeepTwoSmallest(gn, bestNY, nextNY, nNY);
     }
   if(nSame >= 3)
      return MathMax(nextSame, nextNY);
   comparable = false;                 // lecture prudente : moins de 3 semaines ont l'écart d'aujourd'hui avec New York
   if(nSrv < 3 || nNY < 3)
      return -1;
   return MathMax(nextSrv, nextNY);
  }

// Certains courtiers cessent de coter ou de traiter l'indice avant la clôture de Wall Street (souvent le vendredi) :
// la fermeture de fin de séance partirait trop tard, et la position passerait la nuit ou le week-end. L'heure de
// fermeture du jour est donc avancée quand le courtier s'arrête avant : d'après les horaires qu'il annonce pour le
// symbole, et d'après ses cotations des dernières semaines (pour les serveurs qui n'annoncent rien d'exact).
// Appelée au début de la journée, puis quand les niveaux du jour sont prêts (l'historique a pu se compléter) :
// la fermeture ne peut qu'être avancée davantage.
void ApplyBrokerClose()
  {
   if(g_closeMin <= 0 || g_openServer <= 0)
      return;
   int baseFlat = g_closeMin - InpFlatBeforeCloseMin;
   datetime closeServer = g_openServer + (g_closeMin - NY_OPEN_MIN) * 60;
   datetime flatServer = g_openServer + (baseFlat - NY_OPEN_MIN) * 60;
   datetime limit = flatServer;
   string what = "";
   for(int pass = 0; pass < 2; pass++)
     {
      datetime e = DeclaredSessionEnd(flatServer - 60, pass == 0);
      if(e > 0 && e < closeServer && e - InpFlatBeforeCloseMin * 60 < limit)
        {
         limit = e - InpFlatBeforeCloseMin * 60;
         what = ((pass == 0) ? "ferme la négociation" : "arrête les cotations") + " de " + _Symbol + " à " +
                FmtMinute(SecondOfDay(e) / 60) + " heure serveur ce jour de la semaine (horaires du symbole)";
        }
     }
   bool comparable = true;
   bool precaution = false;
   int gap = QuotesStopBeforeClose(closeServer, comparable);
   if(gap > 0)
     {
      datetime e = closeServer - gap;
      int margin = MathMax(InpFlatBeforeCloseMin, 5) * 60;
      if(e - margin < limit)
        {
         limit = e - margin;
         precaution = !comparable;
         what = "n'a plus coté " + _Symbol + " après " + FmtMinute(SecondOfDay(e) / 60) +
                " heure serveur ce jour de la semaine, ces dernières semaines";
        }
     }
   if(limit >= flatServer)
      return;
   int cut = (int)((flatServer - limit + 59) / 60);
   if(cut <= g_flatCutMin)
      return;
   g_flatCutMin = cut;
   g_flatMin = baseFlat - cut;
   int first = NY_OPEN_MIN + InpFirstDecisionMin;
   int marks = (g_flatMin > first) ? (g_flatMin - 1 - first) / InpStepMin + 1 : 0;
   if(marks < g_nMarks)
      g_nMarks = marks;
   PrintFormat("IABot: ce courtier %s, avant la clôture de Wall Street : aujourd'hui tout est fermé à %s heure de New York (%s heure serveur) au lieu de %s, pour ne garder aucune position la nuit ou le week-end",
               what, FmtMinute(MathMax(g_flatMin, 0)), FmtMinute(SecondOfDay(flatServer - cut * 60) / 60), FmtMinute(baseFlat));
   if(precaution)
      Print("IABot: précaution - Wall Street vient de changer d'heure à l'horloge du serveur et les semaines précédentes ne sont pas comparables. Si ce courtier cote en réalité jusqu'à la clôture, cette fermeture avancée cessera d'elle-même d'ici deux semaines.");
  }

// nouveau jour de New York : calendrier et remise à zéro de la séance
void StartNewDay(const datetime nyDay)
  {
   g_nyDay = nyDay;
   g_closeMin = SessionCloseMinute(nyDay);
   g_flatMin = (g_closeMin > 0) ? g_closeMin - InpFlatBeforeCloseMin : 0;
   g_openServer = nyDay + NY_OPEN_MIN * 60 - g_nyShiftSec;
   g_flatCutMin = 0;
   ApplyBrokerClose();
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
   g_dupWarned = false;
   ComputeMonthStats();                // le « mois en cours » du panneau change avec le calendrier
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
      // la séance est prête, donc sa bougie d'ouverture existe : une lecture vide vient d'un historique M1
      // momentanément indisponible -> nouvel essai au tick suivant
      g_status = "Historique M1 du jour indisponible";
      return false;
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
   // les X dernières minutes se comptent depuis la fin de la journée : la clôture de Wall Street, ou l'arrêt du courtier
   // quand il la devance (fermeture avancée)
   if(InpNoEntryLastMin > 0 && mk >= g_closeMin - g_flatCutMin - InpNoEntryLastMin)
      signalDir = 0;
   // fermeture avancée : pas d'entrée qui serait refermée presque aussitôt (moins d'un demi-intervalle de décision)
   if(g_flatCutMin > 0 && g_flatMin - mk < InpStepMin / 2)
      signalDir = 0;
   if(signalDir == 0)
     {
      string none = " -> dans la zone, pas de trade";
      if(haveBands && (pc > ub || pc < lb))
         none = " -> hors de la zone, entrée non retenue (prix moyen, sens ou horaire)";
      g_status = text + (closedNow ? " -> position clôturée" : (haveBands ? none : " -> zone indisponible"));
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
      g_hadPosition = (CountMyPositions() > 0);   // position pas encore visible dans le terminal : suivie dès qu'elle apparaît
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
   if(g_nyDay == 0)
      s += (g_prevTick > 0 ? "Heure de New York inconnue : heure du serveur pas encore confirmée\n" : "En attente de la première cotation du courtier\n");
   else
      if(g_closeMin <= 0)
         s += "New York " + FmtMinute(m) + "  |  Wall Street fermé aujourd'hui (week-end ou jour férié)\n";
   if(g_nyDay != 0 && g_closeMin > 0)
     {
      s += "New York " + FmtMinute(m) + "  |  ";
      s += "séance " + FmtMinute(NY_OPEN_MIN) + " - " + FmtMinute(g_closeMin) + " (ouverture à " + FmtMinute(openSrvMin) + " heure serveur";
      if(!g_isTester)
         s += ", " + FmtMinute((((openSrvMin * 60 + LocalMinusServerSec()) % 86400 + 86400) % 86400) / 60) + " à l'heure de cet ordinateur";
      s += ")";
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
   if(!g_isTester && !TerminalInfoInteger(TERMINAL_CONNECTED))
      s += "CONNEXION AU COURTIER PERDUE - heure et cours figés, le robot ne peut rien faire avant son retour\n";
   if(g_ddHalt)
      s += "ARRÊT : drawdown max atteint - plus aucun trade tant que le robot n'est pas réarmé (paramètre 'Réarmer après un arrêt drawdown')\n";
   else
      if(g_dailyHalt)
         s += "PAUSE : perte journalière max atteinte - plus de trade aujourd'hui\n";
      else
         if(g_noStopDay != 0 && g_noStopDay == g_nyDay)
            s += "PAUSE : stop de protection refusé par le courtier - plus d'entrée aujourd'hui\n";
   if(g_clockDoubt && g_clockBadTicks >= 3 && TimeCurrent() - g_clockBadSince >= 60)
      s += "HEURE DU SERVEUR NON CONFIRMÉE - aucune nouvelle entrée (voir l'onglet Experts)\n";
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
   if(InpMagic == 0)
     {
      Print("IABot: le numéro magique doit être différent de 0 (0 désigne les trades passés à la main)");
      ok = false;
     }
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
   g_isTester = (MQLInfoInteger(MQL_TESTER) != 0);
   // Symbole du graphique ou numéro magique changé pendant que le robot tourne : il est réinitialisé sans être rechargé
   // (ses variables sont conservées) et ne reconnaît plus les positions ouvertes sous l'ancien réglage. L'utilisateur
   // est prévenu.
   int orphans = 0;
   if(!g_isTester && g_prevSymbol != "" && (g_prevSymbol != _Symbol || g_prevMagic != InpMagic))
     {
      orphans = CountPositionsOf(g_prevSymbol, g_prevMagic);
      if(orphans > 0)
        {
         string lost = StringFormat("IABot: ATTENTION - le symbole du graphique ou le numéro magique vient d'être changé alors que le robot a %d position(s) ouverte(s) sur %s : il ne les surveille plus (ni sortie suiveuse, ni fermeture de fin de séance), il ne leur reste que leur stop. Remettez le réglage précédent ou fermez-les à la main",
                                    orphans, g_prevSymbol);
         Print(lost);
         Alert(lost);
        }
     }
   g_prevSymbol = _Symbol;
   g_prevMagic = InpMagic;
   if(!ValidateInputs())
     {
      if(!g_isTester)
         Alert("IABot: paramètres invalides - le robot ne démarre pas (détail dans l'onglet Experts)" +
               ((orphans == 0 && CountMyPositions() > 0) ? " - ATTENTION : une position est ouverte, elle n'est plus surveillée" : ""));
      return INIT_PARAMETERS_INCORRECT;
     }

   ENUM_ACCOUNT_MARGIN_MODE mm = (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE);
   g_isHedging = (mm == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   g_filling = DetectFilling();
   g_login = AccountInfoInteger(ACCOUNT_LOGIN);
   g_gvPrefix = "IAB_" + IntegerToString(g_login) + "_" + IntegerToString((long)InpMagic) + "_";
   g_posGvName = "IAB_pos_" + IntegerToString((long)InpMagic) + "_" + _Symbol;
   CheckAccountChange();
   LoadExtraHolidays();

   // Les variables du robot gardent leur valeur quand il est réinitialisé sans être rechargé (changement de paramètres,
   // d'unité de temps ou de symbole du graphique) : tout ce qui décrit la séance et le compte est remis à zéro ici.
   g_winterOffsetSec = InpServerGMTWinter * 3600;
   g_dstRule = (int)InpServerDST;
   g_dstCheckDay = 0;
   g_offsetKnown = false;
   g_knownWinterSec = 0;
   g_clockDoubt = false;
   g_clockBadTicks = 0;
   g_clockBadSince = 0;
   g_clockWarnDay = 0;
   g_clockOddMonth = 0;
   g_clockLogged = false;
   g_clockFirst = true;
   g_blindAlertDay = 0;
   g_prevTick = 0;
   g_tickGmt = 0;
   g_clockServerDay = 0;
   g_nyDay = 0;
   g_closeMin = 0;
   g_flatMin = 0;
   g_flatCutMin = 0;
   g_sessionReady = false;
   g_sessionInvalid = false;
   g_notReadyLogDay = 0;
   g_openAlertDay = 0;
   g_dupWarned = false;
   g_closedTicket = 0;
   g_closeSentTicket = 0;
   g_closeSentTime = 0;
   g_lastCloseTry = 0;
   g_lastStopTry = 0;
   g_lastCloseAlert = 0;
   g_closeFailSince = 0;
   g_dailyHalt = false;
   g_dayBalMsc = 0;
   g_peakMsc = 0;
   g_lastFlowMsc = 0;
   g_dayFlowTk = -1;
   g_peakFlowTk = -1;
   g_lastFlowTk = 0;
   g_flowBalance = -1.0;
   g_balChangeTime = 0;
   g_lossCheckPending = false;
   g_dayFlow = 0.0;
   g_peakFlow = 0.0;
   // horloge : testeur ou réglage manuel ; sur un compte, dernier décalage confirmé (mémorisé) ou mesure provisoire,
   // à confirmer à la première cotation
   RestoreWinterOffset();
   UpdateWinterOffset(0);

   // protections persistantes
   if(InpResetProtection)
     {
      // réarmement à usage unique : un paramètre laissé sur true ne réarme pas le robot à chaque redémarrage
      if(GVGet("rearm", 0.0) < 0.5)
        {
         GVDel("halt");
         GVDel("peak");
         GVDel("peakms");
         GVDel("peaktk");
         GVSet("rearm", 1.0);
         Print("IABot: protection drawdown réarmée - remettez maintenant 'Réarmer après un arrêt drawdown' sur false");
        }
      else
         Print("IABot: 'Réarmer après un arrêt drawdown' est resté sur true : réarmement déjà fait, sans effet. Remettez-le sur false (puis sur true pour réarmer une autre fois).");
     }
   else
      GVDel("rearm");
   GVFlush();
   g_ddHalt = (GVGet("halt", 0.0) > 0.5);
   g_noStopDay = (datetime)(long)GVGet("nostop", 0.0);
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
      RefreshClock(started, false);
      // sur un compte, la journée n'est ancrée qu'à la première cotation
      if(g_isTester || !InpAutoGMT)
         UpdateDayAnchor(started);
     }
   ComputeMonthStats();
   g_hadPosition = (CountMyPositions() > 0);
   g_exitPending = false;
   RequestHistory();

   // positions portant le numéro magique du robot sur un autre symbole : un deuxième exemplaire avec le même numéro ?
   int other = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) != _Symbol)
         other++;
     }
   if(other > 0 && orphans == 0)
      PrintFormat("IABot: ATTENTION - %d position(s) portent le numéro magique du robot sur un autre symbole : autre exemplaire du robot avec le même numéro (donnez-en un différent à chacun), ou symbole du graphique changé en cours de position", other);

   if(_Period != PERIOD_M5)
      Print("IABot: info - le robot calcule sur les bougies M1 et M5 quel que soit le graphique ; M5 est conseillé");
   PrintFormat("IABot: démarré sur %s | %s | compte %s | profil %s : volatilité visée %.2f%%/jour, exposition max x%.1f | stop %.2f x volatilité | perte jour max %.1f%% | drawdown max %.1f%%",
               _Symbol, (InpMode == OPR_MODE_DYNAMIC ? "OPR dynamique" : "OPR classique"), (g_isHedging ? "hedging" : "netting"),
               ProfileName(), EffVolTargetPct(), EffMaxLeverage(), InpStopVolMult, EffDailyLossPct(), EffMaxDrawdownPct());
   if(InpStopVolMult <= 0.0)
      Print("IABot: ATTENTION - aucun stop de protection : en cas de coupure du terminal, la position reste sans protection");
   if(g_ddHalt)
     {
      if(InpResetProtection)
         Print("IABot: ATTENTION - le robot est à l'arrêt (drawdown max atteint). Pour réarmer : remettez 'Réarmer après un arrêt drawdown' sur false, validez, puis de nouveau sur true.");
      else
         Print("IABot: ATTENTION - le robot est à l'arrêt (drawdown max atteint précédemment). Réglez 'Réarmer après un arrêt drawdown' sur true pour reprendre.");
     }

   EventSetTimer(30);
   g_status = "Démarré - en attente de la première cotation";
   UpdatePanel(true);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(g_peakEquity > 0.0 && g_peakReady)
      SavePeak();
   GVFlush();
   Comment("");
   PrintFormat("IABot: arrêté (raison %d)", reason);
   // Le robot s'arrête pour de bon (retiré du graphique, graphique ou terminal fermé) alors qu'une position est
   // ouverte : elle n'est plus surveillée. Quand il redémarre aussitôt (paramètres, graphique, recompilation), c'est
   // OnInit qui vérifie que la position est toujours la sienne.
   if(!g_isTester && reason != REASON_CHARTCHANGE && reason != REASON_PARAMETERS && reason != REASON_RECOMPILE &&
      PositionsTotal() > 0 && CountMyPositions() > 0)
     {
      string w = "IABot: ATTENTION - le robot s'arrête alors qu'une position est ouverte sur " + _Symbol +
                 " : elle n'est plus surveillée (ni sortie suiveuse, ni fermeture de fin de séance), il ne lui reste que son stop";
      // changement de compte ou reconnexion : le terminal recharge le robot aussitôt, une ligne de journal suffit
      if(reason == REASON_ACCOUNT)
         w = "IABot: info - changement de compte ou reconnexion au courtier alors qu'une position est ouverte sur " + _Symbol +
             " : le robot redémarre aussitôt. Si le terminal est passé sur un autre compte, cette position n'est plus surveillée (une alerte le signale au redémarrage)";
      Print(w);
      if(reason != REASON_CLOSE && reason != REASON_ACCOUNT)
         Alert(w);
     }
  }

void OnTimer()
  {
   // la fermeture de fin de séance part sur une cotation du symbole : si le courtier ne cote plus (ou refuse l'ordre),
   // la position reste ouverte avec son seul stop. L'utilisateur est prévenu, une fois par jour.
   if(g_closeMin > 0 && g_openAlertDay != g_nyDay && (g_lastCloseAlert == 0 || TimeCurrent() - g_lastCloseAlert >= 900) &&
      g_prevTick > 0 && g_tickGmt > 0 && PositionsTotal() > 0 && CountMyPositions() > 0)
     {
      // heure du serveur en l'absence de cotation = heure de la dernière cotation + temps écoulé depuis sur l'ordinateur.
      // (L'heure estimée par le terminal suit l'horloge de l'ordinateur : quelques minutes d'avance suffiraient à
      // donner l'alerte avant la fermeture normale.)
      datetime est = g_prevTick + (TimeGMT() - g_tickGmt);
      if(est + g_nyShiftSec >= g_nyDay + (g_flatMin + 2) * 60)
        {
         g_openAlertDay = g_nyDay;
         string m = "IABot: POSITION ENCORE OUVERTE après l'heure de fermeture de la séance (cotations interrompues ou ordre refusé) - à fermer à la main dès que possible";
         Print(m);
         if(!g_isTester)
            Alert(m);
        }
     }
   UpdatePanel(true);
  }

void OnTick()
  {
   // Compte identifié seulement après le démarrage (robot chargé avant la connexion du terminal) ou changé sans
   // rechargement : les valeurs mémorisées relues au démarrage étaient celles d'un autre compte, tout est relu.
   // (Un numéro de compte nul, terminal momentanément sans compte, ne compte pas.)
   long login = AccountInfoInteger(ACCOUNT_LOGIN);
   if(!g_isTester && login != 0 && login != g_login)
     {
      PrintFormat("IABot: compte %I64d identifié après le démarrage du robot - protections mémorisées relues pour ce compte", login);
      if(OnInit() != INIT_SUCCEEDED)
         return;
     }
   MarkPositionAccount(PositionsTotal() > 0 && CountMyPositions() > 0);
   datetime now = TimeCurrent();
   datetime prevTick = g_prevTick;
   g_prevTick = now;
   g_tickGmt = TimeGMT();
   if(prevTick == 0)
      g_balChangeTime = now;           // première cotation : les fonds ont pu varier pendant que le robot était arrêté
   RefreshClock(now, true);
   SaveWinterOffset();
   if(!ClockTrusted())
     {
      // Heure de New York inconnue (décalage du serveur jamais confirmé, ni à ce lancement ni avant) : rien de ce qui
      // dépend de l'heure n'est fait. Une position déjà ouverte garde son stop et le coupe-circuit drawdown, mais rien
      // ne la fermera : l'utilisateur est prévenu, une fois par jour.
      UpdateProtections();
      if(PositionsTotal() > 0 && CountMyPositions() > 0)
        {
         EnsureStops(now);
         if(g_clockBadTicks >= 3 && now - g_clockBadSince >= 60 && g_blindAlertDay != DayStart(now))
           {
            g_blindAlertDay = DayStart(now);
            string blind = "IABot: ATTENTION - une position est ouverte sur " + _Symbol +
                           " alors que l'heure du serveur n'a jamais pu être confirmée : elle n'est PAS surveillée (ni sortie suiveuse, ni fermeture de fin de séance), il ne lui reste que son stop. Corrigez l'heure de l'ordinateur ou fermez-la à la main";
            Print(blind);
            Alert(blind);
           }
        }
      g_status = "Heure du serveur en cours de vérification - aucune décision avant sa confirmation";
      UpdatePanel(false);
      return;
     }
   // testeur, réglage manuel : la règle d'heure d'été du serveur est contrôlée dans les cotations une fois par jour de
   // New York (sur un compte, elle l'est à chaque mesure du décalage GMT)
   if(InpAutoDST && (g_isTester || !InpAutoGMT) && g_dstCheckDay != DayStart(now + g_nyShiftSec))
     {
      bool ruleChanged = false;
      for(int pass = 0; pass < 3 && CheckDstRule(now, false, 0); pass++)
         ruleChanged = true;
      if(ruleChanged)
        {
         if(!g_isTester)
           {
            GVSet("rule", (double)(ManualClockKey() * 10 + g_dstRule + 1));
            GVFlush();
           }
         int oldShift = g_nyShiftSec;
         g_nyShiftSec = (int)(ServerToNY(now) - now);
         if(g_nyShiftSec != oldShift && g_nyDay != 0)
           {
            g_nyDay = 0;                 // l'heure de New York a changé : la séance du jour est recalculée
            g_dayStart = 0;
           }
        }
      g_dstCheckDay = DayStart(now + g_nyShiftSec);
     }
   UpdateDayAnchor(now);
   UpdateProtections();

   datetime ny = now + g_nyShiftSec;
   datetime nyDay = DayStart(ny);
   if(nyDay != g_nyDay)
     {
      if(InpAutoDST)
         CheckClockAgainstQuotes(nyDay);
      StartNewDay(nyDay);
     }
   int sec = SecondOfDay(ny);
   int m = sec / 60;
   bool inSession = (g_closeMin > 0 && m >= NY_OPEN_MIN && m < g_flatMin);

   // compte réel ou démo : le robot ne peut pas vérifier seul le fuseau horaire de l'ordinateur. L'heure d'ouverture
   // qu'il en déduit est écrite une fois dans le journal, avec ce que l'horloge de l'ordinateur doit afficher à ce
   // moment-là : l'utilisateur la contrôle d'un coup d'œil, que l'ordinateur soit à l'heure de Paris ou non (VPS).
   // Elle est réécrite après l'alerte « le décalage GMT d'hiver du serveur a changé » : nouvelle mesure à contrôler.
   // Réglage manuel : rien ne mesure l'heure du serveur, donc rien ne signale un décalage ou une règle d'heure d'été
   // mal choisis. La ligne y est réécrite, avec une alerte, chaque fois que l'heure d'ouverture annoncée change
   // (changements d'heure de mars, de fin octobre et de début novembre) : c'est là qu'un réglage faux se voit. La
   // dernière heure annoncée est mémorisée, pour que l'alerte vienne aussi quand le terminal a été relancé entre-temps.
   // La saison (heure d'été ou d'hiver aux États-Unis et en Europe) est mémorisée avec elle : les heures annoncées sont
   // les mêmes en plein été et en plein hiver, et un terminal éteint pendant les deux changements d'heure d'un automne
   // ou d'un printemps ne verrait sinon aucune différence au lancement suivant.
   if(!g_isTester && g_closeMin > 0 && !g_clockDoubt && (!g_clockLogged || (!InpAutoGMT && g_clockLogDay != g_nyDay)))
     {
      g_clockLogDay = g_nyDay;
      int openSrv = SecondOfDay(g_openServer);
      int openParis = NY_OPEN_MIN + 360 - (IsUSDST(g_nyDay) ? 60 : 0) + (IsEUDST(g_nyDay) ? 60 : 0);
      int key = ((openSrv / 60) * 1440 + openParis) * 4 + (IsUSDST(g_nyDay) ? 2 : 0) + (IsEUDST(g_nyDay) ? 1 : 0);
      if(!InpAutoGMT && !g_clockLogged)
         g_clockLogKey = (int)GVGet("clk", -1.0);       // heure et saison annoncées par la dernière ligne d'un lancement précédent
      if(!g_clockLogged || key != g_clockLogKey)
        {
         bool redo = (!InpAutoGMT && g_clockLogKey >= 0 && key != g_clockLogKey);    // l'heure annoncée ou la saison a changé
         g_clockLogged = true;
         g_clockLogKey = key;
         if(!InpAutoGMT)
           {
            GVSet("clk", (double)key);
            GVFlush();
           }
         string line = StringFormat("IABot: Wall Street ouvre aujourd'hui à %s heure serveur (%s à New York, %s à Paris). %s : quand il est %s à Paris, ",
                                    FmtMinute(openSrv / 60), FmtMinute(NY_OPEN_MIN), FmtMinute(openParis),
                                    (InpAutoGMT ? "Contrôle à faire une fois" : "Contrôle à refaire chaque fois que le robot écrit cette ligne (au lancement, puis aux changements d'heure de mars, de fin octobre et de début novembre)"),
                                    FmtMinute(openParis));
         if(InpAutoGMT)
            line += "l'horloge de cet ordinateur doit afficher " + FmtMinute((((openSrv + LocalMinusServerSec()) % 86400 + 86400) % 86400) / 60) +
                    ". Si elle affiche autre chose, l'heure ou le fuseau horaire de l'ordinateur est faux et le robot se tromperait d'heure : corrigez-les dans Windows, puis relancez le robot.";
         else
            // décalage GMT réglé à la main : l'horloge de l'ordinateur ne sert pas à situer les séances, c'est le réglage qui se contrôle
            line += "l'heure du serveur (celle de la fenêtre « Observation du marché » de MetaTrader) doit être " + FmtMinute(openSrv / 60) +
                    ". Sinon, le réglage 'Décalage GMT du serveur en hiver' saisi à la main ou le réglage 'Heure d'été appliquée par le serveur' ne correspond pas à votre courtier et le robot se tromperait d'heure : corrigez ce réglage, puis relancez le robot. En réglage manuel, le robot ne mesure pas l'heure du serveur : seul ce contrôle révèle un réglage faux.";
         Print(line);
         if(redo)
            Alert(line);
        }
     }
   // testeur : l'heure du serveur n'y est pas mesurable, le réglage utilisé est rappelé une fois dans le journal
   if(g_isTester && !g_clockLogged)
     {
      g_clockLogged = true;
      PrintFormat("IABot: testeur - l'heure du serveur ne peut pas y être mesurée : réglage manuel GMT%+d en hiver, heure d'été %s, soit Wall Street (09h30-16h00 New York) de %s à %s heure serveur à cette date. À comparer avec le graphique de votre courtier (paramètres 'Horaires').",
                  InpServerGMTWinter, (g_dstRule == 0 ? "américaine" : (g_dstRule == 1 ? "européenne" : "absente")),
                  FmtMinute((((NY_OPEN_MIN * 60 - g_nyShiftSec) % 86400 + 86400) % 86400) / 60),
                  FmtMinute((((NY_CLOSE_MIN * 60 - g_nyShiftSec) % 86400 + 86400) % 86400) / 60));
     }

   // suivi de la position : disparition (stop touché), fin de séance, sortie en attente
   int npos = (PositionsTotal() > 0) ? CountMyPositions() : 0;
   if(npos == 0)
     {
      g_exitPending = false;            // plus rien à fermer
      g_closeFailSince = 0;
     }
   if(npos == 0 && g_hadPosition)
     {
      g_hadPosition = false;
      g_exitPending = false;
      ComputeTodayStats();
      ComputeMonthStats();
      // disparue peu après un ordre de clôture du robot accepté par le serveur, ou resté sans réponse : c'est
      // l'exécution de cet ordre
      if(g_closeAckTime != 0 && now - g_closeAckTime <= 300)
         Print("IABot: clôture du robot confirmée - la position n'est plus ouverte");
      else
         Print("IABot: position clôturée hors décision (stop de protection ou intervention manuelle)");
     }
   if(npos == 0)
      g_closeAckTime = 0;
   if(npos > 0)
     {
      if(g_hadPosition && prevTick > 0 && now - prevTick >= 1800)
         PrintFormat("IABot: ATTENTION - position restée ouverte pendant %d minutes sans cotation (marché fermé ou flux coupé). Si cela se répète à l'heure de la fermeture, l'horloge du serveur est mal réglée : voir les paramètres 'Horaires'.",
                     (int)((now - prevTick) / 60));
      g_hadPosition = true;
      if(npos > 1 && !g_dupWarned)
        {
         g_dupWarned = true;
         string dup = "IABot: " + IntegerToString(npos) + " positions du robot ouvertes sur " + _Symbol + " au lieu d'une seule - le robot tourne-t-il sur deux graphiques avec le même numéro magique ?";
         Print(dup);
         if(!g_isTester)
            Alert(dup);
        }
      // position héritée d'une séance précédente (ordinateur en veille, coupure ou redémarrage à l'heure de la fermeture) :
      // elle n'appartient pas à la séance du jour, elle est fermée
      bool stale = false;
      ulong sTicket = 0;
      int sDir = 0;
      if(inSession && FindMyPosition(sTicket, sDir) && PositionSelectByTicket(sTicket) &&
         (datetime)PositionGetInteger(POSITION_TIME) < g_openServer)
         stale = true;
      // nouvel essai toutes les 5 secondes ; toutes les 30 secondes quand l'échec dure depuis plus d'une minute
      int closeWait = (g_closeFailSince != 0 && now - g_closeFailSince >= 60) ? 30 : 5;
      if((!inSession || g_exitPending || stale) && now - g_lastCloseTry >= closeWait)
        {
         g_lastCloseTry = now;
         string reason = "sortie suiveuse";
         if(g_ddHalt && InpCloseOnMaxDD)
            reason = "drawdown max";
         else
            if(g_dailyHalt && InpCloseOnDailyLoss)
               reason = "perte journalière max";
         if(stale && !g_exitPending)
            reason = "position d'une séance précédente";
         if(!inSession)
            reason = (g_closeMin > 0 && m >= g_flatMin) ? "fin de séance" : "position hors séance";
         CloseAllMine(reason);
         if(CountMyPositions() == 0)
           {
            g_hadPosition = false;
            g_exitPending = false;
            g_closeFailSince = 0;
            ComputeTodayStats();
            ComputeMonthStats();
           }
         else
           {
            if(g_closeFailSince == 0)
               g_closeFailSince = now;
            if(now - g_closeFailSince >= 60 && now - g_lastCloseAlert >= 900)
              {
               g_lastCloseAlert = now;
               string am = "IABot: IMPOSSIBLE DE FERMER la position sur " + _Symbol + " (" + reason + ") - vérifiez le bouton Algo Trading et fermez-la à la main";
               Print(am);
               if(!g_isTester)
                  Alert(am);
              }
           }
        }
      EnsureStops(now);
     }

   if(!inSession)
     {
      if(npos > 0 && g_closeFailSince != 0 && now - g_closeFailSince >= 60)
         g_status = "ATTENTION : position encore ouverte hors séance - fermeture en échec, nouvel essai toutes les 30 secondes";
      else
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

   // niveaux du jour : calculés dès l'ouverture, nouvel essai toutes les 10 secondes tant qu'ils ne sont pas prêts
   // (historique pas encore chargé, ou ouverture absente de l'historique M1 : il peut encore être en cours de rattrapage)
   if(!g_sessionReady && now - g_lastPrepareTry >= 10)
     {
      g_lastPrepareTry = now;
      string why = "";
      int rc = PrepareSession(why);
      if(rc == 0)
        {
         ApplyBrokerClose();
         g_sessionReady = true;
         g_sessionInvalid = false;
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
         if(rc == 3 && !g_sessionInvalid)
            Print("IABot: pas de cotation à l'ouverture de Wall Street dans l'historique M1 - aucune décision tant qu'elle manque");
         g_sessionInvalid = (rc == 3);
         RequestHistory();
         if(rc != 3 && m >= NY_OPEN_MIN + 5 && g_notReadyLogDay != g_nyDay)
           {
            // la raison n'était visible que sur le panneau : une ligne par jour dans le journal (et une aide, une fois, dans le testeur)
            if(rc == 4 && g_notReadyLogDay == 0)
               Print("IABot: testeur - aucun trade possible : le robot lit les bougies M1, que la modélisation 'Prix d'ouverture uniquement' ne fournit pas. Choisir 'OHLC sur M1', 'Chaque tick' ou 'Chaque tick basé sur des ticks réels'.");
            g_notReadyLogDay = g_nyDay;
            Print("IABot: niveaux du jour indisponibles - " + why);
           }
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
           {
            g_markDone = mk;
            g_status = "New York " + FmtMinute(mk) + " : délai d'exécution dépassé (démarrage ou coupure), pas d'entrée à ce repère";
            Print("IABot: " + g_status);
           }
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
