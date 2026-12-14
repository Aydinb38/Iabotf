//+------------------------------------------------------------------+
//| IABot_Scalper.mq5                                                |
//| Expert Advisor intraday a fenetres horaires (heure locale des     |
//| places financieres), risque fixe par trade, garde-fous en dur.    |
//| v2.00 : benchmark europeen (BCE), jours BCE et TARGET exclus,     |
//| ancre datee, aucun ordre a 08:30 New York, commission notionnelle.|
//| v2.01 : suivi en reel (export quotidien des trades, cotes et prix |
//| executes au journal), journal ajoute en fin de fichier.           |
//| v2.02 (revue independante) : fichiers du testeur separes du reel  |
//| (login dans le nom), pic corrige des depots et retraits, arret de |
//| securite reessaye sans cloture avant 5 min, etat durable (flush), |
//| position rattachee par le resultat de l'ordre, positions non      |
//| suivies reprises, stop verifie, verrou d'instance, controles BCE  |
//| et horloge, entree manquee journalisee.                           |
//| v2.03 (seconde revue) : depots et retraits du week-end vus, pic   |
//| decale en proportion, solde controle contre l'historique avant    |
//| tout pic ou arret, rearmement a usage unique, relais d'instance   |
//| avec relecture de l'etat, journal tenu par la seule instance      |
//| active, fichier d'etat ecrit a cote puis remplace, notifications  |
//| de 255 caracteres au plus et une fois par position, EURUSD exige  |
//| en reel, export confirme, motif exact des entrees manquees.       |
//| Troisieme revue : stop repose et sortie d'urgence aussi pendant   |
//| l'arret de securite, echec d'une sortie d'urgence notifie tout de |
//| suite, operation de solde en transit jamais comptee deux fois,    |
//| rearmement non transmis a un autre compte, dates BCE ajoutees     |
//| dans l'ordre, copie .bak verifiee.                                |
//| Fichier autonome (aucun include) : execution par OrderSend brut.  |
//| Code en ASCII pur.                                                |
//+------------------------------------------------------------------+
#property copyright   "IABot"
#property version     "2.03"
#property description "IABot_Scalper : modules intraday a heures fixes (New York, Londres, Francfort, Tokyo)."
#property description "Defaut : vente EURUSD 13:45-14:00 Francfort avant le benchmark BCE (candidat C6, NON VALIDE)."
#property description "Stop loss obligatoire, risque en % du capital, perte du jour et drawdown plafonnes."
#property description "Aucune cloture volontaire avant 5 minutes (contrat UE), sauf position sans stop au-dela de son stop."

//--- fuseaux horaires des places financieres
enum ENUM_ZONE
  {
   ZONE_NEW_YORK  = 0,  // New York (heure d'ete US)
   ZONE_LONDON    = 1,  // Londres (heure d'ete UE)
   ZONE_FRANKFURT = 2,  // Francfort / CET (heure d'ete UE)
   ZONE_TOKYO     = 3,  // Tokyo (pas d'heure d'ete)
   ZONE_SERVER    = 4   // heure du serveur du courtier
  };

//--- regle d'heure d'ete appliquee par le serveur du courtier
enum ENUM_DST_RULE
  {
   DST_US   = 0,  // serveur "cloture New York" (Fusion, IC Markets...) : +1 h pendant l'heure d'ete US
   DST_EU   = 1,  // +1 h pendant l'heure d'ete europeenne
   DST_NONE = 2   // pas de changement d'heure
  };

//--- sens d'un module
enum ENUM_MODULE_DIR
  {
   DIR_LONG  = 1,   // achat
   DIR_SHORT = -1   // vente
  };

//+------------------------------------------------------------------+
//| Parametres                                                        |
//+------------------------------------------------------------------+
input group "=== Module 1 (defaut : jambe S, achat de dollars avant le benchmark de 14:00) ==="
input bool            InpM1Enabled   = true;            // Module 1 actif
input ENUM_MODULE_DIR InpM1Dir       = DIR_SHORT;       // Module 1 : sens (EURUSD : vente = achat de dollars)
input ENUM_ZONE       InpM1EntryZone = ZONE_FRANKFURT;  // Module 1 : fuseau de l'entree
input int             InpM1EntryHHMM = 1345;            // Module 1 : heure d'entree (HHMM, ex. 1345 = 13:45)
input ENUM_ZONE       InpM1ExitZone  = ZONE_FRANKFURT;  // Module 1 : fuseau de la sortie
input int             InpM1ExitHHMM  = 1400;            // Module 1 : heure de sortie (HHMM)
input double          InpM1StopSigma = 3.0;             // Module 1 : stop = k x ecart-type de la fenetre (20 j)
input string          InpM1Days      = "12345";         // Module 1 : jours autorises (1 = lundi ... 5 = vendredi)

input group "=== Module 2 (option : jambe L, revente des dollars apres le benchmark ; candidat C8 si actif) ==="
input bool            InpM2Enabled   = false;           // Module 2 actif (desactive par defaut : DSR plus faible)
input ENUM_MODULE_DIR InpM2Dir       = DIR_LONG;        // Module 2 : sens
input ENUM_ZONE       InpM2EntryZone = ZONE_FRANKFURT;  // Module 2 : fuseau de l'entree
input int             InpM2EntryHHMM = 1400;            // Module 2 : heure d'entree (HHMM)
input ENUM_ZONE       InpM2ExitZone  = ZONE_FRANKFURT;  // Module 2 : fuseau de la sortie
input int             InpM2ExitHHMM  = 1415;            // Module 2 : heure de sortie (HHMM)
input double          InpM2StopSigma = 3.0;             // Module 2 : stop = k x ecart-type de la fenetre (20 j)
input string          InpM2Days      = "12345";         // Module 2 : jours autorises

input group "=== Risque ==="
input double InpRiskPct          = 0.50;   // Risque par trade (% du capital, max 2)
input double InpMaxDailyLossPct  = 2.0;    // Perte du jour max (%) : plus d'entree jusqu'au lendemain
input double InpMaxDDPct         = 15.0;   // Drawdown max depuis le pic (%) : arret definitif
input int    InpMaxTradesPerDay  = 4;      // Nombre max d'entrees par jour (tous modules)
input double InpMaxLot           = 50.0;   // Volume max par position
input double InpMinLotMaxRiskPct = 1.0;    // Lot min autorise si son risque reste <= ce % (sinon pas de trade)
input double InpCommissionPerLot = 0.0;    // Commission aller-retour fixe par lot (devise du compte), pour le calcul du lot
input double InpCommissionPer100k = 4.5;   // Commission aller-retour par 100 000 de notionnel (devise du compte ; Fusion Zero UE : 4.5)
input int    InpSigmaDays        = 20;     // Nombre de jours pour l'ecart-type de chaque fenetre

input group "=== Filtres ==="
input int    InpMaxSpreadPoints  = 20;     // Spread max a l'entree (points ; 0 = pas de filtre ; securite, ne joue pas en temps normal)
input bool   InpNewsFilter       = false;  // Pas d'entree autour des annonces a fort impact (hors strategie validee : false)
input int    InpNewsBeforeMin    = 30;     // Minutes avant l'annonce
input int    InpNewsAfterMin     = 30;     // Minutes apres l'annonce
input string InpNewsCurrencies   = "USD,EUR"; // Devises surveillees (separees par des virgules)
input string InpNewsFile         = "IABot_news.csv"; // Testeur : fichier d'annonces (dossier commun, heure UTC)
input bool   InpYearEndPause     = true;   // Pas d'entree du 24/12 au 02/01
input int    InpRolloverBlockMin = 60;     // Pas d'entree a moins de N min de minuit serveur (rollover)

input group "=== Benchmark europeen et calendrier ==="
input bool   InpSkipEcbDays          = true;   // Pas d'entree les jours de decision de politique monetaire de la BCE
input string InpEcbExtraDates        = "";     // Dates BCE supplementaires "AAAA.MM.JJ;AAAA.MM.JJ" (au-dela de la liste integree ; ',' accepte)
input bool   InpEcbLiveCalendar      = true;   // En reel : verifier aussi le calendrier economique MT5 (decision BCE du jour)
input bool   InpSkipTargetHolidays   = true;   // Pas d'entree les jours feries TARGET (Vendredi saint, lundi de Paques, 1er mai, 25-26/12, 1/1)
input bool   InpBenchmarkAnchorRule  = true;   // Avant le 01/07/2016 : heures de Francfort +15 min (benchmark 14:15 -> 14:00), backtests longs
input int    InpAvoidNyMinute        = 510;    // Aucun ordre a cette minute de New York (510 = 08:30 ; -1 = desactive)

input group "=== Horloge du serveur ==="
input int           InpServerUtcWinter = 2;       // Decalage UTC du serveur en hiver (Fusion Markets : 2)
input ENUM_DST_RULE InpServerDst       = DST_US;  // Regle d'heure d'ete du serveur (Fusion Markets : US)

input group "=== Execution ==="
input long   InpMagic           = 26120101;        // Numero magique (un seul graphique par compte, symbole et magic)
input int    InpDeviationPoints = 50;              // Glissement max accepte (points)
input int    InpMinHoldSec      = 330;             // Duree min avant toute cloture volontaire (s, >= 300)
input string InpComment         = "IABot_Scalper"; // Commentaire des ordres (24 caracteres max, sans '|')

input group "=== Securite et journal ==="
input bool   InpResetHalt    = false;  // Rearmer apres un arret de securite (remettre a false ensuite)
input bool   InpLogDecisions = true;   // Journal CSV des decisions (dossier commun)
input bool   InpNotify       = true;   // Notifications push (arrets, erreurs, bilan)

//+------------------------------------------------------------------+
//| Constantes et etat                                                |
//+------------------------------------------------------------------+
#define MAX_MODULES 2
#define MAX_NEWS    4000
#define NOTICE_SLOTS 32
#define HISTORY_END ((datetime)32503680000)   // 3000.01.01 : fin des lectures d'historique (TimeCurrent fige le week-end)

struct ModuleCfg
  {
   bool              enabled;
   int               dir;
   int               entryZone;
   int               entryMin;      // minute du jour (heure locale) de l'entree
   int               exitZone;
   int               exitMin;       // minute du jour (heure locale) de la sortie
   double            stopSigma;
   string            days;
  };

struct ModuleState
  {
   datetime          lastEntryDay;  // jour local (minuit UTC du jour local) de la derniere entree
   ulong             ticket;        // position ouverte par le module (0 si aucune)
   datetime          plannedExitUtc;
   double            stopPrice;     // stop voulu de la position ouverte (pose de nouveau s'il manque)
   double            sigma;         // ecart-type des rendements de la fenetre (fraction)
   int               sigmaCount;
  };

ModuleCfg   g_mod[MAX_MODULES];
ModuleState g_st[MAX_MODULES];
datetime    g_urgTry[MAX_MODULES];   // reel : barre M1 de la derniere sortie d'urgence tentee entre deux minutes

bool     g_isTester = false;
bool     g_hedging = true;
ENUM_ORDER_TYPE_FILLING g_filling = ORDER_FILLING_FOK;
datetime g_lastBarTime = 0;
datetime g_newsUtc[];
int      g_newsCount = 0;
datetime g_newsLoadedUntil = 0;
int      g_logHandle = INVALID_HANDLE;
double   g_peakEquity = 0.0;
double   g_balOps = 0.0;           // depots, retraits et credits cumules depuis g_peakSince (deja reportes sur le pic)
datetime g_peakSince = 0;          // reference (heure serveur) : debut du suivi du pic et des deals qui expliquent le solde
bool     g_halted = false;
datetime g_lastDailyReport = 0;
bool     g_exportPending = false;  // reel : export des trades a faire (cloture detectee)
datetime g_ecb[];                 // jours (minuit) de decision BCE, heure de Francfort
int      g_ecbCount = 0;
datetime g_ecbLast = 0;
bool     g_ecbWarned = false;      // avertissement "liste BCE bientot epuisee" deja envoye
datetime g_anchorSwitch = 0;      // 2016-07-01 : bascule du benchmark de 14:15 a 14:00 (Francfort)
double   g_token = 0.0;            // jeton de cette instance (verrou : une instance par compte, symbole et magic)
bool     g_passive = false;        // une autre instance active detient le verrou : aucune action
datetime g_lastHaltNotify = 0;     // derniere notification "positions encore ouvertes" pendant l'arret
ulong    g_noticeKey[NOTICE_SLOTS]; // notifications deja faites : position x 4 + motif (anneau, une par cle)
int      g_noticePos = 0;
datetime g_ddBreachAt = 0;         // reel : premier constat du seuil de drawdown, heure GMT (arret confirme 30 s plus tard)
string   g_ddWhy = "";             // motif du dernier refus de CheckDrawdown (journal des entrees refusees)
datetime g_ecbCalFailDay = 0;      // reel : dernier jour signale "jour BCE non verifiable"
bool     g_ready = false;          // etat lie au compte initialise (numero de compte connu)
long     g_login = 0;              // compte de l'etat charge : noms des variables globales et des fichiers
string   g_stateSym = "";          // symbole de l'etat charge (idem)
double   g_staleBeat = 0.0;        // instance passive : battement fige deja constate (relais au second constat)
datetime g_firstBarUtc = 0;        // premiere barre traitee depuis le demarrage ou le relais (UTC)
double   g_ancBal = 0.0;           // reel : solde (credit compris) a la reference ; les deals dates d'avant y sont deja
double   g_histGap = 0.0;          // reel : ecart solde - (reference + deals depuis) du dernier controle (0 si explique)
double   g_histGapLast = 0.0;      // reel : ecart en cours d'observation
datetime g_histGapSince = 0;       // reel : debut (GMT) de l'ecart en cours d'observation
bool     g_histGapNotified = false; // reel : ecart en transit deja signale
int      g_noStopSeen = 0;         // reel : positions de l'EA sans stop au dernier controle (arret apres changement de compte)

// fin du suivi d'une position par un module (le stop voulu n'a plus d'objet)
void ClearModule(const int k)
  {
   g_st[k].ticket = 0;
   g_st[k].stopPrice = 0.0;
  }

//+------------------------------------------------------------------+
//| Outils de chaines et de nombres                                   |
//+------------------------------------------------------------------+
// variables globales du terminal : propres au compte, au symbole et au magic (un compte demo et un compte reel
// dans le meme terminal ne partagent ni le pic ni l'arret)
// compte et symbole de l'etat : figes a l'initialisation (un changement de compte ou de symbole ne melange pas les
// etats : OnDeinit ecrit encore celui qu'il a charge)
long StateLogin()
  {
   return (g_login != 0) ? g_login : AccountInfoInteger(ACCOUNT_LOGIN);
  }

string StateSymbol()
  {
   return (g_stateSym != "") ? g_stateSym : _Symbol;
  }

string Key(const string suffix)
  {
   return StringFormat("IABotScalper_%I64d_%s_%I64d_%s", StateLogin(), StateSymbol(), InpMagic, suffix);
  }

// marque du rearmement deja fait : propre au terminal, au symbole et au magic, pas au compte (le parametre
// InpResetHalt appartient au graphique : apres un changement de compte, laisse a true, il ne rearme pas l'autre compte)
string RstKey()
  {
   return StringFormat("IABotScalper_%s_%I64d_rst", StateSymbol(), InpMagic);
  }

// racine des fichiers du dossier commun : "_tester" dans le testeur, numero de compte en reel (un backtest ne
// melange jamais ses lignes au journal ni a l'export de la demo ou du reel)
string FileBase()
  {
   if(g_isTester)
      return StringFormat("IABot_Scalper_%s_%I64d_tester", StateSymbol(), InpMagic);
   return StringFormat("IABot_Scalper_%s_%I64d_%I64d", StateSymbol(), InpMagic, StateLogin());
  }

// copie de l'etat dans un fichier du dossier commun : les variables globales sont effacees par MT5 apres 4 semaines
// sans acces (terminal eteint) ; le fichier, lui, n'expire pas
string StateFileName()
  {
   return FileBase() + "_etat.csv";
  }

// ecrit un fichier temporaire puis remplace le fichier d'etat (FileMove) : une coupure pendant l'ecriture du
// temporaire laisse l'ancien fichier intact ; un fichier coupe malgre tout serait lu comme illisible (arret par
// prudence). "ancb" : solde de la reference ; "rst" : rearmement deja fait (InpResetHalt encore a true)
void SaveStateFile()
  {
   static bool warned = false;
   string tmp = FileBase() + "_etat.tmp";
   int h = FileOpen(tmp, FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ',');
   if(h == INVALID_HANDLE)
     {
      if(!warned)
         PrintFormat("IABot_Scalper: fichier d'etat impossible a ecrire (erreur %d)", GetLastError());
      warned = true;
      return;
     }
   FileWrite(h, "peak", DoubleToString(g_peakEquity, 2));
   FileWrite(h, "since", IntegerToString((long)g_peakSince));
   FileWrite(h, "balops", DoubleToString(g_balOps, 2));
   FileWrite(h, "ancb", DoubleToString(g_ancBal, 2));
   FileWrite(h, "halt", g_halted ? "1" : "0");
   FileWrite(h, "rst", GlobalVariableCheck(RstKey()) ? "1" : "0");
   FileClose(h);
   if(!FileMove(tmp, FILE_COMMON, StateFileName(), FILE_COMMON | FILE_REWRITE))
     {
      if(!warned)
         PrintFormat("IABot_Scalper: fichier d'etat non remplace (erreur %d)", GetLastError());
      warned = true;
      return;
     }
   warned = false;
  }

// relit la copie de l'etat ; false si absente ou incomplete (ancb et rst sont facultatifs : fichier d'une version
// precedente)
bool LoadStateFile(double &peak, datetime &since, double &balops, double &ancb, bool &hasAnc, bool &halt, bool &rst)
  {
   rst = false;
   hasAnc = false;
   if(!FileIsExist(StateFileName(), FILE_COMMON))
      return false;
   int h = FileOpen(StateFileName(), FILE_READ | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ, ',');
   if(h == INVALID_HANDLE)
      return false;
   int got = 0;
   while(!FileIsEnding(h))
     {
      string key = FileReadString(h);
      string val = FileReadString(h);
      if(key == "peak")
        {
         peak = StringToDouble(val);
         got++;
        }
      else if(key == "since")
        {
         since = (datetime)StringToInteger(val);
         got++;
        }
      else if(key == "balops")
        {
         balops = StringToDouble(val);
         got++;
        }
      else if(key == "ancb")
        {
         ancb = StringToDouble(val);
         hasAnc = true;
        }
      else if(key == "halt")
        {
         halt = (val == "1");
         got++;
        }
      else if(key == "rst")
         rst = (val == "1");
     }
   FileClose(h);
   return (got == 4 && peak >= 0.0);
  }

// variables globales ecrites sur disque tout de suite (sinon seulement a l'arret normal du terminal), et copie
// dans le fichier d'etat
void SaveState()
  {
   if(g_isTester)
      return;
   GlobalVariableSet(Key("peak"), g_peakEquity);
   GlobalVariableSet(Key("since"), (double)g_peakSince);
   GlobalVariableSet(Key("balops"), g_balOps);
   GlobalVariableSet(Key("ancb"), g_ancBal);
   if(g_halted)
      GlobalVariableSet(Key("halt"), (double)TimeCurrent());
   // marque du rearmement deja fait, rafraichie tant que InpResetHalt reste a true (expiration de 4 semaines)
   if(InpResetHalt && GlobalVariableCheck(RstKey()))
      GlobalVariableSet(RstKey(), (double)TimeCurrent());
   GlobalVariablesFlush();
   SaveStateFile();
  }

int SymDigits()
  {
   return (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
  }

double TickSize()
  {
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0.0)
      ts = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   return ts;
  }

double NormPrice(const double p)
  {
   double ts = TickSize();
   if(ts <= 0.0)
      return NormalizeDouble(p, SymDigits());
   return NormalizeDouble(MathRound(p / ts) * ts, SymDigits());
  }

int VolumeDigits()
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   int d = 0;
   double s = step;
   while(d < 8 && s > 0.0 && MathAbs(s - MathRound(s)) > 1e-8)
     {
      s *= 10.0;
      d++;
     }
   return d;
  }

double NormalizeVolume(const double v)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0)
      step = 0.01;
   double lots = MathFloor(v / step + 1e-7) * step;
   return NormalizeDouble(lots, VolumeDigits());
  }

//+------------------------------------------------------------------+
//| Heure : serveur -> UTC -> heure locale des places                 |
//+------------------------------------------------------------------+
// jour du mois du n-ieme dimanche (n >= 1)
int NthSunday(const int year, const int month, const int n)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = year;
   d.mon = month;
   d.day = 1;
   MqlDateTime f;
   TimeToStruct(StructToTime(d), f);
   return 1 + (7 - f.day_of_week) % 7 + 7 * (n - 1);
  }

// jour du mois du dernier dimanche
int LastSunday(const int year, const int month)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = (month == 12) ? year + 1 : year;
   d.mon = (month == 12) ? 1 : month + 1;
   d.day = 1;
   MqlDateTime l;
   TimeToStruct(StructToTime(d) - 86400, l);
   return l.day - l.day_of_week;
  }

datetime MakeUtc(const int year, const int month, const int day, const int hour)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = year;
   d.mon = month;
   d.day = day;
   d.hour = hour;
   return StructToTime(d);
  }

// heure d'ete US : depuis 2007, du 2e dimanche de mars 2:00 locale (7:00 UTC) au 1er dimanche de novembre
// 2:00 locale (6:00 UTC) ; avant 2007, du 1er dimanche d'avril au dernier dimanche d'octobre
bool UsDstUtc(const datetime utc)
  {
   MqlDateTime s;
   TimeToStruct(utc, s);
   datetime a = 0;
   datetime b = 0;
   if(s.year >= 2007)
     {
      a = MakeUtc(s.year, 3, NthSunday(s.year, 3, 2), 7);
      b = MakeUtc(s.year, 11, NthSunday(s.year, 11, 1), 6);
     }
   else
     {
      a = MakeUtc(s.year, 4, NthSunday(s.year, 4, 1), 7);
      b = MakeUtc(s.year, 10, LastSunday(s.year, 10), 6);
     }
   return (utc >= a && utc < b);
  }

// heure d'ete UE : du dernier dimanche de mars 1:00 UTC au dernier dimanche d'octobre 1:00 UTC
bool EuDstUtc(const datetime utc)
  {
   MqlDateTime s;
   TimeToStruct(utc, s);
   datetime a = MakeUtc(s.year, 3, LastSunday(s.year, 3), 1);
   datetime b = MakeUtc(s.year, 10, LastSunday(s.year, 10), 1);
   return (utc >= a && utc < b);
  }

int ServerOffsetSec(const datetime utc)
  {
   int off = InpServerUtcWinter * 3600;
   if(InpServerDst == DST_US && UsDstUtc(utc))
      off += 3600;
   if(InpServerDst == DST_EU && EuDstUtc(utc))
      off += 3600;
   return off;
  }

// conversion serveur -> UTC (deux passes pour les heures proches du changement d'heure)
datetime ServerToUtc(const datetime server)
  {
   datetime guess = server - InpServerUtcWinter * 3600;
   return server - ServerOffsetSec(guess);
  }

datetime UtcToServer(const datetime utc)
  {
   return utc + ServerOffsetSec(utc);
  }

int ZoneOffsetSec(const int zone, const datetime utc)
  {
   if(zone == ZONE_NEW_YORK)
      return -5 * 3600 + (UsDstUtc(utc) ? 3600 : 0);
   if(zone == ZONE_LONDON)
      return (EuDstUtc(utc) ? 3600 : 0);
   if(zone == ZONE_FRANKFURT)
      return 3600 + (EuDstUtc(utc) ? 3600 : 0);
   if(zone == ZONE_TOKYO)
      return 9 * 3600;
   return ServerOffsetSec(utc);
  }

datetime UtcToZone(const int zone, const datetime utc)
  {
   return utc + ZoneOffsetSec(zone, utc);
  }

int MinuteOfDay(const datetime t)
  {
   return (int)((t % 86400) / 60);
  }

datetime DayStart(const datetime t)
  {
   return t - (t % 86400);
  }

int DayOfWeek(const datetime t)
  {
   MqlDateTime s;
   TimeToStruct(t, s);
   return s.day_of_week;
  }

// instant UTC correspondant a la minute `minute` du jour local qui contient localRef
datetime ZoneMinuteToUtc(const int zone, const datetime localRef, const int minute)
  {
   datetime local = DayStart(localRef) + minute * 60;
   datetime utc = local - ZoneOffsetSec(zone, local - 5 * 3600);
   // correction si le decalage differe a l'instant vise (changement d'heure)
   int off = ZoneOffsetSec(zone, utc);
   return local - off;
  }

int HHMMToMinute(const int hhmm)
  {
   int h = hhmm / 100;
   int m = hhmm % 100;
   if(h < 0 || h > 23 || m < 0 || m > 59)
      return -1;
   return h * 60 + m;
  }

//+------------------------------------------------------------------+
//| Journal des decisions (CSV, dossier commun)                       |
//+------------------------------------------------------------------+
// quiet : nouvel essai du minuteur (echec non reaffiche)
void LogOpen(const bool quiet)
  {
   if(!InpLogDecisions || MQLInfoInteger(MQL_OPTIMIZATION) || g_logHandle != INVALID_HANDLE)
      return;
   string name = FileBase() + "_log.csv";
   // testeur : journal neuf a chaque passe. Reel : ajout en fin de fichier (FILE_READ|FILE_WRITE ouvre au debut
   // sans tronquer : sans FileSeek, un redemarrage ecraserait le debut du journal)
   int flags = FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ;
   if(!g_isTester)
      flags |= FILE_READ;
   g_logHandle = FileOpen(name, flags, ',');
   if(g_logHandle == INVALID_HANDLE)
     {
      if(!quiet)
         PrintFormat("IABot_Scalper: journal CSV impossible (erreur %d ; fichier ouvert ailleurs ?), nouvel essai chaque minute",
                     GetLastError());
      return;
     }
   if(!FileSeek(g_logHandle, 0, SEEK_END))
     {
      if(!quiet)
         PrintFormat("IABot_Scalper: journal CSV, positionnement en fin de fichier impossible (erreur %d)", GetLastError());
      FileClose(g_logHandle);
      g_logHandle = INVALID_HANDLE;
      return;
     }
   if(FileSize(g_logHandle) == 0)
      FileWrite(g_logHandle, "server_time", "utc_time", "event", "module", "detail");
  }

void LogDecision(const string event, const int module, const string detail)
  {
   string d = detail;
   StringReplace(d, ",", ";");   // le detail reste une seule colonne du CSV
   // erreurs, anomalies et alertes aussi dans l'onglet Experts (journal CSV coupe, desactive ou tenu par une autre
   // instance)
   if(event == "ERREUR_ORDRE" || event == "ANOMALIE" || event == "ATTENTION")
      PrintFormat("IABot_Scalper: %s%s : %s", event, (module >= 0 ? StringFormat(" module %d", module + 1) : ""), d);
   if(g_logHandle == INVALID_HANDLE)
      return;
   // reel : heure du serveur meme sans cotation (week-end), TimeCurrent restant sur la derniere cote
   datetime now = TimeCurrent();
   if(!g_isTester)
     {
      datetime srv = TimeTradeServer();
      if(srv > now + 120)
         now = srv;
     }
   FileWrite(g_logHandle, TimeToString(now, TIME_DATE | TIME_SECONDS),
             TimeToString(ServerToUtc(now), TIME_DATE | TIME_SECONDS), event, IntegerToString(module), d);
   FileFlush(g_logHandle);
  }

// notification push : MT5 refuse un message de plus de 255 caracteres (tronque ici ; texte complet dans l'onglet
// Experts quand il passe par Notify) ; un echec d'envoi est signale
void Push(const string msg)
  {
   if(!InpNotify || g_isTester)
      return;
   string m = msg;
   if(StringLen(m) > 255)
      m = StringSubstr(m, 0, 252) + "...";
   if(!SendNotification(m))
      PrintFormat("IABot_Scalper: notification non envoyee (erreur %d) : verifier le MetaQuotes ID (Outils > Options > Notifications)",
                  GetLastError());
  }

void Notify(const string msg)
  {
   Print(msg);
   Push(msg);
  }

// premiere notification d'un motif pour une position : true une seule fois par (position, motif) parmi les
// NOTICE_SLOTS dernieres cles (motifs : 1 stop absent, 2 cloture impossible, 3 position sans module)
bool FirstNotice(const ulong ticket, const int cat)
  {
   ulong key = ticket * 4 + (ulong)cat;
   for(int i = 0; i < NOTICE_SLOTS; i++)
     {
      if(g_noticeKey[i] == key)
         return false;
     }
   g_noticeKey[g_noticePos] = key;
   g_noticePos = (g_noticePos + 1) % NOTICE_SLOTS;
   return true;
  }

//+------------------------------------------------------------------+
//| Positions de l'EA                                                 |
//+------------------------------------------------------------------+
bool IsMyPosition(const ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
      return false;
   return (PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol);
  }

int CountMyPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && IsMyPosition(tk))
         n++;
     }
   return n;
  }

// module d'une position, lu dans son commentaire "<InpComment>|M<k>" (derniere occurrence de "|M")
int ModuleOfComment(const string comment)
  {
   int p = StringFind(comment, "|M");
   if(p < 0)
      return -1;
   int q = StringFind(comment, "|M", p + 1);
   while(q >= 0)
     {
      p = q;
      q = StringFind(comment, "|M", p + 1);
     }
   if(p + 3 != StringLen(comment))
      return -1;
   int k = (int)StringToInteger(StringSubstr(comment, p + 2, 1)) - 1;
   if(k < 0 || k >= MAX_MODULES)
      return -1;
   return k;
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

bool PriceRetryable(const uint rc)
  {
   return (rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED || rc == TRADE_RETCODE_PRICE_OFF);
  }

bool LinkRetryable(const uint rc)
  {
   return (rc == TRADE_RETCODE_TIMEOUT || rc == TRADE_RETCODE_CONNECTION || rc == TRADE_RETCODE_TOO_MANY_REQUESTS ||
           rc == TRADE_RETCODE_LOCKED);
  }

// position deja ouverte par ce module depuis `since` (apres un timeout, l'ordre a peut-etre ete execute)
ulong FindModulePosition(const int module, const datetime since)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !IsMyPosition(tk))
         continue;
      if(ModuleOfComment(PositionGetString(POSITION_COMMENT)) != module)
         continue;
      if((datetime)PositionGetInteger(POSITION_TIME) >= since)
         return tk;
     }
   return 0;
  }

bool SendWithRetry(MqlTradeRequest &req, MqlTradeResult &res, const string what, const int module)
  {
   datetime started = TimeCurrent() - 5;
   for(int attempt = 0; attempt < 4; attempt++)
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
      if(PriceRetryable(rc))
        {
         if(!g_isTester)
            Sleep(300);
         continue;
        }
      if(LinkRetryable(rc))
        {
         if(!g_isTester)
            Sleep(1000 * (attempt + 1));
         // jamais de renvoi aveugle d'une ouverture : verifier d'abord si la position existe
         if(req.action == TRADE_ACTION_DEAL && req.position == 0 && module >= 0)
           {
            ulong tk = FindModulePosition(module, started);
            if(tk > 0)
              {
               res.retcode = TRADE_RETCODE_DONE;
               return true;
              }
           }
         if(req.action == TRADE_ACTION_DEAL && req.position > 0 && !PositionSelectByTicket(req.position))
            return true;   // la position a deja ete fermee
         continue;
        }
      int err = GetLastError();
      LogDecision("ERREUR_ORDRE", module, StringFormat("echec %s (envoye=%s) retcode=%u (%s) erreur=%d", what, (sent ? "oui" : "non"),
                  rc, res.comment, err));
      return false;
     }
   LogDecision("ERREUR_ORDRE", module, StringFormat("echec %s retcode=%u (tentatives epuisees)", what, res.retcode));
   return false;
  }

// prix d'execution confirme d'un ordre au marche (0 si inconnu) ; HistoryDealSelect remplace la selection
// d'historique : toute boucle sur l'historique commence donc par son propre HistorySelect
double DealPrice(const MqlTradeResult &res)
  {
   if(res.deal > 0 && HistoryDealSelect(res.deal))
     {
      double p = HistoryDealGetDouble(res.deal, DEAL_PRICE);
      if(p > 0.0)
         return p;
     }
   return res.price;
  }

// prix, stop et motif de la derniere sortie d'une position (journal) ; false si introuvable
bool LastExitDeal(const ulong positionId, double &price, double &sl, long &reason)
  {
   price = 0.0;
   sl = 0.0;
   reason = -1;
   if(!HistorySelectByPosition((long)positionId))
      return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d == 0 || HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_OUT)
         continue;
      price = HistoryDealGetDouble(d, DEAL_PRICE);
      sl = HistoryDealGetDouble(d, DEAL_SL);
      reason = HistoryDealGetInteger(d, DEAL_REASON);
      return true;
     }
   return false;
  }

string DealReasonText(const long reason)
  {
   if(reason == DEAL_REASON_EXPERT)
      return "EA";
   if(reason == DEAL_REASON_SL)
      return "SL";
   if(reason == DEAL_REASON_TP)
      return "TP";
   if(reason == DEAL_REASON_SO)
      return "SO";
   return "AUTRE";
  }

//+------------------------------------------------------------------+
//| Volume par le risque                                              |
//+------------------------------------------------------------------+
// commission aller-retour d'un lot : fixe + proportionnelle au notionnel (converti en devise du compte)
double CommissionPerLot(const double price)
  {
   double c = MathMax(InpCommissionPerLot, 0.0);
   if(InpCommissionPer100k > 0.0)
     {
      double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
      double ts = TickSize();
      if(tv > 0.0 && ts > 0.0 && price > 0.0)
         c += InpCommissionPer100k * price * (tv / ts) / 100000.0;   // price x tv/ts = notionnel d'un lot
     }
   return c;
  }

double LossPerLot(const ENUM_ORDER_TYPE type, const double price, const double sl)
  {
   double profit = 0.0;
   double loss = 0.0;
   if(OrderCalcProfit(type, _Symbol, 1.0, price, sl, profit) && profit < 0.0)
      loss = -profit;
   else
     {
      double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
      if(tv <= 0.0)
         tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
      double ts = TickSize();
      if(tv > 0.0 && ts > 0.0)
         loss = MathAbs(price - sl) / ts * tv;
     }
   if(loss <= 0.0)
      return 0.0;
   return loss + CommissionPerLot(price);
  }

double CalcLots(const ENUM_ORDER_TYPE type, const double price, const double sl, string &why)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(vmin <= 0.0 || vmax <= 0.0)
     {
      why = "volumes du symbole indisponibles";
      return 0.0;
     }
   if(step <= 0.0)
      step = vmin;
   double lossPerLot = LossPerLot(type, price, sl);
   if(lossPerLot <= 0.0)
     {
      why = "perte au stop impossible a evaluer";
      return 0.0;
     }
   double capital = MathMin(AccountInfoDouble(ACCOUNT_EQUITY), AccountInfoDouble(ACCOUNT_BALANCE));
   if(capital <= 0.0)
     {
      why = "capital nul";
      return 0.0;
     }
   double lots = capital * InpRiskPct / 100.0 / lossPerLot;
   lots = MathMin(lots, InpMaxLot);
   lots = MathMin(lots, vmax);
   double vlimit = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_LIMIT);
   if(vlimit > 0.0)
      lots = MathMin(lots, vlimit);
   lots = MathFloor(lots / step + 1e-7) * step;
   if(lots < vmin - 1e-9)
     {
      double riskAtMin = vmin * lossPerLot / capital * 100.0;
      if(riskAtMin <= InpMinLotMaxRiskPct)
         lots = vmin;
      else
        {
         why = StringFormat("lot min = risque %.2f%% > %.2f%% : capital trop faible pour ce stop", riskAtMin,
                            InpMinLotMaxRiskPct);
         return 0.0;
        }
     }
   double margin = 0.0;
   if(OrderCalcMargin(type, _Symbol, lots, price, margin) && margin > 0.0)
     {
      double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.8;
      if(margin > freeMargin)
        {
         lots = MathFloor(lots * (freeMargin / margin) / step + 1e-7) * step;
         if(lots < vmin - 1e-9)
           {
            why = "marge libre insuffisante";
            return 0.0;
           }
        }
     }
   return NormalizeVolume(lots);
  }

//+------------------------------------------------------------------+
//| Ouverture / fermeture                                             |
//+------------------------------------------------------------------+
bool StopsDistanceOk(const ENUM_ORDER_TYPE type, const double price, const double sl)
  {
   double minDist = (double)(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(sl <= 0.0)
      return false;
   if(type == ORDER_TYPE_BUY)
      return (sl < price - minDist);
   return (sl > price + minDist);
  }

// position ouverte par un ordre au marche : par le deal (identifiant de position), puis par le ticket de l'ordre,
// puis par le commentaire ; 0 si introuvable (la reprise des positions non suivies la rattachera ensuite)
ulong PositionFromResult(const MqlTradeResult &res, const int module, const datetime since)
  {
   long pid = 0;
   if(res.deal > 0 && HistoryDealSelect(res.deal))
      pid = HistoryDealGetInteger(res.deal, DEAL_POSITION_ID);
   if(pid <= 0 && res.order > 0)
      pid = (long)res.order;
   if(pid > 0)
     {
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong tk = PositionGetTicket(i);
         if(tk > 0 && IsMyPosition(tk) && PositionGetInteger(POSITION_IDENTIFIER) == pid)
            return tk;
        }
     }
   return FindModulePosition(module, since);
  }

// stop obligatoire : si la position n'a pas de stop (courtier qui ignore le stop de l'ordre), le poser par une
// modification ; rend true si la position a un stop
bool EnsureStop(const ulong ticket, const double sl, const int module)
  {
   if(sl <= 0.0 || !IsMyPosition(ticket))
      return false;
   if(PositionGetDouble(POSITION_SL) > 0.0)
      return true;
   MqlTradeRequest req;
   MqlTradeResult res;
   ZeroMemory(req);
   ZeroMemory(res);
   req.action = TRADE_ACTION_SLTP;
   req.position = ticket;
   req.symbol = _Symbol;
   req.sl = sl;
   req.tp = PositionGetDouble(POSITION_TP);
   req.magic = (ulong)InpMagic;
   if(SendWithRetry(req, res, "pose du stop", module))
     {
      LogDecision("STOP", module, "stop pose par modification : " + DoubleToString(sl, SymDigits()));
      return true;
     }
   if(FirstNotice(ticket, 1))
      Notify(StringFormat("IABot_Scalper %s : STOP ABSENT sur la position #%I64u (pose refusee), nouvel essai a chaque minute",
                          _Symbol, ticket));
   return false;
  }

ulong OpenModule(const int module, const int dir, const double stopDist, double &slSent)
  {
   slSent = 0.0;
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk) || tk.bid <= 0.0 || tk.ask <= 0.0)
      return 0;
   ENUM_ORDER_TYPE type = (dir > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double price = (dir > 0) ? tk.ask : tk.bid;
   double sl = NormPrice((dir > 0) ? price - stopDist : price + stopDist);
   if(!StopsDistanceOk(type, (dir > 0) ? tk.bid : tk.ask, sl))
     {
      LogDecision("REFUS", module, "stop trop proche du prix (stops level)");
      return 0;
     }
   string why = "";
   double lots = CalcLots(type, price, sl, why);
   if(lots <= 0.0)
     {
      LogDecision("REFUS", module, "volume : " + why);
      return 0;
     }
   MqlTradeRequest req;
   MqlTradeResult res;
   ZeroMemory(req);
   ZeroMemory(res);
   req.action = TRADE_ACTION_DEAL;
   req.symbol = _Symbol;
   req.volume = lots;
   req.type = type;
   req.price = price;
   req.sl = sl;
   req.tp = 0.0;
   req.deviation = (ulong)MathMax(InpDeviationPoints, 0);
   req.magic = (ulong)InpMagic;
   req.type_filling = g_filling;
   req.type_time = ORDER_TIME_GTC;
   req.comment = StringFormat("%s|M%d", InpComment, module + 1);
   datetime before = TimeCurrent() - 5;
   if(!SendWithRetry(req, res, StringFormat("ouverture module %d", module + 1), module))
      return 0;
   slSent = sl;
   double fill = DealPrice(res);
   ulong tk2 = PositionFromResult(res, module, before);
   // cotes au moment de la decision et prix execute : outils/surveillance.py en deduit le cout reel
   LogDecision("ENTREE", module, StringFormat("sens=%s lots=%s bid=%s ask=%s prix_execute=%s stop=%s risque_pct=%.2f",
               (dir > 0 ? "ACHAT" : "VENTE"), DoubleToString(lots, VolumeDigits()), DoubleToString(tk.bid, SymDigits()),
               DoubleToString(tk.ask, SymDigits()), DoubleToString(fill, SymDigits()), DoubleToString(sl, SymDigits()),
               InpRiskPct));
   if(tk2 == 0)
     {
      LogDecision("ANOMALIE", module, StringFormat("position introuvable apres l'ouverture (retcode=%u ordre=%I64u deal=%I64u) : reprise a la barre suivante",
                  res.retcode, res.order, res.deal));
      Notify(StringFormat("IABot_Scalper %s : position du module %d introuvable apres l'ouverture (retcode %u), reprise a la barre suivante",
                          _Symbol, module + 1, res.retcode));
     }
   else
      EnsureStop(tk2, sl, module);
   return tk2;
  }

// age d'une position en secondes
long PositionAgeSec(const ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
      return -1;
   return (long)(TimeCurrent() - (datetime)PositionGetInteger(POSITION_TIME));
  }

// module d'une position : celui qui la suit, sinon celui de son commentaire
int ModuleOfTicket(const ulong ticket)
  {
   for(int k = 0; k < MAX_MODULES; k++)
     {
      if(g_st[k].ticket == ticket)
         return k;
     }
   if(!PositionSelectByTicket(ticket))
      return -1;
   return ModuleOfComment(PositionGetString(POSITION_COMMENT));
  }

// fermeture volontaire : refusee avant InpMinHoldSec sauf urgence ; rend true seulement si la position est
// entierement fermee (une execution partielle ou un ordre seulement place garde la position suivie)
bool CloseTicket(const ulong ticket, const string reason, const bool emergency)
  {
   if(!IsMyPosition(ticket))
      return false;
   long age = PositionAgeSec(ticket);
   if(!emergency && age >= 0 && age < InpMinHoldSec)
      return false;
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return false;
   int module = ModuleOfTicket(ticket);
   if(!PositionSelectByTicket(ticket))
      return false;
   ENUM_POSITION_TYPE ptype = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
   MqlTradeRequest req;
   MqlTradeResult res;
   ZeroMemory(req);
   ZeroMemory(res);
   req.action = TRADE_ACTION_DEAL;
   req.position = ticket;
   req.symbol = _Symbol;
   req.volume = PositionGetDouble(POSITION_VOLUME);
   req.type = (ptype == POSITION_TYPE_BUY) ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   req.price = (ptype == POSITION_TYPE_BUY) ? tk.bid : tk.ask;
   req.deviation = (ulong)MathMax(InpDeviationPoints, 0);
   req.magic = (ulong)InpMagic;
   req.type_filling = g_filling;
   req.type_time = ORDER_TIME_GTC;
   req.comment = InpComment;
   if(!SendWithRetry(req, res, "cloture (" + reason + ")", module))
      return false;
   g_exportPending = true;
   string quotes = StringFormat("sens=%s bid=%s ask=%s prix_execute=%s", (req.type == ORDER_TYPE_BUY ? "ACHAT" : "VENTE"),
                                DoubleToString(tk.bid, SymDigits()), DoubleToString(tk.ask, SymDigits()),
                                DoubleToString(DealPrice(res), SymDigits()));
   bool gone = !PositionSelectByTicket(ticket);
   bool full = gone || (res.retcode == TRADE_RETCODE_DONE && (res.volume <= 0.0 || res.volume >= req.volume - 1e-8));
   if(full)
     {
      LogDecision("SORTIE", module, reason + " " + quotes);
      return true;
     }
   if(res.retcode == TRADE_RETCODE_PLACED)
      LogDecision("SORTIE_EN_ATTENTE", module, reason + " : ordre de cloture place, position verifiee a la barre suivante");
   else
      LogDecision("SORTIE_PARTIELLE", module, StringFormat("%s volume_execute=%s sur %s ; reste ferme a la barre suivante %s",
                  reason, DoubleToString(res.volume, VolumeDigits()), DoubleToString(req.volume, VolumeDigits()), quotes));
   return false;
  }

void CloseAllMine(const string reason, const bool emergency)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && IsMyPosition(tk) && CloseTicket(tk, reason, emergency))
        {
         for(int k = 0; k < MAX_MODULES; k++)
           {
            if(g_st[k].ticket == tk)
               ClearModule(k);
           }
        }
     }
  }

// echec de cloture (Algo Trading coupe, marche ferme, rejet) : une notification par position. Cloture ordinaire :
// seulement a partir de l'age minimal (avant, CloseTicket la refuse). Sortie d'urgence (emergency) : tout de suite,
// la position n'a pas de stop chez le courtier
void NotifyCloseFailure(const ulong ticket, const string what, const bool emergency = false)
  {
   if(!IsMyPosition(ticket) || (!emergency && PositionAgeSec(ticket) < InpMinHoldSec) || !FirstNotice(ticket, 2))
      return;
   bool noStop = (PositionGetDouble(POSITION_SL) <= 0.0);
   Notify(StringFormat("IABot_Scalper %s : cloture impossible de la position #%I64u (%s) ; %s, nouvel essai a chaque minute",
                       _Symbol, ticket, what, (noStop ? "AUCUN STOP chez le courtier : la fermer a la main" : "seul son stop la protege")));
  }

// positions de l'EA sans stop chez le courtier (messages : "seul le stop les protege" serait faux)
int CountMyPositionsNoStop()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && IsMyPosition(tk) && PositionGetDouble(POSITION_SL) <= 0.0)
         n++;
     }
   return n;
  }

//+------------------------------------------------------------------+
//| Garde-fous : drawdown depuis le pic, perte du jour, nb de trades  |
//+------------------------------------------------------------------+
// arret definitif : plus aucune entree ; les positions de l'EA sont fermees des qu'elles ont la duree minimale
// (leur stop les protege entre-temps), avec un nouvel essai a chaque barre et chaque minute jusqu'a fermeture
void Halt(const string reason)
  {
   g_halted = true;
   SaveState();
   LogDecision("ARRET", -1, reason);
   CloseAllMine("arret de securite : " + reason, false);
   int left = CountMyPositions();
   g_lastHaltNotify = TimeCurrent();
   // message court : 255 caracteres au plus pour une notification push
   Notify(StringFormat("IABot_Scalper %s ARRET DE SECURITE : %s ; rearmement : InpResetHalt=true puis false%s%s", _Symbol, reason,
                       (left > 0 ? StringFormat(" ; %d position(s) ouverte(s), fermeture des 5 min 30 de detention", left) : ""),
                       (InpResetHalt ? " (InpResetHalt deja a true : le remettre a false, puis a true)" : "")));
  }

// pendant l'arret : nouvel essai de fermeture ; notification toutes les heures tant qu'une position reste ouverte
void HaltCloseRetry()
  {
   if(!g_halted || CountMyPositions() == 0)
      return;
   CloseAllMine("arret de securite (nouvel essai)", false);
   int left = CountMyPositions();
   if(left > 0 && TimeCurrent() - g_lastHaltNotify >= 3600)
     {
      g_lastHaltNotify = TimeCurrent();
      int noStop = CountMyPositionsNoStop();
      Notify(StringFormat("IABot_Scalper %s ARRETE : %d position(s) encore ouverte(s) malgre l'arret ; %s",
                          _Symbol, left, (noStop > 0 ? StringFormat("%d SANS STOP chez le courtier : poser un stop a la main ou la fermer (apres 5 min 30 de detention)", noStop)
                                                     : "seul le stop protege")));
     }
  }

// debut du jour de trading = minuit serveur
datetime ServerDayStart()
  {
   return DayStart(TimeCurrent());
  }

// resultat realise du jour (deals de l'EA) et nombre d'entrees du jour
double TodayClosedPnL(int &entries)
  {
   entries = 0;
   double pnl = 0.0;
   datetime from = ServerDayStart();
   if(!HistorySelect(from, HISTORY_END))
      return 0.0;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0)
         continue;
      if(HistoryDealGetInteger(tk, DEAL_MAGIC) != InpMagic || HistoryDealGetString(tk, DEAL_SYMBOL) != _Symbol)
         continue;
      long entry = HistoryDealGetInteger(tk, DEAL_ENTRY);
      if(entry == DEAL_ENTRY_IN)
         entries++;
      pnl += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) +
             HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
     }
   return pnl;
  }

double FloatingPnL()
  {
   double f = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && IsMyPosition(tk))
         f += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   return f;
  }

// operation de solde, ni gain ni perte de trading : depot, retrait, credit, bonus. Une correction (sens non defini)
// reste comptee dans le resultat : au pire un faux arret rare, rearmable, plutot qu'une vraie perte effacee
bool IsBalanceOp(const long type)
  {
   return (type == DEAL_TYPE_BALANCE || type == DEAL_TYPE_CREDIT || type == DEAL_TYPE_BONUS);
  }

// depots, retraits, credits et bonus (deals de solde du compte) depuis `since` ; false si l'historique est indisponible
bool BalanceOpsSince(const datetime since, double &sum)
  {
   sum = 0.0;
   // fin lointaine : TimeCurrent reste sur la derniere cote (week-end), un depot du dimanche resterait invisible
   if(!HistorySelect(since, HISTORY_END))
      return false;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0)
         continue;
      if(IsBalanceOp(HistoryDealGetInteger(tk, DEAL_TYPE)))
         sum += HistoryDealGetDouble(tk, DEAL_PROFIT);
     }
   return true;
  }

// observation d'un ecart solde - historique, enregistree dans les variables globales ("gapt" : debut, heure GMT ;
// "gapv" : ecart ; "gapn" : deja signale) : un redemarrage, un changement de parametre ou un relais reprend l'attente
// au lieu de la recommencer
void SaveGapWatch()
  {
   if(g_isTester)
      return;
   GlobalVariableSet(Key("gapt"), (double)g_histGapSince);
   GlobalVariableSet(Key("gapv"), g_histGapLast);
  }

void ClearGapWatch()
  {
   g_histGapLast = 0.0;
   g_histGapSince = 0;
   g_histGapNotified = false;
   if(!g_isTester && GlobalVariableCheck(Key("gapt")))
     {
      GlobalVariableDel(Key("gapt"));
      GlobalVariableDel(Key("gapv"));
      GlobalVariableDel(Key("gapn"));
     }
  }

// observation reprise (etat relu)
void LoadGapWatch()
  {
   if(g_isTester || !GlobalVariableCheck(Key("gapt")) || !GlobalVariableCheck(Key("gapv")))
      return;
   g_histGapSince = (datetime)GlobalVariableGet(Key("gapt"));
   g_histGapLast = GlobalVariableGet(Key("gapv"));
   g_histGapNotified = GlobalVariableCheck(Key("gapn"));
  }

// nouvelle reference : solde (credit compris) lu maintenant et premiere seconde qui suit ; les deals dates d'avant
// (historique archive, operation encore en transit) y sont deja et ne comptent plus. Les depots et retraits reportes
// sur le pic repartent de zero
void SetAnchor()
  {
   datetime t = TimeTradeServer();
   // un deal date apres l'heure du terminal (horloge en retard) est deja dans le solde : la reference le suit
   if(HistorySelect(t, HISTORY_END))
      for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
        {
         ulong tk = HistoryDealGetTicket(i);
         if(tk > 0 && (datetime)HistoryDealGetInteger(tk, DEAL_TIME) > t)
            t = (datetime)HistoryDealGetInteger(tk, DEAL_TIME);
        }
   g_peakSince = t + 1;
   g_ancBal = AccountInfoDouble(ACCOUNT_BALANCE) + AccountInfoDouble(ACCOUNT_CREDIT);
   g_balOps = 0.0;
   g_histGap = 0.0;
   ClearGapWatch();
  }

// pic decale dans la meme proportion que l'equity pour un depot ou un retrait de `delta` deja dans l'equity
void ShiftPeak(const double delta)
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > 0.0 && eq - delta > 0.0 && g_peakEquity > 0.0)
      g_peakEquity = g_peakEquity * eq / (eq - delta);
   else
      g_peakEquity = MathMax(g_peakEquity + delta, 0.0);
  }

// reel : le solde (credit compris) est-il explique par l'historique ? Reference enregistree : g_ancBal, solde au
// moment ou elle a ete prise, et g_peakSince, premiere seconde qui suit. Solde explique = reference + deals dates de
// g_peakSince ou apres. Les deals plus anciens ne comptent pas : ils sont deja dans la reference, meme s'ils arrivent
// dans l'historique apres coup (historique archive, operation encore en transit quand la reference a ete prise).
// Un ecart signale un depot, un retrait ou une cloture deja dans le solde mais pas encore dans l'historique (ou
// l'inverse) : pic et drawdown attendent (sinon depot compte deux fois, faux arret sur un retrait), notification
// apres 10 min. Un ecart inexplique pendant 24 h est traite comme un depot ou un retrait (pic decale), puis une
// nouvelle reference est prise
bool HistorySettled()
  {
   g_histGap = 0.0;
   if(g_isTester)
      return true;
   if(g_peakSince <= 0)
      return true;   // reference pas encore chargee (InitPeak la cree)
   // fin lointaine : TimeCurrent reste sur la derniere cote (week-end), un depot du dimanche resterait invisible
   if(!HistorySelect(g_peakSince - 1, HISTORY_END))
      return true;
   double sum = 0.0;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || (datetime)HistoryDealGetInteger(tk, DEAL_TIME) < g_peakSince)
         continue;
      sum += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) +
             HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
     }
   double gap = AccountInfoDouble(ACCOUNT_BALANCE) + AccountInfoDouble(ACCOUNT_CREDIT) - g_ancBal - sum;
   if(MathAbs(gap) < 0.05)
     {
      ClearGapWatch();
      return true;
     }
   g_histGap = gap;
   datetime now = TimeGMT();
   if(g_histGapSince == 0 || MathAbs(gap - g_histGapLast) >= 0.05)
     {
      g_histGapSince = now;
      g_histGapLast = gap;
      SaveGapWatch();
      return false;
     }
   if(now - g_histGapSince < 600)
      return false;
   if(now - g_histGapSince < 86400)
     {
      if(!g_histGapNotified)
        {
         g_histGapNotified = true;
         GlobalVariableSet(Key("gapn"), 1.0);
         string suite = g_halted ? "EA en ARRET DE SECURITE : aucune entree avant le rearmement (InpResetHalt=true puis false)"
                                 : "entrees suspendues jusqu'a ce qu'ils concordent (24 h au plus)";
         // duree reelle : plus de 10 min si l'EA a ete relance pendant l'attente (observation reprise)
         int mins = (int)((now - g_histGapSince) / 60);
         LogDecision("ATTENTION", -1, StringFormat("solde et historique ecartes de %.2f depuis %d min : operation en transit ; %s", gap, mins, suite));
         Notify(StringFormat("IABot_Scalper %s : solde et historique ecartes de %.2f depuis %d min (operation en transit) : %s",
                             _Symbol, gap, mins, suite));
        }
      return false;
     }
   // ecart durable : un deal manque dans l'historique depuis 24 h (le solde ne change pas sans deal) ; traite comme un
   // depot ou un retrait, comme s'il etait arrive, puis nouvelle reference (les deals dates d'avant y sont). Les
   // depots et retraits arrives pendant l'attente (pas encore reportes : solde non explique) sont reportes avec lui
   double ops = 0.0;
   double pending = BalanceOpsSince(g_peakSince, ops) ? ops - g_balOps : 0.0;
   double before = g_peakEquity;
   ShiftPeak(gap + pending);
   LogDecision("ATTENTION", -1, StringFormat("solde et historique ecartes de %.2f depuis %d min (ecart durable) : traite comme un depot/retrait (depots/retraits de l'attente %.2f), pic %.2f -> %.2f, nouvelle reference",
               gap, (int)((now - g_histGapSince) / 60), pending, before, g_peakEquity));
   Notify(StringFormat("IABot_Scalper %s : solde et historique ecartes de %.2f depuis 24 h : traite comme un depot/retrait (depots/retraits de l'attente %.2f, pic %.2f -> %.2f) ; verifier l'onglet Historique",
                       _Symbol, gap, pending, before, g_peakEquity));
   SetAnchor();
   SaveState();
   return true;
  }

// un depot ou un retrait n'est ni un gain ni une perte : le pic est decale dans la meme proportion que l'equity (le
// drawdown en % reste celui d'avant l'operation ; un decalage du meme montant ferait monter le drawdown d'un retrait
// fait en perte). Reel seulement (le testeur n'a pas d'operation de solde) ; appele quand le solde est explique par
// l'historique (HistorySettled) : l'equity contient alors l'operation
void AdjustPeakForBalanceOps()
  {
   if(g_isTester)
      return;
   double ops = 0.0;
   if(!BalanceOpsSince(g_peakSince, ops))
      return;
   double delta = ops - g_balOps;
   if(MathAbs(delta) < 0.005)
      return;
   double before = g_peakEquity;
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   ShiftPeak(delta);
   g_balOps = ops;
   SaveState();
   LogDecision("SOLDE", -1, StringFormat("depot/retrait %.2f : pic %.2f -> %.2f (equity %.2f)", delta, before, g_peakEquity, eq));
  }

// verifie le drawdown max (arret definitif) ; rend false si aucune entree n'est permise (arret, seuil atteint en
// attente de confirmation, solde pas encore explique par l'historique), avec le motif dans g_ddWhy
bool CheckDrawdown()
  {
   g_ddWhy = "";
   if(!HistorySettled())
     {
      g_ddWhy = StringFormat("solde pas encore explique par l'historique (ecart %.2f) : pic et drawdown en attente", g_histGap);
      return false;
     }
   // depots et retraits d'abord, meme a l'arret (le pic suit le compte ; drawdown du bilan quotidien juste)
   AdjustPeakForBalanceOps();
   if(g_halted)
     {
      g_ddWhy = "EA arrete (securite)";
      return false;
     }
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > g_peakEquity)
     {
      g_peakEquity = eq;
      SaveState();
     }
   double dd = (g_peakEquity > 0.0) ? (g_peakEquity - eq) / g_peakEquity * 100.0 : 0.0;
   if(dd < InpMaxDDPct)
     {
      g_ddBreachAt = 0;
      return true;
     }
   g_ddWhy = "drawdown au seuil d'arret (confirmation en cours)";
   // reel : l'arret n'est prononce que si le seuil est encore atteint 30 s plus tard (heure GMT, sans saut d'heure
   // d'ete ; aucune entree entre-temps)
   if(!g_isTester)
     {
      if(g_ddBreachAt == 0)
        {
         g_ddBreachAt = TimeGMT();
         LogDecision("ATTENTION", -1, StringFormat("drawdown %.2f%% >= %.1f%% : arret de securite s'il se confirme", dd, InpMaxDDPct));
         return false;
        }
      if(TimeGMT() - g_ddBreachAt < 30)
         return false;
     }
   Halt(StringFormat("drawdown %.1f%% >= %.1f%%", dd, InpMaxDDPct));
   g_ddWhy = "EA arrete (securite)";
   return false;
  }

// marge avant l'arret de securite : une entree dont le risque la depasse pourrait declencher l'arret (et une
// fermeture) pendant le trade ; rend true si l'entree est permise
bool RoomBeforeHaltOk(string &why)
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double capital = MathMin(eq, AccountInfoDouble(ACCOUNT_BALANCE));
   double risk = capital * InpRiskPct / 100.0;
   double room = eq - (1.0 - InpMaxDDPct / 100.0) * g_peakEquity;
   if(room > risk)
      return true;
   why = StringFormat("marge avant l'arret %.2f <= risque du trade %.2f (drawdown %.2f%%, arret a %.1f%%)", room, risk,
                      g_peakEquity > 0.0 ? (g_peakEquity - eq) / g_peakEquity * 100.0 : 0.0, InpMaxDDPct);
   return false;
  }

// perte du jour et nombre d'entrees : rend true si une nouvelle entree est permise
bool DailyLimitsOk(string &why)
  {
   int entries = 0;
   double closed = TodayClosedPnL(entries);
   double floating = FloatingPnL();
   double dayStart = AccountInfoDouble(ACCOUNT_BALANCE) - closed;
   if(dayStart <= 0.0)
     {
      why = "solde invalide";
      return false;
     }
   double lossPct = -(closed + floating) / dayStart * 100.0;
   if(lossPct >= InpMaxDailyLossPct)
     {
      why = StringFormat("perte du jour %.2f%% >= %.2f%%", lossPct, InpMaxDailyLossPct);
      return false;
     }
   if(entries >= InpMaxTradesPerDay)
     {
      why = StringFormat("%d entrees aujourd'hui (max %d)", entries, InpMaxTradesPerDay);
      return false;
     }
   return true;
  }

//+------------------------------------------------------------------+
//| Filtres                                                           |
//+------------------------------------------------------------------+
bool TradingPermitted(string &why)
  {
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED))
     {
      why = "trading algorithmique desactive";
      return false;
     }
   if(!AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
     {
      why = "compte sans droit de trading automatique";
      return false;
     }
   if(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE) != SYMBOL_TRADE_MODE_FULL)
     {
      why = "symbole non negociable";
      return false;
     }
   return true;
  }

bool SpreadOk(string &why)
  {
   if(InpMaxSpreadPoints <= 0)
      return true;
   long sp = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   if(sp > InpMaxSpreadPoints)
     {
      why = StringFormat("spread %d > %d points", (int)sp, InpMaxSpreadPoints);
      return false;
     }
   return true;
  }

// reel : decalage horaire du serveur conforme a la regle (sinon toutes les heures d'entree seraient decalees d'une
// heure) ; controle a chaque entree (le testeur n'a pas d'horloge independante)
bool ServerClockOk(string &why)
  {
   if(g_isTester)
      return true;
   datetime gmt = TimeGMT();
   int live = (int)MathRound((double)(TimeTradeServer() - gmt) / 3600.0);
   int rule = ServerOffsetSec(gmt) / 3600;
   if(live == rule)
      return true;
   why = StringFormat("horloge du serveur a UTC%+d mais la regle donne UTC%+d : verifier InpServerUtcWinter et InpServerDst ainsi que l'heure du PC",
                      live, rule);
   return false;
  }

bool YearEndBlocked(const datetime utc)
  {
   if(!InpYearEndPause)
      return false;
   MqlDateTime s;
   TimeToStruct(utc, s);
   return ((s.mon == 12 && s.day >= 24) || (s.mon == 1 && s.day <= 2));
  }

// sortie prevue un samedi, un dimanche ou apres le vendredi 23:50 (heure serveur) : la position passerait le week-end
bool ExitAfterWeekClose(const datetime exitUtc)
  {
   datetime srv = UtcToServer(exitUtc);
   int dow = DayOfWeek(srv);
   if(dow == 6 || dow == 0)
      return true;
   return (dow == 5 && MinuteOfDay(srv) > 23 * 60 + 50);
  }

bool RolloverBlocked(const datetime server)
  {
   if(InpRolloverBlockMin <= 0)
      return false;
   int m = MinuteOfDay(server);
   return (m < InpRolloverBlockMin || m >= 1440 - InpRolloverBlockMin);
  }

// --- annonces : en reel via le calendrier MT5 ; dans le testeur via un CSV "AAAA.MM.JJ HH:MM,DEV,importance"
bool CurrencyWatched(const string cur)
  {
   string parts[];
   int n = StringSplit(InpNewsCurrencies, ',', parts);
   for(int i = 0; i < n; i++)
     {
      string p = parts[i];
      StringTrimLeft(p);
      StringTrimRight(p);
      StringToUpper(p);
      if(p == cur)
         return true;
     }
   return false;
  }

void AddNews(const datetime utc)
  {
   if(g_newsCount >= MAX_NEWS)
      return;
   if(g_newsCount >= ArraySize(g_newsUtc))
      ArrayResize(g_newsUtc, g_newsCount + 256);
   g_newsUtc[g_newsCount] = utc;
   g_newsCount++;
  }

void LoadNewsFile()
  {
   g_newsCount = 0;
   int h = FileOpen(InpNewsFile, FILE_READ | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ, ',');
   if(h == INVALID_HANDLE)
     {
      Print("IABot_Scalper: fichier d'annonces absent dans le testeur (", InpNewsFile, ") : filtre news inactif");
      return;
     }
   while(!FileIsEnding(h))
     {
      string t = FileReadString(h);
      if(FileIsLineEnding(h))
         continue;
      string cur = FileReadString(h);
      if(FileIsLineEnding(h))
         continue;
      string imp = FileReadString(h);
      while(!FileIsLineEnding(h) && !FileIsEnding(h))
         FileReadString(h);
      StringToUpper(cur);
      if((int)StringToInteger(imp) < 3 || !CurrencyWatched(cur))
         continue;
      datetime utc = StringToTime(t);
      if(utc > 0)
         AddNews(utc);
     }
   FileClose(h);
   PrintFormat("IABot_Scalper: %d annonces chargees depuis %s", g_newsCount, InpNewsFile);
  }

// calendrier MT5 (reel) : annonces a fort impact des devises surveillees sur 2 jours glissants
void RefreshNewsLive()
  {
   datetime nowSrv = TimeTradeServer();
   if(nowSrv < g_newsLoadedUntil - 6 * 3600)
      return;
   g_newsCount = 0;
   string parts[];
   int n = StringSplit(InpNewsCurrencies, ',', parts);
   for(int i = 0; i < n; i++)
     {
      string cur = parts[i];
      StringTrimLeft(cur);
      StringTrimRight(cur);
      StringToUpper(cur);
      if(cur == "")
         continue;
      MqlCalendarValue vals[];
      if(!CalendarValueHistory(vals, nowSrv - 3600, nowSrv + 2 * 86400, NULL, cur))
         continue;
      for(int j = 0; j < ArraySize(vals); j++)
        {
         MqlCalendarEvent ev;
         if(!CalendarEventById(vals[j].event_id, ev))
            continue;
         if(ev.importance != CALENDAR_IMPORTANCE_HIGH || ev.time_mode != CALENDAR_TIMEMODE_DATETIME)
            continue;
         AddNews(ServerToUtc(vals[j].time));   // les heures du calendrier sont en heure du serveur
        }
     }
   g_newsLoadedUntil = nowSrv + 2 * 86400;
  }

bool NewsBlocked(const datetime utc, string &why)
  {
   if(!InpNewsFilter)
      return false;
   if(!g_isTester)
      RefreshNewsLive();
   for(int i = 0; i < g_newsCount; i++)
     {
      if(utc >= g_newsUtc[i] - InpNewsBeforeMin * 60 && utc <= g_newsUtc[i] + InpNewsAfterMin * 60)
        {
         why = "annonce a fort impact a " + TimeToString(g_newsUtc[i], TIME_DATE | TIME_MINUTES) + " UTC";
         return true;
        }
     }
   return false;
  }

//+------------------------------------------------------------------+
//| Calendrier : jours feries TARGET et decisions de la BCE           |
//+------------------------------------------------------------------+
// date de Paques (calendrier gregorien, algorithme anonyme)
void EasterDate(const int y, int &mon, int &day)
  {
   int ga = y % 19;
   int gb = y / 100;
   int gc = y % 100;
   int gd = gb / 4;
   int ge = gb % 4;
   int gf = (gb + 8) / 25;
   int gg = (gb - gf + 1) / 3;
   int gh = (19 * ga + gb - gd - gg + 15) % 30;
   int gi = gc / 4;
   int gk = gc % 4;
   int gl = (32 + 2 * ge + 2 * gi - gh - gk) % 7;
   int gm = (ga + 11 * gh + 22 * gl) / 451;
   mon = (gh + gl - 7 * gm + 114) / 31;
   day = ((gh + gl - 7 * gm + 114) % 31) + 1;
  }

// jour ferie TARGET (paiements de la zone euro) ; localDay = jour local du fuseau d'entree (Francfort)
bool IsTargetHoliday(const datetime localDay)
  {
   MqlDateTime s;
   TimeToStruct(localDay, s);
   if((s.mon == 5 && s.day == 1) || (s.mon == 12 && (s.day == 25 || s.day == 26)) || (s.mon == 1 && s.day == 1))
      return true;
   int em = 0;
   int ed = 0;
   EasterDate(s.year, em, ed);
   datetime easter = MakeUtc(s.year, em, ed, 0);
   datetime d0 = DayStart(localDay);
   return (d0 == easter - 2 * 86400 || d0 == easter + 86400);
  }

// decisions de politique monetaire de la BCE (source : ecb.europa.eu, consultee le 12/12/2026 ; 17/12/2026 et 2027 :
// calendrier annonce par la BCE). Au-dela : InpEcbExtraDates et, en reel, le calendrier economique MT5.
string EcbBuiltinDates()
  {
   string s = "";
   s += "2005.01.13;2005.02.03;2005.03.03;2005.04.07;2005.05.04;2005.06.02;2005.07.07;2005.08.04;";
   s += "2005.09.01;2005.10.06;2005.11.03;2005.12.01;";
   s += "2006.01.12;2006.02.02;2006.03.02;2006.04.06;2006.05.04;2006.06.08;2006.07.06;2006.08.03;";
   s += "2006.08.31;2006.10.05;2006.11.02;2006.12.07;";
   s += "2007.01.11;2007.02.08;2007.03.08;2007.04.12;2007.05.10;2007.06.06;2007.07.05;2007.08.02;";
   s += "2007.09.06;2007.10.04;2007.11.08;2007.12.06;";
   s += "2008.01.10;2008.02.07;2008.03.06;2008.04.10;2008.05.08;2008.06.05;2008.07.03;2008.08.07;";
   s += "2008.09.04;2008.10.02;2008.10.08;2008.11.06;2008.12.04;";
   s += "2009.01.15;2009.02.05;2009.03.05;2009.04.02;2009.05.07;2009.06.04;2009.07.02;2009.08.06;";
   s += "2009.09.03;2009.10.08;2009.11.05;2009.12.03;";
   s += "2010.01.14;2010.02.04;2010.03.04;2010.04.08;2010.05.06;2010.06.10;2010.07.08;2010.08.05;";
   s += "2010.09.02;2010.10.07;2010.11.04;2010.12.02;";
   s += "2011.01.13;2011.02.03;2011.03.03;2011.04.07;2011.05.05;2011.06.09;2011.07.07;2011.08.04;";
   s += "2011.09.08;2011.10.06;2011.11.03;2011.12.08;";
   s += "2012.01.12;2012.02.09;2012.03.08;2012.04.04;2012.05.03;2012.06.06;2012.07.05;2012.08.02;";
   s += "2012.09.06;2012.10.04;2012.11.08;2012.12.06;";
   s += "2013.01.10;2013.02.07;2013.03.07;2013.04.04;2013.05.02;2013.06.06;2013.07.04;2013.08.01;";
   s += "2013.09.05;2013.10.02;2013.11.07;2013.12.05;";
   s += "2014.01.09;2014.02.06;2014.03.06;2014.04.03;2014.05.08;2014.06.05;2014.07.03;2014.08.07;";
   s += "2014.09.04;2014.10.02;2014.11.06;2014.12.04;";
   s += "2015.01.22;2015.03.05;2015.04.15;2015.06.03;2015.07.16;2015.09.03;2015.10.22;2015.12.03;";
   s += "2016.01.21;2016.03.10;2016.04.21;2016.06.02;2016.07.21;2016.09.08;2016.10.20;2016.12.08;";
   s += "2017.01.19;2017.03.09;2017.04.27;2017.06.08;2017.07.20;2017.09.07;2017.10.26;2017.12.14;";
   s += "2018.01.25;2018.03.08;2018.04.26;2018.06.14;2018.07.26;2018.09.13;2018.10.25;2018.12.13;";
   s += "2019.01.24;2019.03.07;2019.04.10;2019.06.06;2019.07.25;2019.09.12;2019.10.24;2019.12.12;";
   s += "2020.01.23;2020.03.12;2020.04.30;2020.06.04;2020.07.16;2020.09.10;2020.10.29;2020.12.10;";
   s += "2021.01.21;2021.03.11;2021.04.22;2021.06.10;2021.07.22;2021.09.09;2021.10.28;2021.12.16;";
   s += "2022.02.03;2022.03.10;2022.04.14;2022.06.09;2022.07.21;2022.09.08;2022.10.27;2022.12.15;";
   s += "2023.02.02;2023.03.16;2023.05.04;2023.06.15;2023.07.27;2023.09.14;2023.10.26;2023.12.14;";
   s += "2024.01.25;2024.03.07;2024.04.11;2024.06.06;2024.07.18;2024.09.12;2024.10.17;2024.12.12;";
   s += "2025.01.30;2025.03.06;2025.04.17;2025.06.05;2025.07.24;2025.09.11;2025.10.30;2025.12.18;";
   s += "2026.02.05;2026.03.19;2026.04.30;2026.06.11;2026.07.23;2026.09.10;2026.10.29;2026.12.17;";
   s += "2027.02.04;2027.03.18;2027.04.29;2027.06.10;2027.07.22;2027.09.09;2027.10.28;2027.12.16;";
   return s;
  }

// ajoute des dates "AAAA.MM.JJ" separees par ';' (',' accepte, '-' accepte dans la date) ; format strict : une date
// inexistante ou mal ecrite rend false (l'EA refuse de demarrer plutot que de perdre une date en silence)
bool AddEcbDates(const string list, const bool user)
  {
   string src = list;
   StringReplace(src, ",", ";");
   string parts[];
   int n = StringSplit(src, ';', parts);
   for(int i = 0; i < n; i++)
     {
      string p = parts[i];
      StringTrimLeft(p);
      StringTrimRight(p);
      StringReplace(p, "-", ".");
      if(StringLen(p) == 0)
         continue;
      datetime t = (StringLen(p) == 10) ? StringToTime(p) : 0;
      if(t <= 0 || TimeToString(DayStart(t), TIME_DATE) != p)
        {
         PrintFormat("IABot_Scalper: date BCE invalide \"%s\" (format AAAA.MM.JJ, date existante, separateur ';')", p);
         return false;
        }
      t = DayStart(t);
      if(g_ecbCount >= ArraySize(g_ecb))
         ArrayResize(g_ecb, g_ecbCount + 64);
      g_ecb[g_ecbCount] = t;
      g_ecbCount++;
      if(t > g_ecbLast)
         g_ecbLast = t;
      if(user)
         PrintFormat("IABot_Scalper: date BCE ajoutee : %s", p);
     }
   return true;
  }

bool LoadEcbDates()
  {
   g_ecbCount = 0;
   g_ecbLast = 0;
   ArrayResize(g_ecb, 0);
   if(!AddEcbDates(EcbBuiltinDates(), false))
      return false;
   int builtin = g_ecbCount;
   datetime builtinLast = g_ecbLast;
   if(!AddEcbDates(InpEcbExtraDates, true))
      return false;
   // dates ajoutees : apres la liste integree et dans l'ordre (une faute sur l'annee casse l'ordre : 2027 pour 2028
   // tomberait pres d'une date integree, la vraie date serait perdue en silence)
   for(int i = builtin; i < g_ecbCount; i++)
     {
      datetime before = (i == builtin) ? builtinLast : g_ecb[i - 1];
      if(g_ecb[i] <= before)
        {
         PrintFormat("IABot_Scalper: date BCE %s placee apres %s : faute sur l'annee ou ordre (InpEcbExtraDates : dates apres la liste integree, dans l'ordre)",
                     TimeToString(g_ecb[i], TIME_DATE), TimeToString(before, TIME_DATE));
         return false;
        }
     }
   // date ajoutee a plus d'un an de la date precedente de la liste (faute de frappe : 2082 pour 2028, ou dates
   // intermediaires oubliees) : refusee, elle repousserait la fin de liste et couperait les alertes
   for(int i = builtin; i < g_ecbCount; i++)
     {
      datetime prev = 0;
      for(int j = 0; j < g_ecbCount; j++)
        {
         if(g_ecb[j] < g_ecb[i] && g_ecb[j] > prev)
            prev = g_ecb[j];
        }
      if(prev > 0 && g_ecb[i] - prev > 366 * 86400)
        {
         PrintFormat("IABot_Scalper: date BCE %s a plus d'un an de la precedente (%s) : faute de frappe ou dates intermediaires manquantes (InpEcbExtraDates)",
                     TimeToString(g_ecb[i], TIME_DATE), TimeToString(prev, TIME_DATE));
         return false;
        }
     }
   return true;
  }

// evenement du calendrier MT5 correspondant a une decision de taux de la BCE
bool IsEcbRateEvent(const MqlCalendarEvent &ev)
  {
   string code = ev.event_code;
   string name = ev.name;
   StringToLower(code);
   StringToLower(name);
   if(StringFind(code, "interest-rate-decision") >= 0 || StringFind(code, "deposit-facility-rate") >= 0)
      return true;
   return (StringFind(name, "interest rate decision") >= 0 || StringFind(name, "deposit facility rate") >= 0 ||
           StringFind(name, "monetary policy statement") >= 0);
  }

// en reel : decision de la BCE inscrite au calendrier MT5 pour le jour de Francfort frankfurtDay
bool EcbDecisionInCalendar(const datetime frankfurtDay)
  {
   datetime fromSrv = UtcToServer(ZoneMinuteToUtc(ZONE_FRANKFURT, frankfurtDay, 0));
   MqlCalendarValue vals[];
   if(!CalendarValueHistory(vals, fromSrv, fromSrv + 86400, "EU", "EUR"))
     {
      // au-dela de la liste integree, le calendrier est la seule source : son absence est signalee (une fois par jour)
      if(frankfurtDay > g_ecbLast && frankfurtDay != g_ecbCalFailDay)
        {
         g_ecbCalFailDay = frankfurtDay;
         LogDecision("ATTENTION", -1, StringFormat("calendrier MT5 indisponible (erreur %d) : decision BCE du %s non verifiable",
                     GetLastError(), TimeToString(frankfurtDay, TIME_DATE)));
         Notify(StringFormat("IABot_Scalper %s : liste BCE epuisee et calendrier MT5 indisponible ; ajouter les dates BCE dans InpEcbExtraDates",
                             _Symbol));
        }
      return false;
     }
   for(int j = 0; j < ArraySize(vals); j++)
     {
      MqlCalendarEvent ev;
      if(CalendarEventById(vals[j].event_id, ev) && IsEcbRateEvent(ev))
         return true;
     }
   return false;
  }

bool IsEcbDay(const datetime localDay)
  {
   datetime d0 = DayStart(localDay);
   for(int i = 0; i < g_ecbCount; i++)
     {
      if(g_ecb[i] == d0)
         return true;
     }
   if(d0 > g_ecbLast)
     {
      if(g_isTester && !g_ecbWarned)
        {
         g_ecbWarned = true;
         PrintFormat("IABot_Scalper: ATTENTION le %s est apres la derniere date BCE connue (%s) : jours BCE non exclus au-dela (InpEcbExtraDates)",
                     TimeToString(d0, TIME_DATE), TimeToString(g_ecbLast, TIME_DATE));
        }
      if(!g_isTester && !InpEcbLiveCalendar && d0 != g_ecbCalFailDay)
        {
         g_ecbCalFailDay = d0;
         LogDecision("ATTENTION", -1, StringFormat("liste BCE epuisee (derniere date %s) : decision BCE du %s non verifiable",
                     TimeToString(g_ecbLast, TIME_DATE), TimeToString(d0, TIME_DATE)));
        }
     }
   if(!g_isTester && InpEcbLiveCalendar)
      return EcbDecisionInCalendar(d0);
   return false;
  }

//+------------------------------------------------------------------+
//| Heures effectives d'un module pour un jour donne                  |
//+------------------------------------------------------------------+
// minutes et instants UTC d'entree et de sortie du module k pour le jour local localDay (fuseau d'entree) :
// (1) avant le 01/07/2016, heures de Francfort decalees de +15 min (benchmark BCE a 14:15, puis 14:00) ;
// (2) aucun ordre a la minute InpAvoidNyMinute de New York : ce jour-la, entree 1 min plus tard, sortie 1 min plus tot.
void ModuleInstants(const int k, const datetime localDay, int &inMin, int &outMin, datetime &tIn, datetime &tOut)
  {
   inMin = g_mod[k].entryMin;
   outMin = g_mod[k].exitMin;
   if(InpBenchmarkAnchorRule && DayStart(localDay) < g_anchorSwitch)
     {
      if(g_mod[k].entryZone == ZONE_FRANKFURT && inMin + 15 < 1440)
         inMin += 15;
      if(g_mod[k].exitZone == ZONE_FRANKFURT && outMin + 15 < 1440)
         outMin += 15;
     }
   tIn = ZoneMinuteToUtc(g_mod[k].entryZone, localDay, inMin);
   tOut = ZoneMinuteToUtc(g_mod[k].exitZone, UtcToZone(g_mod[k].exitZone, tIn), outMin);
   if(tOut <= tIn)
      tOut += 86400;
   if(InpAvoidNyMinute < 0)
      return;
   bool moved = false;
   if(MinuteOfDay(UtcToZone(ZONE_NEW_YORK, tIn)) == InpAvoidNyMinute && inMin < 1439)
     {
      inMin += 1;
      moved = true;
     }
   if(MinuteOfDay(UtcToZone(ZONE_NEW_YORK, tOut)) == InpAvoidNyMinute && outMin > 0)
     {
      outMin -= 1;
      moved = true;
     }
   if(moved)
     {
      tIn = ZoneMinuteToUtc(g_mod[k].entryZone, localDay, inMin);
      tOut = ZoneMinuteToUtc(g_mod[k].exitZone, UtcToZone(g_mod[k].exitZone, tIn), outMin);
      if(tOut <= tIn)
         tOut += 86400;
     }
  }

//+------------------------------------------------------------------+
//| Ecart-type des rendements d'une fenetre horaire (M1, jours passes)|
//+------------------------------------------------------------------+
// cours de cloture M1 a l'instant UTC donne (derniere barre dont l'ouverture precede l'instant)
bool PriceAtUtc(const datetime utc, double &px)
  {
   datetime srv = UtcToServer(utc) - 60;   // barre M1 qui se termine a l'instant vise
   int sh = iBarShift(_Symbol, PERIOD_M1, srv, false);
   if(sh < 0)
      return false;
   datetime bt = iTime(_Symbol, PERIOD_M1, sh);
   if(bt == 0 || srv - bt > 600)           // trou de donnees de plus de 10 minutes
      return false;
   px = iClose(_Symbol, PERIOD_M1, sh);
   return (px > 0.0);
  }

// ecart-type des rendements de la fenetre [inMin, outMin] du jour, mesure sur les jours ouvres precedents
void ComputeSigma(const int k, const datetime localToday, const int inMin, const int outMin)
  {
   double sum2 = 0.0;
   int cnt = 0;
   for(int back = 1; back <= InpSigmaDays * 2 && cnt < InpSigmaDays; back++)
     {
      datetime ref = localToday - back * 86400;
      int dow = DayOfWeek(ref);
      if(dow == 0 || dow == 6)
         continue;
      datetime tIn = ZoneMinuteToUtc(g_mod[k].entryZone, ref, inMin);
      datetime tOut = ZoneMinuteToUtc(g_mod[k].exitZone, UtcToZone(g_mod[k].exitZone, tIn), outMin);
      if(tOut <= tIn)
         tOut += 86400;
      double a = 0.0, b = 0.0;
      if(!PriceAtUtc(tIn, a) || !PriceAtUtc(tOut, b))
         continue;
      double r = MathLog(b / a);
      sum2 += r * r;
      cnt++;
     }
   g_st[k].sigmaCount = cnt;
   g_st[k].sigma = (cnt >= InpSigmaDays / 2) ? MathSqrt(sum2 / cnt) : 0.0;
  }

//+------------------------------------------------------------------+
//| Logique des modules (appelee a chaque nouvelle barre M1)          |
//+------------------------------------------------------------------+
bool DayAllowed(const string days, const datetime local)
  {
   int dow = DayOfWeek(local);
   if(dow == 0 || dow == 6)
      return false;
   return (StringFind(days, IntegerToString(dow)) >= 0);
  }

void SyncModuleTickets()
  {
   for(int k = 0; k < MAX_MODULES; k++)
     {
      if(g_st[k].ticket > 0 && !IsMyPosition(g_st[k].ticket))
        {
         double px = 0.0, slx = 0.0;
         long why = -1;
         if(LastExitDeal(g_st[k].ticket, px, slx, why))
            LogDecision("FERMEE", k, StringFormat("position fermee (stop ou externe) motif=%s prix_execute=%s stop=%s",
                        DealReasonText(why), DoubleToString(px, SymDigits()), DoubleToString(slx, SymDigits())));
         else
            LogDecision("FERMEE", k, "position fermee (stop ou externe)");
         ClearModule(k);
         g_exportPending = true;
        }
     }
  }

// prix au-dela du stop voulu (position dont le stop n'est pas pose)
bool StopBreached(const ulong ticket, const double stop)
  {
   MqlTick t;
   if(stop <= 0.0 || !PositionSelectByTicket(ticket) || !SymbolInfoTick(_Symbol, t))
      return false;
   if(PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY)
      return (t.bid <= stop);
   return (t.ask >= stop);
  }

// position du module k sans stop chez le courtier et prix au-dela de son stop voulu : cloture immediate, seule
// cloture permise avant la duree minimale (contrat UE : positions de moins de 5 min), signalee. Rend true si fermee
bool EmergencyExit(const int k)
  {
   ulong tk = g_st[k].ticket;
   if(tk == 0 || g_st[k].stopPrice <= 0.0 || !IsMyPosition(tk) || PositionGetDouble(POSITION_SL) > 0.0 ||
      !StopBreached(tk, g_st[k].stopPrice))
      return false;
   long age = PositionAgeSec(tk);
   if(CloseTicket(tk, "stop voulu franchi sur une position sans stop", true))
     {
      ClearModule(k);
      if(!g_isTester)
         g_noStopSeen = CountMyPositionsNoStop();
      Notify(StringFormat("IABot_Scalper %s : position #%I64u fermee par l'EA apres %d s (aucun stop chez le courtier, prix au-dela du stop voulu)%s",
                          _Symbol, tk, (int)age, (age < InpMinHoldSec ? " : AVANT la duree minimale" : "")));
      return true;
     }
   NotifyCloseFailure(tk, "stop voulu franchi", true);
   return false;
  }

// sortie a l'heure prevue (jamais avant la duree minimale), meme si le module a ete desactive depuis l'entree ;
// stop obligatoire : pose de nouveau s'il manque, cloture immediate si le prix l'a deja franchi
void ModuleExit(const int k, const datetime utcNow)
  {
   ulong tk = g_st[k].ticket;
   if(tk == 0)
      return;
   if(g_st[k].stopPrice > 0.0 && IsMyPosition(tk) && PositionGetDouble(POSITION_SL) <= 0.0)
     {
      if(StopBreached(tk, g_st[k].stopPrice))
        {
         if(EmergencyExit(k))
            return;
        }
      else
         EnsureStop(tk, g_st[k].stopPrice, k);
     }
   if(utcNow >= g_st[k].plannedExitUtc)
     {
      if(CloseTicket(tk, "heure de sortie du module", false))
         ClearModule(k);
      else
         NotifyCloseFailure(tk, "sortie a l'heure prevue");
     }
  }

// deal d'entree du module k depuis l'heure d'entree du jour (fait avant un redemarrage ou un relais ; suppose, comme
// la reprise des positions, que le courtier garde le commentaire "|M1" de l'ordre)
bool EnteredSince(const int k, const datetime tInUtc)
  {
   if(!HistorySelect(UtcToServer(tInUtc) - 60, HISTORY_END))
      return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d > 0 && HistoryDealGetInteger(d, DEAL_MAGIC) == InpMagic && HistoryDealGetString(d, DEAL_SYMBOL) == _Symbol &&
         HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_IN && ModuleOfComment(HistoryDealGetString(d, DEAL_COMMENT)) == k)
         return true;
     }
   return false;
  }

// entree a l'heure effective du module
void ModuleEntry(const int k, const datetime utcNow)
  {
   if(!g_mod[k].enabled || g_st[k].ticket > 0)
      return;
   datetime local = UtcToZone(g_mod[k].entryZone, utcNow);
   int inMin = 0;
   int outMin = 0;
   datetime tIn = 0;
   datetime tOut = 0;
   ModuleInstants(k, local, inMin, outMin, tIn, tOut);
   int lm = MinuteOfDay(local);
   datetime day = DayStart(local);
   if(lm != inMin)
     {
      // barre de l'heure d'entree absente (trou de cotation, coupure, demarrage tardif) : pas de rattrapage, une
      // ligne au journal avec le vrai motif (jour exclu, demarrage ou relais apres l'heure d'entree, entree manquee)
      if(lm > inMin && lm <= inMin + 15 && g_st[k].lastEntryDay != day && DayAllowed(g_mod[k].days, local))
        {
         g_st[k].lastEntryDay = day;
         string excl = "";
         if(YearEndBlocked(utcNow))
            excl = "pause de fin d'annee";
         else if(InpSkipTargetHolidays && IsTargetHoliday(local))
            excl = "jour ferie TARGET";
         else if(InpSkipEcbDays && IsEcbDay(local))
            excl = "jour de decision de la BCE";
         if(excl != "")
            LogDecision("REFUS", k, StringFormat("%s (barre de %02d:%02d absente)", excl, inMin / 60, inMin % 60));
         else if(g_firstBarUtc > tIn && EnteredSince(k, tIn))
            PrintFormat("IABot_Scalper: module %d : entree du jour deja faite avant ce demarrage", k + 1);
         else if(g_firstBarUtc > tIn)
            LogDecision("REFUS", k, StringFormat("demarrage ou relais apres l'heure d'entree %02d:%02d (premiere barre %02d:%02d) : pas d'entree apres ce demarrage",
                        inMin / 60, inMin % 60, lm / 60, lm % 60));
         else
            LogDecision("REFUS", k, StringFormat("entree manquee : aucune barre traitee a %02d:%02d (premiere barre %02d:%02d)",
                        inMin / 60, inMin % 60, lm / 60, lm % 60));
        }
      return;
     }
   if(g_st[k].lastEntryDay == day)
      return;
   if(!DayAllowed(g_mod[k].days, local))
      return;
   g_st[k].lastEntryDay = day;
   // reel, demarrage ou relais pendant la minute d'entree : l'entree du jour a pu etre faite puis fermee avant
   if(!g_isTester && g_firstBarUtc >= tIn && EnteredSince(k, tIn))
     {
      PrintFormat("IABot_Scalper: module %d : entree du jour deja faite avant ce demarrage", k + 1);
      return;
     }
   string why = "";
   bool ddOk = (!g_halted && CheckDrawdown());
   // reel : solde pas encore explique par l'historique, le plus souvent juste apres une cloture (l'historique du
   // terminal peut suivre le solde avec un leger retard ; une jambe sort a la minute ou l'autre entre) : nouvel essai
   // pendant 2 s au plus avant de refuser l'entree du jour
   for(int i = 0; i < 8 && !ddOk && !g_halted && !g_isTester && g_histGap != 0.0; i++)
     {
      Sleep(250);
      ddOk = CheckDrawdown();
     }
   if(!ddOk)
     {
      LogDecision("REFUS", k, g_halted ? "EA arrete (securite)" : g_ddWhy);
      return;
     }
   if(!TradingPermitted(why) || !DailyLimitsOk(why) || !SpreadOk(why))
     {
      LogDecision("REFUS", k, why);
      return;
     }
   if(!ServerClockOk(why))
     {
      LogDecision("REFUS", k, why);
      Notify(StringFormat("IABot_Scalper %s : entree refusee, %s", _Symbol, why));
      return;
     }
   // une perte de plus au stop ferait depasser le drawdown max : arret de securite des maintenant (le solde est alors
   // explique par l'historique : un retrait en transit ne le declenche pas)
   if(!RoomBeforeHaltOk(why))
     {
      LogDecision("REFUS", k, why);
      Halt(why);
      return;
     }
   if(YearEndBlocked(utcNow))
     {
      LogDecision("REFUS", k, "pause de fin d'annee");
      return;
     }
   if(RolloverBlocked(TimeCurrent()))
     {
      LogDecision("REFUS", k, "fenetre de rollover");
      return;
     }
   if(InpSkipTargetHolidays && IsTargetHoliday(local))
     {
      LogDecision("REFUS", k, "jour ferie TARGET");
      return;
     }
   if(InpSkipEcbDays && IsEcbDay(local))
     {
      LogDecision("REFUS", k, "jour de decision de la BCE");
      return;
     }
   datetime exitUtc = tOut;
   if(ExitAfterWeekClose(exitUtc))
     {
      LogDecision("REFUS", k, "sortie prevue apres la cloture du vendredi");
      return;
     }
   if(!g_hedging && PositionSelect(_Symbol))
     {
      LogDecision("REFUS", k, "compte netting : une position est deja ouverte sur le symbole (de l'EA ou non)");
      return;
     }
   if(NewsBlocked(utcNow, why))
     {
      LogDecision("REFUS", k, why);
      return;
     }
   // annonce pendant la detention prevue : on s'abstient aussi
   for(int i = 0; i < g_newsCount && InpNewsFilter; i++)
     {
      if(g_newsUtc[i] > utcNow && g_newsUtc[i] < exitUtc)
        {
         LogDecision("REFUS", k, "annonce a fort impact pendant la fenetre");
         return;
        }
     }
   ComputeSigma(k, local, inMin, outMin);
   if(g_st[k].sigma <= 0.0)
     {
      LogDecision("REFUS", k, StringFormat("historique M1 insuffisant (%d jours)", g_st[k].sigmaCount));
      return;
     }
   // reel : reference du solde datee de cette seconde ou d'apres (premier demarrage, rearmement, fin d'un ecart de
   // 24 h ; horloge du PC en avance) : le deal d'entree serait date d'avant g_peakSince et ne compterait pas (sa
   // commission deviendrait un ecart durable). TimeCurrent est l'heure de la cotation traitee (heure du serveur)
   if(!g_isTester && TimeCurrent() < g_peakSince)
     {
      LogDecision("REFUS", k, "reference du solde datee de cette seconde ou d'apres : entree refusee");
      return;
     }
   double price = iClose(_Symbol, PERIOD_M1, 1);
   double stopDist = g_mod[k].stopSigma * g_st[k].sigma * price;
   double slSent = 0.0;
   ulong tk = OpenModule(k, g_mod[k].dir, stopDist, slSent);
   g_st[k].stopPrice = slSent;   // garde aussi le stop voulu si la position n'est retrouvee qu'a la barre suivante
   if(tk > 0)
     {
      g_st[k].ticket = tk;
      long minExit = (long)utcNow + InpMinHoldSec;
      g_st[k].plannedExitUtc = (datetime)MathMax((long)exitUtc, minExit);
     }
  }

//+------------------------------------------------------------------+
//| Reprise des positions de l'EA non suivies                         |
//+------------------------------------------------------------------+
bool IsTracked(const ulong ticket)
  {
   for(int k = 0; k < MAX_MODULES; k++)
     {
      if(g_st[k].ticket == ticket)
         return true;
     }
   return false;
  }

// rattache une position de l'EA non suivie a un module libre : celui de son commentaire "<InpComment>|M<k>", sinon le
// module actif de meme sens dont l'entree du jour d'ouverture est la plus proche (30 min au plus) ; false sinon
bool AdoptPosition(const ulong ticket)
  {
   if(!IsMyPosition(ticket))
      return false;
   datetime openUtc = ServerToUtc((datetime)PositionGetInteger(POSITION_TIME));
   double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
   double posSl = PositionGetDouble(POSITION_SL);
   bool isBuy = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
   int k = ModuleOfComment(PositionGetString(POSITION_COMMENT));
   int inMin = 0;
   int outMin = 0;
   datetime tIn = 0;
   datetime tOut = 0;
   if(k < 0)
     {
      long best = 1801;
      for(int m = 0; m < MAX_MODULES; m++)
        {
         if(!g_mod[m].enabled || g_st[m].ticket > 0 || (g_mod[m].dir > 0) != isBuy)
            continue;
         ModuleInstants(m, UtcToZone(g_mod[m].entryZone, openUtc), inMin, outMin, tIn, tOut);
         long d = (long)openUtc - (long)tIn;
         long gap = (d < 0) ? -d : d;   // ecart en secondes (MathAbs n'a pas de version entiere en MQL5)
         if(gap < best)
           {
            best = gap;
            k = m;
           }
        }
     }
   if(k < 0 || g_st[k].ticket > 0)
      return false;
   datetime local = UtcToZone(g_mod[k].entryZone, openUtc);
   ModuleInstants(k, local, inMin, outMin, tIn, tOut);
   // sortie prevue du jour d'ouverture ; si elle est deja passee (ouverture anormale), sortie apres la duree minimale
   datetime exitUtc = (datetime)MathMax((long)tOut, (long)openUtc + InpMinHoldSec);
   g_st[k].ticket = ticket;
   g_st[k].plannedExitUtc = exitUtc;
   g_st[k].lastEntryDay = DayStart(local);
   if(posSl > 0.0)
      g_st[k].stopPrice = posSl;
   else if(g_st[k].stopPrice <= 0.0)
     {
      // stop perdu (redemarrage avant sa pose) : recalcule comme a l'entree, depuis le prix d'ouverture
      ComputeSigma(k, local, inMin, outMin);
      if(g_st[k].sigma > 0.0 && openPrice > 0.0)
        {
         double dist = g_mod[k].stopSigma * g_st[k].sigma * openPrice;
         g_st[k].stopPrice = NormPrice(isBuy ? openPrice - dist : openPrice + dist);
        }
     }
   LogDecision("REPRISE", k, StringFormat("position #%I64u ouverte a %s UTC suivie ; sortie prevue %s UTC ; stop %s", ticket,
               TimeToString(openUtc, TIME_DATE | TIME_MINUTES), TimeToString(exitUtc, TIME_DATE | TIME_MINUTES),
               DoubleToString(g_st[k].stopPrice, SymDigits())));
   PrintFormat("IABot_Scalper: position #%I64u du module %d reprise, sortie prevue %s UTC", ticket, k + 1,
               TimeToString(exitUtc, TIME_DATE | TIME_MINUTES));
   return true;
  }

// a chaque barre (et au demarrage) : toute position de l'EA non suivie est rattachee a son module, sinon fermee des
// qu'elle a la duree minimale (l'EA ne garde pas une position qu'il ne sait pas gerer)
void AdoptOrphans()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !IsMyPosition(tk) || IsTracked(tk))
         continue;
      if(AdoptPosition(tk))
         continue;
      if(FirstNotice(tk, 3))
        {
         LogDecision("REPRISE", -1, StringFormat("position #%I64u sans module libre : fermeture des la duree minimale", tk));
         Notify(StringFormat("IABot_Scalper %s : position #%I64u de l'EA sans module libre (autre terminal ou autre instance sur ce compte ?) : fermeture des 5 min 30 de detention",
                             _Symbol, tk));
        }
      if(!CloseTicket(tk, "position de l'EA sans module", false))
         NotifyCloseFailure(tk, "position sans module");
     }
  }

//+------------------------------------------------------------------+
//| Controle des parametres                                           |
//+------------------------------------------------------------------+
bool LoadModules()
  {
   g_mod[0].enabled = InpM1Enabled;
   g_mod[0].dir = (int)InpM1Dir;
   g_mod[0].entryZone = (int)InpM1EntryZone;
   g_mod[0].entryMin = HHMMToMinute(InpM1EntryHHMM);
   g_mod[0].exitZone = (int)InpM1ExitZone;
   g_mod[0].exitMin = HHMMToMinute(InpM1ExitHHMM);
   g_mod[0].stopSigma = InpM1StopSigma;
   g_mod[0].days = InpM1Days;
   g_mod[1].enabled = InpM2Enabled;
   g_mod[1].dir = (int)InpM2Dir;
   g_mod[1].entryZone = (int)InpM2EntryZone;
   g_mod[1].entryMin = HHMMToMinute(InpM2EntryHHMM);
   g_mod[1].exitZone = (int)InpM2ExitZone;
   g_mod[1].exitMin = HHMMToMinute(InpM2ExitHHMM);
   g_mod[1].stopSigma = InpM2StopSigma;
   g_mod[1].days = InpM2Days;
   bool any = false;
   for(int k = 0; k < MAX_MODULES; k++)
     {
      ZeroMemory(g_st[k]);
      if(!g_mod[k].enabled)
         continue;
      any = true;
      if(g_mod[k].entryMin < 0 || g_mod[k].exitMin < 0)
        {
         PrintFormat("IABot_Scalper: module %d, heure invalide (format HHMM)", k + 1);
         return false;
        }
      if(g_mod[k].stopSigma <= 0.0 || g_mod[k].stopSigma > 20.0)
        {
         PrintFormat("IABot_Scalper: module %d, multiple de stop invalide", k + 1);
         return false;
        }
     }
   if(!any)
      Print("IABot_Scalper: aucun module actif");
   return true;
  }

bool ValidateInputs()
  {
   if(InpRiskPct <= 0.0 || InpRiskPct > 2.0)
     {
      Print("IABot_Scalper: InpRiskPct doit etre dans ]0 ; 2]");
      return false;
     }
   if(InpMaxDailyLossPct <= 0.0 || InpMaxDDPct <= 0.0 || InpMaxDDPct > 50.0)
     {
      Print("IABot_Scalper: limites de perte invalides");
      return false;
     }
   if(InpMinHoldSec < 300)
     {
      Print("IABot_Scalper: InpMinHoldSec doit etre >= 300 (positions de moins de 5 minutes interdites par le contrat UE)");
      return false;
     }
   if(InpMaxTradesPerDay < 1 || InpSigmaDays < 5 || InpSigmaDays > 250 || InpMaxLot <= 0.0)
     {
      Print("IABot_Scalper: parametres de trades/volume/historique invalides");
      return false;
     }
   if(InpServerUtcWinter < -12 || InpServerUtcWinter > 14)
     {
      Print("IABot_Scalper: decalage horaire du serveur invalide");
      return false;
     }
   if(InpCommissionPerLot < 0.0 || InpCommissionPer100k < 0.0 || InpMaxSpreadPoints < 0)
     {
      Print("IABot_Scalper: commission ou spread max negatifs");
      return false;
     }
   if(InpAvoidNyMinute < -1 || InpAvoidNyMinute > 1439)
     {
      Print("IABot_Scalper: InpAvoidNyMinute doit valoir -1 ou une minute du jour (0-1439)");
      return false;
     }
   // le module est lu a la fin du commentaire "<InpComment>|M<k>" (31 caracteres au plus chez MT5)
   if(StringLen(InpComment) > 24 || StringFind(InpComment, "|") >= 0)
     {
      Print("IABot_Scalper: InpComment doit compter 24 caracteres au plus, sans '|'");
      return false;
     }
   // noms des variables globales : 63 caracteres au plus (numero de compte de 12 chiffres au plus)
   if(StringLen(StringFormat("IABotScalper_%I64d_%s_%I64d_balops", (long)999999999999, _Symbol, InpMagic)) > 63)
     {
      Print("IABot_Scalper: numero magique ou nom de symbole trop long pour les variables globales");
      return false;
     }
   return LoadModules();
  }

//+------------------------------------------------------------------+
//| Export des trades pour validation.py (dossier commun)             |
//+------------------------------------------------------------------+
// risque initial d'un lot pour l'export : compte dans la devise de base du symbole (EUR sur EURUSD), perte au stop
// convertie au cours de l'entree (OrderCalcProfit la convertirait au cours du jour de l'export) ; sinon meme calcul
// que le dimensionnement
double EntryRiskPerLot(const int dir, const double pIn, const double slIn)
  {
   string acc = AccountInfoString(ACCOUNT_CURRENCY);
   if(acc == SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE) && acc != SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT))
     {
      double contract = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
      if(contract > 0.0)
         return MathAbs(pIn - slIn) * contract / pIn + MathMax(InpCommissionPerLot, 0.0) + InpCommissionPer100k * contract / 100000.0;
     }
   return LossPerLot(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, pIn, slIn);
  }

// rend true si l'export est ecrit (sinon nouvel essai a la minute suivante)
bool ExportTrades()
  {
   static bool warned = false;
   if(MQLInfoInteger(MQL_OPTIMIZATION))
      return true;
   if(!HistorySelect(0, HISTORY_END))
      return false;
   string name = FileBase() + "_trades.csv";
   int h = FileOpen(name, FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ',');
   if(h == INVALID_HANDLE)
     {
      if(!warned)
         PrintFormat("IABot_Scalper: export des trades impossible (erreur %d ; fichier ouvert dans un tableur ?), nouvel essai a chaque minute",
                     GetLastError());
      warned = true;
      return false;
     }
   warned = false;
   // 7 premieres colonnes : format de outils/validation.py ; suivantes : suivi (R = net_pnl / risk_money)
   FileWrite(h, "close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl",
             "open_time", "open_price", "close_price", "init_sl", "risk_money", "exit_reason");
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || HistoryDealGetInteger(tk, DEAL_MAGIC) != InpMagic || HistoryDealGetString(tk, DEAL_SYMBOL) != _Symbol)
         continue;
      if(HistoryDealGetInteger(tk, DEAL_ENTRY) != DEAL_ENTRY_OUT)
         continue;
      long pid = HistoryDealGetInteger(tk, DEAL_POSITION_ID);
      double gross = HistoryDealGetDouble(tk, DEAL_PROFIT);
      double comm = HistoryDealGetDouble(tk, DEAL_COMMISSION) + HistoryDealGetDouble(tk, DEAL_FEE);
      double swp = HistoryDealGetDouble(tk, DEAL_SWAP);
      double vol = HistoryDealGetDouble(tk, DEAL_VOLUME);
      int dir = (HistoryDealGetInteger(tk, DEAL_TYPE) == DEAL_TYPE_SELL) ? 1 : -1;   // sortie vendeuse = position acheteuse
      // deal d'entree (meme position) : il precede la sortie, recherche a rebours
      datetime tIn = 0;
      double pIn = 0.0;
      double slIn = 0.0;
      for(int j = i - 1; j >= 0; j--)
        {
         ulong tj = HistoryDealGetTicket(j);
         if(tj == 0 || HistoryDealGetInteger(tj, DEAL_POSITION_ID) != pid || HistoryDealGetInteger(tj, DEAL_ENTRY) != DEAL_ENTRY_IN)
            continue;
         // sortie partielle : part de l'entree au prorata du volume sorti (une sortie totale prend tout)
         double inVol = HistoryDealGetDouble(tj, DEAL_VOLUME);
         double share = (inVol > 0.0) ? MathMin(vol / inVol, 1.0) : 1.0;
         comm += share * (HistoryDealGetDouble(tj, DEAL_COMMISSION) + HistoryDealGetDouble(tj, DEAL_FEE));
         swp += share * HistoryDealGetDouble(tj, DEAL_SWAP);
         tIn = (datetime)HistoryDealGetInteger(tj, DEAL_TIME);
         pIn = HistoryDealGetDouble(tj, DEAL_PRICE);
         slIn = HistoryDealGetDouble(tj, DEAL_SL);
         break;
        }
      // risque initial : perte au stop initial + commission estimee (meme calcul que le dimensionnement)
      double risk = 0.0;
      if(pIn > 0.0 && slIn > 0.0)
         risk = EntryRiskPerLot(dir, pIn, slIn) * vol;
      datetime tOut = (datetime)HistoryDealGetInteger(tk, DEAL_TIME);
      double pOut = HistoryDealGetDouble(tk, DEAL_PRICE);
      FileWrite(h, TimeToString(tOut, TIME_DATE | TIME_SECONDS), IntegerToString(dir), DoubleToString(vol, 2),
                DoubleToString(gross, 2), DoubleToString(comm, 2), DoubleToString(swp, 2),
                DoubleToString(gross + comm + swp, 2),
                (tIn > 0 ? TimeToString(tIn, TIME_DATE | TIME_SECONDS) : ""), DoubleToString(pIn, SymDigits()),
                DoubleToString(pOut, SymDigits()), DoubleToString(slIn, SymDigits()), DoubleToString(risk, 2),
                DealReasonText(HistoryDealGetInteger(tk, DEAL_REASON)));
     }
   FileClose(h);
   return true;
  }

double RobustScore(const double minTrades)
  {
   double trades = TesterStatistics(STAT_TRADES);
   double profit = TesterStatistics(STAT_PROFIT);
   if(trades < minTrades || profit <= 0.0)
      return 0.0;
   double dep = TesterStatistics(STAT_INITIAL_DEPOSIT);
   if(dep <= 0.0)
      return 0.0;
   double ret = profit / dep * 100.0;
   double dd = MathMax(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1.0);
   double pf = MathMin(TesterStatistics(STAT_PROFIT_FACTOR), 3.0);
   return ret / dd * pf * MathSqrt(MathMin(trades / minTrades, 4.0));
  }

//+------------------------------------------------------------------+
//| Panneau                                                           |
//+------------------------------------------------------------------+
void UpdatePanel(const datetime utcNow)
  {
   if(g_isTester && !MQLInfoInteger(MQL_VISUAL_MODE))
      return;
   string s = StringFormat("IABot_Scalper %s | %s\n", _Symbol, g_halted ? "ARRETE (securite)" : "actif");
   s += StringFormat("UTC %s | New York %s | Londres %s\n", TimeToString(utcNow, TIME_MINUTES),
                     TimeToString(UtcToZone(ZONE_NEW_YORK, utcNow), TIME_MINUTES),
                     TimeToString(UtcToZone(ZONE_LONDON, utcNow), TIME_MINUTES));
   for(int k = 0; k < MAX_MODULES; k++)
     {
      if(!g_mod[k].enabled)
         continue;
      s += StringFormat("Module %d : %s %02d:%02d -> %02d:%02d | %s\n", k + 1, g_mod[k].dir > 0 ? "achat" : "vente",
                        g_mod[k].entryMin / 60, g_mod[k].entryMin % 60, g_mod[k].exitMin / 60, g_mod[k].exitMin % 60,
                        g_st[k].ticket > 0 ? "en position" : "en attente");
     }
   double dd = (g_peakEquity > 0.0) ? MathMax((g_peakEquity - AccountInfoDouble(ACCOUNT_EQUITY)) / g_peakEquity * 100.0, 0.0) : 0.0;
   s += (g_histGap != 0.0) ? StringFormat("Risque %.2f%% | DD en attente : solde et historique ecartes (max %.1f%%)", InpRiskPct, InpMaxDDPct)
        : StringFormat("Risque %.2f%% | DD depuis le pic %.2f%% (max %.1f%%)", InpRiskPct, dd, InpMaxDDPct);
   Comment(s);
  }

//+------------------------------------------------------------------+
//| Verrou d'instance (reel)                                          |
//+------------------------------------------------------------------+
// une seule instance active par compte, symbole et magic dans ce terminal : une autre instance (second graphique,
// profil en double) reste passive tant que l'active signale sa presence (battement toutes les 60 s)
// battement en heure GMT : sans saut au changement d'heure du PC
void LockBeat()
  {
   GlobalVariableSet(Key("owner"), g_token);
   GlobalVariableSet(Key("beat"), (double)TimeGMT());
  }

// verrou tenu par une autre instance dont le battement a moins de 3 min. confirmStale (instance passive) : un
// battement plus vieux n'est tenu pour fige qu'au second constat de la meme valeur, une minute plus tard (horloge du
// PC deplacee, minuteur en retard)
bool LockHeldByOther(const bool confirmStale)
  {
   if(!GlobalVariableCheck(Key("owner")) || !GlobalVariableCheck(Key("beat")))
      return false;
   if(GlobalVariableGet(Key("owner")) == g_token)
      return false;
   double beat = GlobalVariableGet(Key("beat"));
   if((double)TimeGMT() - beat < 180.0)
     {
      g_staleBeat = 0.0;
      return true;
     }
   if(!confirmStale)
      return false;
   if(g_staleBeat != beat)
     {
      g_staleBeat = beat;
      return true;
     }
   return false;
  }

// instance passive : aucun ordre et aucun fichier ouvert (journal et etat restent a l'instance active)
void SetPassive(const string why)
  {
   g_passive = true;
   LogDecision("VERROU", -1, why + " : instance passive (aucun ordre)");
   if(g_logHandle != INVALID_HANDLE)
     {
      FileClose(g_logHandle);
      g_logHandle = INVALID_HANDLE;
     }
   Notify(StringFormat("IABot_Scalper %s : %s ; cette instance reste passive (aucun ordre)", _Symbol, why));
   Comment(StringFormat("IABot_Scalper %s | PASSIF : une autre instance (meme compte, symbole et magic) est active", _Symbol));
  }

void AcquireLock()
  {
   g_passive = false;
   g_staleBeat = 0.0;
   if(g_isTester)
      return;
   if(LockHeldByOther(false))
     {
      SetPassive("une autre instance avec le meme compte et le meme symbole et le meme magic est deja active");
      return;
     }
   LockBeat();
  }

void ReleaseLock()
  {
   if(g_isTester || g_passive)
      return;
   if(GlobalVariableCheck(Key("owner")) && GlobalVariableGet(Key("owner")) == g_token)
     {
      GlobalVariableDel(Key("owner"));
      GlobalVariableDel(Key("beat"));
     }
  }

//+------------------------------------------------------------------+
//| Etat lie au compte                                                |
//+------------------------------------------------------------------+
// pic d'equity et reference du solde : relus des variables globales ou du fichier d'etat (puis corriges des depots
// et retraits faits pendant l'arret de l'EA, des leur arrivee dans l'historique), sinon equity actuelle
void InitPeak()
  {
   double fPeak = 0.0;
   double fBalOps = 0.0;
   double fAnc = 0.0;
   datetime fSince = 0;
   bool fHalt = false;
   bool fRst = false;
   bool fHasAnc = false;
   bool known = false;    // etat existant
   bool hasAnc = false;   // reference du solde enregistree (absente dans l'etat d'une version precedente)
   if(!g_isTester && GlobalVariableCheck(Key("peak")) && GlobalVariableCheck(Key("since")))
     {
      g_peakEquity = GlobalVariableGet(Key("peak"));
      g_peakSince = (datetime)GlobalVariableGet(Key("since"));
      g_balOps = GlobalVariableCheck(Key("balops")) ? GlobalVariableGet(Key("balops")) : 0.0;
      hasAnc = GlobalVariableCheck(Key("ancb"));
      g_ancBal = hasAnc ? GlobalVariableGet(Key("ancb")) : 0.0;
      known = true;
     }
   else if(!g_isTester && LoadStateFile(fPeak, fSince, fBalOps, fAnc, fHasAnc, fHalt, fRst))
     {
      // variables globales effacees (terminal eteint plus de 4 semaines) : etat relu dans le fichier
      g_peakEquity = fPeak;
      g_peakSince = fSince;
      g_balOps = fBalOps;
      g_ancBal = fAnc;
      hasAnc = fHasAnc;
      if(fHalt)
         g_halted = true;
      PrintFormat("IABot_Scalper: etat relu dans %s (variables globales absentes)%s", StateFileName(),
                  fHalt ? " : ARRET DE SECURITE maintenu" : "");
      known = true;
     }
   bool settled = true;
   if(known)
     {
      if(!hasAnc)
        {
         // etat d'une version precedente : depots et retraits deja visibles reportes, puis reference prise maintenant
         AdjustPeakForBalanceOps();
         SetAnchor();
        }
      // solde explique depuis la reference : sinon corrections et releve du pic attendent CheckDrawdown (observation
      // d'un ecart reprise)
      LoadGapWatch();
      settled = HistorySettled();
      if(settled)
         AdjustPeakForBalanceOps();
     }
   else
     {
      // nouvel etat (premier demarrage, etat perdu, rearmement) : pic = equity et reference prise maintenant ; un
      // depot ou un retrait encore en transit y est deja (dans l'equity comme dans le solde)
      g_peakEquity = AccountInfoDouble(ACCOUNT_EQUITY);
      g_balOps = 0.0;
      if(g_isTester)
         g_peakSince = TimeCurrent();
      else
         SetAnchor();
      // fichier d'etat present mais illisible (ecriture interrompue, modification a la main) : l'etat perdu pouvait
      // etre un arret de securite ; par prudence l'EA s'arrete (copie .bak gardee si elle peut etre ecrite) et previent
      if(!g_isTester && FileIsExist(StateFileName(), FILE_COMMON))
        {
         string bak = FileBase() + "_etat.bak";
         string copie = "copie dans " + bak;
         ResetLastError();
         if(!FileCopy(StateFileName(), FILE_COMMON, bak, FILE_COMMON | FILE_REWRITE))
            copie = StringFormat("copie dans %s impossible, erreur %d", bak, GetLastError());
         g_halted = true;
         LogDecision("ANOMALIE", -1, "fichier d'etat illisible (" + copie + ") : ARRET DE SECURITE par prudence");
         Notify(StringFormat("IABot_Scalper %s : fichier d'etat illisible (%s) : ARRET DE SECURITE par prudence ; verifier puis rearmer (InpResetHalt=true puis false)",
                             _Symbol, copie));
        }
     }
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(settled && eq > g_peakEquity)
      g_peakEquity = eq;
   SaveState();
   if(!g_isTester)
      PrintFormat("IABot_Scalper: pic d'equity %.2f (reference du solde : %s)%s", g_peakEquity, TimeToString(g_peakSince, TIME_DATE | TIME_MINUTES),
                  (settled ? "" : StringFormat(" ; provisoire : solde et historique ecartes de %.2f, pic et drawdown en attente", g_histGap)));
  }

// rearmement a usage unique : InpResetHalt=true efface l'arret et le pic une seule fois (marque "rst" dans les
// variables globales et dans le fichier d'etat tant que le parametre reste a true) ; un redemarrage avec le parametre
// encore a true ne rearme pas de nouveau. Testeur : etat neuf a chaque passe
void ApplyResetIfAsked()
  {
   if(g_isTester)
     {
      GlobalVariableDel(Key("halt"));
      GlobalVariableDel(Key("peak"));
      GlobalVariableDel(Key("since"));
      GlobalVariableDel(Key("balops"));
      GlobalVariableDel(Key("ancb"));
      return;
     }
   double fPeak = 0.0;
   double fBalOps = 0.0;
   double fAnc = 0.0;
   datetime fSince = 0;
   bool fHalt = false;
   bool fRst = false;
   bool fHasAnc = false;
   LoadStateFile(fPeak, fSince, fBalOps, fAnc, fHasAnc, fHalt, fRst);
   bool done = GlobalVariableCheck(RstKey()) || fRst;
   if(!InpResetHalt)
     {
      if(GlobalVariableCheck(RstKey()))
         GlobalVariableDel(RstKey());
      return;
     }
   if(done)
     {
      GlobalVariableSet(RstKey(), (double)TimeCurrent());
      Notify(StringFormat("IABot_Scalper %s : InpResetHalt encore a true, rearmement deja fait (sans effet sur le compte %I64d) ; le remettre a false",
                          _Symbol, StateLogin()));
      return;
     }
   GlobalVariableDel(Key("halt"));
   GlobalVariableDel(Key("peak"));
   GlobalVariableDel(Key("since"));
   GlobalVariableDel(Key("balops"));
   GlobalVariableDel(Key("ancb"));
   FileDelete(StateFileName(), FILE_COMMON);
   GlobalVariableSet(RstKey(), (double)TimeCurrent());
   GlobalVariablesFlush();
   LogDecision("REARMEMENT", -1, StringFormat("arret de securite efface sur le compte %I64d, pic remis a l'equity actuelle", StateLogin()));
   Notify(StringFormat("IABot_Scalper %s : arret de securite rearme sur le compte %I64d, pic remis a l'equity actuelle ; remettre InpResetHalt a false",
                       _Symbol, StateLogin()));
  }

// instance active (demarrage, ou relais d'une instance passive) : journal ouvert, rearmement eventuel (demarrage
// seulement), etat relu des variables globales ou du fichier (arret, pic, operations de solde ecrits par l'instance
// precedente), positions reprises
void ActivateInstance(const bool takeover)
  {
   LogOpen(false);
   if(!takeover)
      ApplyResetIfAsked();
   g_halted = GlobalVariableCheck(Key("halt"));
   g_ddBreachAt = 0;
   g_firstBarUtc = 0;
   // observation d'un ecart solde - historique remise a zero, puis reprise des variables globales par InitPeak (l'etat,
   // reference comprise, est relu)
   g_histGap = 0.0;
   g_histGapLast = 0.0;
   g_histGapSince = 0;
   g_histGapNotified = false;
   InitPeak();
   AdoptOrphans();
   // positions sans stop des le demarrage, la reinitialisation ou le relais (sortie d'urgence entre deux minutes,
   // message d'arret apres un changement de compte)
   if(!g_isTester)
      g_noStopSeen = CountMyPositionsNoStop();
   if(takeover)
     {
      // pic provisoire tant que le solde n'est pas explique par l'historique : pas de drawdown affiche
      double eq = AccountInfoDouble(ACCOUNT_EQUITY);
      double dd = (g_peakEquity > 0.0) ? MathMax((g_peakEquity - eq) / g_peakEquity * 100.0, 0.0) : 0.0;
      string ddTxt = (g_histGap != 0.0) ? "en attente" : StringFormat("%.2f%%", dd);
      LogDecision("VERROU", -1, StringFormat("verrou libre : instance active, etat relu (pic %.2f, drawdown %s)%s", g_peakEquity, ddTxt,
                  (g_halted ? " ; ARRET DE SECURITE maintenu" : "")));
      Notify(StringFormat("IABot_Scalper %s : relais pris par cette instance (risque %.2f%%, drawdown %s)%s", _Symbol, InpRiskPct, ddTxt,
                          (g_halted ? " ; ARRET DE SECURITE maintenu" : "")));
     }
   if(g_halted)
      Print("IABot_Scalper: EA en ARRET DE SECURITE (rearmement : InpResetHalt=true puis false)");
  }

// OnTimer : battement de l'instance active ; une instance passive prend le relais si l'active s'est tue (battement
// fige depuis plus de 3 min, constate deux fois) et relit alors l'etat ecrit par l'active
void LockTimer()
  {
   if(g_isTester)
      return;
   if(!g_passive)
     {
      if(LockHeldByOther(false))
        {
         SetPassive("le verrou a ete pris par une autre instance");
         return;
        }
      LockBeat();
      return;
     }
   if(LockHeldByOther(true))
      return;
   g_passive = false;
   g_staleBeat = 0.0;
   LockBeat();
   Print("IABot_Scalper: verrou libre, cette instance devient active");
   ActivateInstance(true);
  }

// initialisation qui depend du compte (numero de compte dans les noms des variables et des fichiers) : differee tant
// que le terminal n'est pas connecte (numero de compte encore nul au demarrage du terminal) ; true quand c'est fait
bool InitAccountState()
  {
   if(g_ready)
      return true;
   if(!g_isTester && AccountInfoInteger(ACCOUNT_LOGIN) == 0)
      return false;
   g_login = AccountInfoInteger(ACCOUNT_LOGIN);
   g_stateSym = _Symbol;
   g_hedging = (AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   if(!g_hedging)
      Print("IABot_Scalper: compte en netting : aucune entree si une position est deja ouverte sur le symbole");
   if(!g_isTester)
     {
      string why = "";
      if(!ServerClockOk(why))
         Print("IABot_Scalper: ATTENTION " + why + " (les entrees seront refusees tant que l'ecart demeure)");
      PrintFormat("IABot_Scalper: journal %s_log.csv et export %s_trades.csv dans %s\\Files", FileBase(), FileBase(),
                  TerminalInfoString(TERMINAL_COMMONDATA_PATH));
     }
   // verrou d'abord : une instance passive n'ouvre ni journal ni etat (ils restent a l'instance active)
   AcquireLock();
   if(!g_passive)
      ActivateInstance(false);
   g_ready = true;
   return true;
  }

// reel : compte ou symbole differents de ceux de l'etat charge (changement en cours : OnDeinit suit)
bool ContextChanged()
  {
   if(g_isTester || !g_ready)
      return false;
   return (AccountInfoInteger(ACCOUNT_LOGIN) != g_login || _Symbol != g_stateSym);
  }

// positions suivies par les modules (le compte a change : les positions lues seraient celles de l'autre compte)
int TrackedCount()
  {
   int n = 0;
   for(int k = 0; k < MAX_MODULES; k++)
     {
      if(g_st[k].ticket > 0)
         n++;
     }
   return n;
  }

// positions de ce magic, sur tous les symboles, sans instance active pour les gerer (demarrage refuse apres un
// changement de symbole ou de parametre) : une position dont le symbole a le verrou d'une autre instance, avec un
// battement de moins de 3 min, est geree par elle. noStop : celles qui n'ont pas de stop chez le courtier
int CountMagicPositions(int &noStop)
  {
   int n = 0;
   noStop = 0;
   long login = AccountInfoInteger(ACCOUNT_LOGIN);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      string pre = StringFormat("IABotScalper_%I64d_%s_%I64d_", login, PositionGetString(POSITION_SYMBOL), InpMagic);
      if(GlobalVariableCheck(pre + "owner") && GlobalVariableGet(pre + "owner") != g_token &&
         GlobalVariableCheck(pre + "beat") && (double)TimeGMT() - GlobalVariableGet(pre + "beat") < 180.0)
         continue;
      n++;
      if(PositionGetDouble(POSITION_SL) <= 0.0)
         noStop++;
     }
   return n;
  }

string DeinitText(const int reason)
  {
   if(reason == REASON_REMOVE)
      return "EA retire du graphique";
   if(reason == REASON_CHARTCLOSE)
      return "graphique ferme";
   if(reason == REASON_ACCOUNT)
      return "changement de compte";
   if(reason == REASON_TEMPLATE)
      return "modele applique au graphique";
   if(reason == REASON_CLOSE)
      return "terminal ferme";
   if(reason == REASON_PROGRAM)
      return "arret demande par le programme";
   return "autre";
  }

//+------------------------------------------------------------------+
//| Gestionnaires                                                     |
//+------------------------------------------------------------------+
int OnInit()
  {
   g_isTester = (MQLInfoInteger(MQL_TESTER) != 0);
   g_anchorSwitch = MakeUtc(2016, 7, 1, 0);
   g_token = (double)(((ulong)ChartID()) % 1000000007) + 1.0;
   // une reinitialisation (parametres, graphique) garde les variables du programme : etat remis a zero
   g_ready = false;
   g_login = 0;
   g_stateSym = "";
   g_ddBreachAt = 0;
   g_firstBarUtc = 0;
   g_staleBeat = 0.0;
   g_ancBal = 0.0;
   g_peakSince = 0;
   g_histGap = 0.0;
   g_histGapLast = 0.0;
   g_histGapSince = 0;
   g_histGapNotified = false;
   g_noStopSeen = 0;
   for(int k = 0; k < MAX_MODULES; k++)
      g_urgTry[k] = 0;
   // annonces rechargees avec les devises du nouveau reglage (InpNewsCurrencies)
   g_newsCount = 0;
   g_newsLoadedUntil = 0;
   g_noticePos = 0;
   for(int i = 0; i < NOTICE_SLOTS; i++)
      g_noticeKey[i] = 0;
   // strategie validee sur EURUSD seulement : en reel, un autre symbole (graphique change) est refuse
   if(!g_isTester && StringFind(_Symbol, "EURUSD") < 0)
     {
      PrintFormat("IABot_Scalper: symbole %s refuse : strategie validee sur EURUSD seulement (suffixe du courtier accepte)", _Symbol);
      return INIT_PARAMETERS_INCORRECT;
     }
   if(!ValidateInputs())
      return INIT_PARAMETERS_INCORRECT;
   if(!LoadEcbDates())
      return INIT_PARAMETERS_INCORRECT;
   PrintFormat("IABot_Scalper: %d dates de decision BCE chargees (derniere : %s)", g_ecbCount,
               TimeToString(g_ecbLast, TIME_DATE));
   if(!g_isTester && InpSkipEcbDays && g_ecbLast < TimeCurrent() + 60 * 86400)
      Print("IABot_Scalper: ATTENTION liste des decisions BCE bientot epuisee : ajouter les dates suivantes dans ",
            "InpEcbExtraDates (le calendrier MT5 sert de secours si InpEcbLiveCalendar = true)");
   g_filling = DetectFilling();
   if(g_isTester && InpNewsFilter)
      LoadNewsFile();
   if(!InitAccountState())
      Print("IABot_Scalper: compte pas encore connecte : initialisation au premier tick ou a la minute suivante");
   EventSetTimer(60);
   PrintFormat("IABot_Scalper: pret sur %s (risque %.2f%%, DD max %.1f%%, perte du jour max %.1f%%)", _Symbol,
               InpRiskPct, InpMaxDDPct, InpMaxDailyLossPct);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(!g_isTester && g_ready && !g_passive)
     {
      // compte ou symbole deja changes : historique et positions seraient ceux de l'autre contexte (l'etat, lui, est
      // ecrit sous le compte et le symbole charges)
      bool same = !ContextChanged();
      if(same)
         ExportTrades();
      SaveState();
      // retrait de l'EA, fermeture du graphique ou du terminal, changement de compte ou de modele : les positions
      // ouvertes ne sont plus gerees (aucune sortie a l'heure prevue)
      // compte deja change : positions sans stop du dernier controle sur le compte charge
      int open = same ? CountMyPositions() : TrackedCount();
      int noStop = same ? CountMyPositionsNoStop() : g_noStopSeen;
      if(open > 0 && (reason == REASON_REMOVE || reason == REASON_CHARTCLOSE || reason == REASON_ACCOUNT ||
                      reason == REASON_TEMPLATE || reason == REASON_CLOSE || reason == REASON_PROGRAM))
         Notify(StringFormat("IABot_Scalper %s : EA arrete (%s, raison %d) avec %d position(s) ouverte(s)%s : %s",
                             StateSymbol(), DeinitText(reason), reason, open,
                             (reason == REASON_ACCOUNT ? StringFormat(" sur le compte %I64d", g_login) : ""),
                             (noStop > 0 ? StringFormat("%d SANS STOP chez le courtier : poser un stop a la main ou relancer l'EA (fermeture apres 5 min 30)", noStop)
                                         : "seul le stop les protege ; relancer l'EA ou fermer a la main apres 5 min 30")));
      ReleaseLock();
     }
   else if(!g_isTester && reason == REASON_INITFAILED)
     {
      // demarrage refuse (parametre invalide, symbole autre qu'EURUSD) : l'EA est retire du graphique
      int noStop = 0;
      int mine = g_passive ? 0 : CountMagicPositions(noStop);
      Notify(StringFormat("IABot_Scalper %s : demarrage refuse (parametre ou symbole, voir l'onglet Experts) : EA retire%s", _Symbol,
                          (mine == 0 ? "" : noStop > 0 ? StringFormat(" ; %d position(s) de ce magic ouverte(s) sans EA, dont %d SANS STOP chez le courtier", mine, noStop)
                                                       : StringFormat(" ; %d position(s) de ce magic ouverte(s), protegee(s) par leur seul stop", mine))));
     }
   if(g_logHandle != INVALID_HANDLE)
     {
      FileClose(g_logHandle);
      g_logHandle = INVALID_HANDLE;
     }
   if(!g_isTester)
      Comment("");
   if(!g_isTester)
      PrintFormat("IABot_Scalper: arret (raison %d)", reason);
  }

void OnTimer()
  {
   if(!InitAccountState() || ContextChanged())
      return;
   LockTimer();
   if(g_passive)
      return;
   // journal impossible a ouvrir au demarrage (fichier verrouille) : nouvel essai chaque minute
   if(InpLogDecisions && g_logHandle == INVALID_HANDLE && !g_isTester)
      LogOpen(true);
   CheckDrawdown();
   HaltCloseRetry();
   if(g_isTester)
      return;   // testeur : export unique dans OnTester
   g_noStopSeen = CountMyPositionsNoStop();
   // reel : export des trades (dossier commun, lu par outils/surveillance.py) apres chaque cloture et chaque jour,
   // bilan quotidien a partir de 00:05 serveur
   datetime d = ServerDayStart();
   bool newDay = (d != g_lastDailyReport && MinuteOfDay(TimeCurrent()) >= 5);
   if(g_exportPending || newDay)
      g_exportPending = !ExportTrades();
   if(newDay)
     {
      g_lastDailyReport = d;
      SaveState();   // variables globales rafraichies (sans acces, MT5 les efface apres 4 semaines)
      if(InpSkipEcbDays && !g_ecbWarned && g_ecbLast < TimeCurrent() + 60 * 86400)
        {
         g_ecbWarned = true;
         Notify(StringFormat("IABot_Scalper %s : liste des decisions BCE epuisee le %s ; ajouter les dates suivantes dans InpEcbExtraDates",
                             _Symbol, TimeToString(g_ecbLast, TIME_DATE)));
        }
      // pic provisoire tant que le solde n'est pas explique par l'historique : pas de drawdown affiche
      double eqNow = AccountInfoDouble(ACCOUNT_EQUITY);
      double ddNow = (g_peakEquity > 0.0) ? MathMax((g_peakEquity - eqNow) / g_peakEquity * 100.0, 0.0) : 0.0;
      Push(StringFormat("IABot_Scalper %s : equity %.2f, DD %s, %s", _Symbol, eqNow,
                        (g_histGap != 0.0) ? "en attente (solde et historique ecartes)" : StringFormat("%.2f%%", ddNow),
                        g_halted ? "ARRETE" : "actif"));
     }
  }

void OnTick()
  {
   if(!InitAccountState() || g_passive || ContextChanged())
      return;
   datetime bar = iTime(_Symbol, PERIOD_M1, 0);
   if(bar == 0)
      return;
   if(bar == g_lastBarTime)
     {
      // entre deux minutes, reel : seule la sortie d'urgence d'une position sans stop chez le courtier est controlee,
      // a chaque cotation, comme le ferait le stop (un essai par minute et par module ; nouvel essai a la minute)
      if(g_noStopSeen > 0)
         for(int k = 0; k < MAX_MODULES; k++)
           {
            if(g_urgTry[k] == bar || g_st[k].ticket == 0 || !StopBreached(g_st[k].ticket, g_st[k].stopPrice))
               continue;
            g_urgTry[k] = bar;
            EmergencyExit(k);
           }
      return;
     }
   g_lastBarTime = bar;
   datetime utcNow = ServerToUtc(bar);   // ouverture de la barre courante = cloture de la precedente
   if(g_firstBarUtc == 0)
      g_firstBarUtc = utcNow;
   SyncModuleTickets();
   AdoptOrphans();
   CheckDrawdown();
   // toutes les sorties avant toute entree (une jambe sort quand l'autre entre), aussi pendant l'arret de securite :
   // stop repose s'il manque, sortie d'urgence si le prix a franchi le stop voulu (l'arret ne ferme rien avant 330 s)
   for(int k = 0; k < MAX_MODULES; k++)
      ModuleExit(k, utcNow);
   if(g_halted)
      HaltCloseRetry();
   else
     {
      // chaque module refait le controle du drawdown a son heure d'entree et journalise le motif d'un refus
      for(int m = 0; m < MAX_MODULES; m++)
         ModuleEntry(m, utcNow);
     }
   // positions sans stop chez le courtier, comptees apres les entrees de la minute (sortie d'urgence entre deux
   // minutes, message d'arret de l'EA apres un changement de compte)
   if(!g_isTester)
      g_noStopSeen = CountMyPositionsNoStop();
   UpdatePanel(utcNow);
  }

double OnTester()
  {
   ExportTrades();
   return RobustScore(100.0);
  }
//+------------------------------------------------------------------+
