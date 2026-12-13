//+------------------------------------------------------------------+
//| IABot_Scalper.mq5                                                |
//| Expert Advisor intraday a fenetres horaires (heure locale des     |
//| places financieres), risque fixe par trade, garde-fous en dur.    |
//| v2.00 : benchmark europeen (BCE), jours BCE et TARGET exclus,     |
//| ancre datee, aucun ordre a 08:30 New York, commission notionnelle.|
//| v2.01 : suivi en reel (export quotidien des trades, cotes et prix |
//| executes au journal), journal ajoute en fin de fichier.           |
//| Fichier autonome (aucun include) : execution par OrderSend brut.  |
//| Code en ASCII pur.                                                |
//+------------------------------------------------------------------+
#property copyright   "IABot"
#property version     "2.01"
#property description "IABot_Scalper : modules intraday a heures fixes (New York, Londres, Francfort, Tokyo)."
#property description "Defaut : vente EURUSD 13:45-14:00 Francfort avant le benchmark BCE (candidat C6, NON VALIDE)."
#property description "Stop loss obligatoire, risque en % du capital, perte du jour et drawdown plafonnes."
#property description "Ne cloture jamais volontairement une position de moins de 5 minutes (contrat UE)."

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
input string InpEcbExtraDates        = "";     // Dates BCE supplementaires "AAAA.MM.JJ;AAAA.MM.JJ" (au-dela de la liste integree)
input bool   InpEcbLiveCalendar      = true;   // En reel : verifier aussi le calendrier economique MT5 (decision BCE du jour)
input bool   InpSkipTargetHolidays   = true;   // Pas d'entree les jours feries TARGET (Vendredi saint, lundi de Paques, 1er mai, 25-26/12, 1/1)
input bool   InpBenchmarkAnchorRule  = true;   // Avant le 01/07/2016 : heures de Francfort +15 min (benchmark 14:15 -> 14:00), backtests longs
input int    InpAvoidNyMinute        = 510;    // Aucun ordre a cette minute de New York (510 = 08:30 ; -1 = desactive)

input group "=== Horloge du serveur ==="
input int           InpServerUtcWinter = 2;       // Decalage UTC du serveur en hiver (Fusion Markets : 2)
input ENUM_DST_RULE InpServerDst       = DST_US;  // Regle d'heure d'ete du serveur (Fusion Markets : US)

input group "=== Execution ==="
input long   InpMagic           = 26120101;        // Numero magique (unique par graphique)
input int    InpDeviationPoints = 50;              // Glissement max accepte (points)
input int    InpMinHoldSec      = 330;             // Duree min avant toute cloture volontaire (s, >= 300)
input string InpComment         = "IABot_Scalper"; // Commentaire des ordres

input group "=== Securite et journal ==="
input bool   InpResetHalt    = false;  // Rearmer apres un arret de securite (remettre a false ensuite)
input bool   InpLogDecisions = true;   // Journal CSV des decisions (dossier commun)
input bool   InpNotify       = true;   // Notifications push (arrets, erreurs, bilan)

//+------------------------------------------------------------------+
//| Constantes et etat                                                |
//+------------------------------------------------------------------+
#define MAX_MODULES 2
#define MAX_NEWS    4000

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
   double            sigma;         // ecart-type des rendements de la fenetre (fraction)
   int               sigmaCount;
  };

ModuleCfg   g_mod[MAX_MODULES];
ModuleState g_st[MAX_MODULES];

bool     g_isTester = false;
bool     g_hedging = true;
ENUM_ORDER_TYPE_FILLING g_filling = ORDER_FILLING_FOK;
datetime g_lastBarTime = 0;
datetime g_newsUtc[];
int      g_newsCount = 0;
datetime g_newsLoadedUntil = 0;
int      g_logHandle = INVALID_HANDLE;
double   g_peakEquity = 0.0;
bool     g_halted = false;
datetime g_lastDailyReport = 0;
bool     g_exportPending = false;  // reel : export des trades a faire (cloture detectee)
string   g_status = "";
datetime g_ecb[];                 // jours (minuit) de decision BCE, heure de Francfort
int      g_ecbCount = 0;
datetime g_ecbLast = 0;
datetime g_anchorSwitch = 0;      // 2016-07-01 : bascule du benchmark de 14:15 a 14:00 (Francfort)

//+------------------------------------------------------------------+
//| Outils de chaines et de nombres                                   |
//+------------------------------------------------------------------+
string Key(const string suffix)
  {
   return StringFormat("IABotScalper_%I64d_%s", InpMagic, suffix);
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
void LogOpen()
  {
   if(!InpLogDecisions || MQLInfoInteger(MQL_OPTIMIZATION))
      return;
   string name = StringFormat("IABot_Scalper_%s_%I64d_log.csv", _Symbol, InpMagic);
   // testeur : journal neuf a chaque passe. Reel : ajout en fin de fichier (FILE_READ|FILE_WRITE ouvre au debut
   // sans tronquer : sans FileSeek, un redemarrage ecraserait le debut du journal)
   int flags = FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ;
   if(!g_isTester)
      flags |= FILE_READ;
   g_logHandle = FileOpen(name, flags, ',');
   if(g_logHandle == INVALID_HANDLE)
     {
      PrintFormat("IABot_Scalper: journal CSV impossible (erreur %d)", GetLastError());
      return;
     }
   if(!FileSeek(g_logHandle, 0, SEEK_END))
     {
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
   if(g_logHandle == INVALID_HANDLE)
      return;
   datetime now = TimeCurrent();
   string d = detail;
   StringReplace(d, ",", ";");   // le detail reste une seule colonne du CSV
   FileWrite(g_logHandle, TimeToString(now, TIME_DATE | TIME_SECONDS),
             TimeToString(ServerToUtc(now), TIME_DATE | TIME_SECONDS), event, IntegerToString(module), d);
   FileFlush(g_logHandle);
  }

void Notify(const string msg)
  {
   Print(msg);
   if(InpNotify && !g_isTester)
      SendNotification(msg);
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

// module d'une position, lu dans son commentaire "<InpComment>|M<k>"
int ModuleOfComment(const string comment)
  {
   int p = StringFind(comment, "|M");
   if(p < 0)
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
      PrintFormat("IABot_Scalper: echec %s (envoye=%s) retcode=%u (%s) erreur=%d", what, (sent ? "oui" : "non"),
                  rc, res.comment, GetLastError());
      LogDecision("ERREUR_ORDRE", module, StringFormat("%s retcode=%u", what, rc));
      return false;
     }
   PrintFormat("IABot_Scalper: echec %s apres plusieurs tentatives, retcode=%u", what, res.retcode);
   LogDecision("ERREUR_ORDRE", module, StringFormat("%s retcode=%u (tentatives epuisees)", what, res.retcode));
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

ulong OpenModule(const int module, const int dir, const double stopDist)
  {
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
   double fill = DealPrice(res);
   ulong tk2 = FindModulePosition(module, before);
   // cotes au moment de la decision et prix execute : outils/surveillance.py en deduit le cout reel
   LogDecision("ENTREE", module, StringFormat("sens=%s lots=%s bid=%s ask=%s prix_execute=%s stop=%s risque_pct=%.2f",
               (dir > 0 ? "ACHAT" : "VENTE"), DoubleToString(lots, VolumeDigits()), DoubleToString(tk.bid, SymDigits()),
               DoubleToString(tk.ask, SymDigits()), DoubleToString(fill, SymDigits()), DoubleToString(sl, SymDigits()),
               InpRiskPct));
   return tk2;
  }

// age d'une position en secondes
long PositionAgeSec(const ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
      return -1;
   return (long)(TimeCurrent() - (datetime)PositionGetInteger(POSITION_TIME));
  }

// fermeture volontaire : refusee avant InpMinHoldSec sauf urgence (arret de securite)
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
   ENUM_POSITION_TYPE ptype = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
   int module = ModuleOfComment(PositionGetString(POSITION_COMMENT));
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
   bool ok = SendWithRetry(req, res, "cloture (" + reason + ")", module);
   if(ok)
     {
      g_exportPending = true;
      LogDecision("SORTIE", module, StringFormat("%s sens=%s bid=%s ask=%s prix_execute=%s", reason,
                  (req.type == ORDER_TYPE_BUY ? "ACHAT" : "VENTE"), DoubleToString(tk.bid, SymDigits()),
                  DoubleToString(tk.ask, SymDigits()), DoubleToString(DealPrice(res), SymDigits())));
     }
   return ok;
  }

void CloseAllMine(const string reason, const bool emergency)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk > 0 && IsMyPosition(tk))
         CloseTicket(tk, reason, emergency);
     }
  }

//+------------------------------------------------------------------+
//| Garde-fous : drawdown depuis le pic, perte du jour, nb de trades  |
//+------------------------------------------------------------------+
void Halt(const string reason)
  {
   g_halted = true;
   GlobalVariableSet(Key("halt"), (double)TimeCurrent());
   CloseAllMine("arret de securite : " + reason, true);
   LogDecision("ARRET", -1, reason);
   Notify(StringFormat("IABot_Scalper %s ARRET DE SECURITE : %s (rearmement manuel : InpResetHalt=true)", _Symbol, reason));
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
   if(!HistorySelect(from, TimeCurrent() + 60))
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

// verifie le drawdown max (arret definitif) ; rend false si l'EA est arrete
bool CheckDrawdown()
  {
   if(g_halted)
      return false;
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > g_peakEquity)
     {
      g_peakEquity = eq;
      GlobalVariableSet(Key("peak"), g_peakEquity);
     }
   if(g_peakEquity > 0.0 && (g_peakEquity - eq) / g_peakEquity * 100.0 >= InpMaxDDPct)
     {
      Halt(StringFormat("drawdown %.1f%% >= %.1f%%", (g_peakEquity - eq) / g_peakEquity * 100.0, InpMaxDDPct));
      return false;
     }
   return true;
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

void AddEcbDates(const string list)
  {
   string parts[];
   int n = StringSplit(list, ';', parts);
   for(int i = 0; i < n; i++)
     {
      string p = parts[i];
      StringTrimLeft(p);
      StringTrimRight(p);
      if(StringLen(p) < 8)
         continue;
      datetime t = StringToTime(p);
      if(t <= 0)
        {
         PrintFormat("IABot_Scalper: date BCE ignoree (format AAAA.MM.JJ attendu) : %s", p);
         continue;
        }
      t = DayStart(t);
      if(g_ecbCount >= ArraySize(g_ecb))
         ArrayResize(g_ecb, g_ecbCount + 64);
      g_ecb[g_ecbCount] = t;
      g_ecbCount++;
      if(t > g_ecbLast)
         g_ecbLast = t;
     }
  }

void LoadEcbDates()
  {
   g_ecbCount = 0;
   g_ecbLast = 0;
   ArrayResize(g_ecb, 0);
   AddEcbDates(EcbBuiltinDates());
   AddEcbDates(InpEcbExtraDates);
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
      return false;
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
         g_st[k].ticket = 0;
         g_exportPending = true;
        }
     }
  }

// sortie a l'heure prevue (jamais avant la duree minimale), meme si le module a ete desactive depuis l'entree
void ModuleExit(const int k, const datetime utcNow)
  {
   if(g_st[k].ticket == 0)
      return;
   if(utcNow >= g_st[k].plannedExitUtc)
     {
      if(CloseTicket(g_st[k].ticket, "heure de sortie du module", false))
         g_st[k].ticket = 0;
     }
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
   if(MinuteOfDay(local) != inMin)
      return;
   datetime day = DayStart(local);
   if(g_st[k].lastEntryDay == day)
      return;
   if(!DayAllowed(g_mod[k].days, local))
      return;
   g_st[k].lastEntryDay = day;
   string why = "";
   if(g_halted || !CheckDrawdown())
     {
      LogDecision("REFUS", k, "EA arrete (securite)");
      return;
     }
   if(!TradingPermitted(why) || !DailyLimitsOk(why) || !SpreadOk(why))
     {
      LogDecision("REFUS", k, why);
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
   if(!g_hedging && CountMyPositions() > 0)
     {
      LogDecision("REFUS", k, "compte netting : une position de l'EA est deja ouverte");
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
   double price = iClose(_Symbol, PERIOD_M1, 1);
   double stopDist = g_mod[k].stopSigma * g_st[k].sigma * price;
   ulong tk = OpenModule(k, g_mod[k].dir, stopDist);
   if(tk > 0)
     {
      g_st[k].ticket = tk;
      long minExit = (long)utcNow + InpMinHoldSec;
      g_st[k].plannedExitUtc = (datetime)MathMax((long)exitUtc, minExit);
     }
  }

//+------------------------------------------------------------------+
//| Reprise apres redemarrage : positions existantes de l'EA          |
//+------------------------------------------------------------------+
void RestoreState()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !IsMyPosition(tk))
         continue;
      int k = ModuleOfComment(PositionGetString(POSITION_COMMENT));
      if(k < 0)
         continue;
      g_st[k].ticket = tk;
      datetime openUtc = ServerToUtc((datetime)PositionGetInteger(POSITION_TIME));
      int inMin = 0;
      int outMin = 0;
      datetime tIn = 0;
      datetime tOut = 0;
      ModuleInstants(k, UtcToZone(g_mod[k].entryZone, openUtc), inMin, outMin, tIn, tOut);
      // sortie prevue du jour d'ouverture ; si elle est deja passee (ouverture anormale), sortie apres la duree minimale
      datetime exitUtc = (datetime)MathMax((long)tOut, (long)openUtc + InpMinHoldSec);
      g_st[k].plannedExitUtc = exitUtc;
      g_st[k].lastEntryDay = DayStart(UtcToZone(g_mod[k].entryZone, openUtc));
      PrintFormat("IABot_Scalper: position #%I64u du module %d reprise, sortie prevue %s UTC", tk, k + 1,
                  TimeToString(exitUtc, TIME_DATE | TIME_MINUTES));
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
   return LoadModules();
  }

//+------------------------------------------------------------------+
//| Export des trades pour validation.py (dossier commun)             |
//+------------------------------------------------------------------+
void ExportTrades()
  {
   if(MQLInfoInteger(MQL_OPTIMIZATION) || !HistorySelect(0, TimeCurrent() + 86400))
      return;
   string name = StringFormat("IABot_Scalper_%s_%I64d_trades.csv", _Symbol, InpMagic);
   int h = FileOpen(name, FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ',');
   if(h == INVALID_HANDLE)
     {
      PrintFormat("IABot_Scalper: export des trades impossible (erreur %d)", GetLastError());
      return;
     }
   // 7 premieres colonnes : format de outils/validation.py ; suivantes : suivi (R = net_pnl / risk_money)
   FileWrite(h, "close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl",
             "open_time", "open_price", "close_price", "init_sl", "risk_money", "exit_reason");
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || HistoryDealGetInteger(tk, DEAL_MAGIC) != InpMagic)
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
         comm += HistoryDealGetDouble(tj, DEAL_COMMISSION) + HistoryDealGetDouble(tj, DEAL_FEE);
         swp += HistoryDealGetDouble(tj, DEAL_SWAP);
         tIn = (datetime)HistoryDealGetInteger(tj, DEAL_TIME);
         pIn = HistoryDealGetDouble(tj, DEAL_PRICE);
         slIn = HistoryDealGetDouble(tj, DEAL_SL);
         break;
        }
      // risque initial : perte au stop initial + commission estimee (meme calcul que le dimensionnement)
      double risk = 0.0;
      if(pIn > 0.0 && slIn > 0.0)
         risk = LossPerLot(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, pIn, slIn) * vol;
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
   double dd = (g_peakEquity > 0.0) ? (g_peakEquity - AccountInfoDouble(ACCOUNT_EQUITY)) / g_peakEquity * 100.0 : 0.0;
   s += StringFormat("Risque %.2f%% | DD depuis le pic %.2f%% (max %.1f%%)", InpRiskPct, dd, InpMaxDDPct);
   Comment(s);
  }

//+------------------------------------------------------------------+
//| Gestionnaires                                                     |
//+------------------------------------------------------------------+
int OnInit()
  {
   g_isTester = (MQLInfoInteger(MQL_TESTER) != 0);
   g_anchorSwitch = MakeUtc(2016, 7, 1, 0);
   if(!ValidateInputs())
      return INIT_PARAMETERS_INCORRECT;
   LoadEcbDates();
   PrintFormat("IABot_Scalper: %d dates de decision BCE chargees (derniere : %s)", g_ecbCount,
               TimeToString(g_ecbLast, TIME_DATE));
   if(!g_isTester && InpSkipEcbDays && g_ecbLast < TimeCurrent() + 60 * 86400)
      Print("IABot_Scalper: ATTENTION liste des decisions BCE bientot epuisee : ajouter les dates suivantes dans ",
            "InpEcbExtraDates (le calendrier MT5 sert de secours si InpEcbLiveCalendar = true)");
   g_filling = DetectFilling();
   if(InpResetHalt || g_isTester)
     {
      GlobalVariableDel(Key("halt"));
      GlobalVariableDel(Key("peak"));
      if(InpResetHalt && !g_isTester)
         Print("IABot_Scalper: arret de securite rearme. Remettre InpResetHalt a false.");
     }
   g_halted = GlobalVariableCheck(Key("halt"));
   double stored = GlobalVariableCheck(Key("peak")) ? GlobalVariableGet(Key("peak")) : 0.0;
   g_peakEquity = MathMax(stored, AccountInfoDouble(ACCOUNT_EQUITY));
   GlobalVariableSet(Key("peak"), g_peakEquity);
   g_hedging = (AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   if(!g_hedging)
      Print("IABot_Scalper: compte en netting : une seule position de l'EA a la fois (les autres entrees sont refusees)");
   if(!g_isTester)
     {
      int live = (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
      int rule = ServerOffsetSec(TimeGMT()) / 3600;
      if(live != rule)
         PrintFormat("IABot_Scalper: ATTENTION serveur a UTC%+d mais la regle donne UTC%+d : verifier InpServerUtcWinter/InpServerDst",
                     live, rule);
     }
   if(g_isTester && InpNewsFilter)
      LoadNewsFile();
   LogOpen();
   RestoreState();
   EventSetTimer(60);
   PrintFormat("IABot_Scalper: pret sur %s (risque %.2f%%, DD max %.1f%%, perte du jour max %.1f%%)", _Symbol,
               InpRiskPct, InpMaxDDPct, InpMaxDailyLossPct);
   if(g_halted)
      Print("IABot_Scalper: EA en ARRET DE SECURITE (rearmement : InpResetHalt=true)");
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(!g_isTester)
      ExportTrades();
   if(g_logHandle != INVALID_HANDLE)
     {
      FileClose(g_logHandle);
      g_logHandle = INVALID_HANDLE;
     }
   if(!g_isTester)
      Comment("");
   if(reason < 0)
      Print("IABot_Scalper: arret");
  }

void OnTimer()
  {
   CheckDrawdown();
   if(g_isTester)
      return;   // testeur : export unique dans OnTester
   // reel : export des trades (dossier commun, lu par outils/surveillance.py) apres chaque cloture et chaque jour,
   // bilan quotidien a partir de 00:05 serveur
   datetime d = ServerDayStart();
   bool newDay = (d != g_lastDailyReport && MinuteOfDay(TimeCurrent()) >= 5);
   if(g_exportPending || newDay)
     {
      ExportTrades();
      g_exportPending = false;
     }
   if(newDay)
     {
      g_lastDailyReport = d;
      if(InpNotify)
         SendNotification(StringFormat("IABot_Scalper %s : equity %.2f, DD %.2f%%, %s", _Symbol,
                          AccountInfoDouble(ACCOUNT_EQUITY),
                          g_peakEquity > 0.0 ? (g_peakEquity - AccountInfoDouble(ACCOUNT_EQUITY)) / g_peakEquity * 100.0 : 0.0,
                          g_halted ? "ARRETE" : "actif"));
     }
  }

void OnTick()
  {
   datetime bar = iTime(_Symbol, PERIOD_M1, 0);
   if(bar == 0 || bar == g_lastBarTime)
      return;
   g_lastBarTime = bar;
   datetime utcNow = ServerToUtc(bar);   // ouverture de la barre courante = cloture de la precedente
   if(!CheckDrawdown())
      return;
   SyncModuleTickets();
   for(int k = 0; k < MAX_MODULES; k++)
      ModuleExit(k, utcNow);       // toutes les sorties avant toute entree (une jambe sort quand l'autre entre)
   for(int m = 0; m < MAX_MODULES; m++)
      ModuleEntry(m, utcNow);
   UpdatePanel(utcNow);
  }

double OnTester()
  {
   ExportTrades();
   return RobustScore(100.0);
  }
//+------------------------------------------------------------------+
