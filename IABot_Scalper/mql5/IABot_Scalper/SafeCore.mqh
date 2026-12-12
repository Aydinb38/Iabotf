//+------------------------------------------------------------------+
//| SafeCore.mqh - execution et risque robustes                      |
//| Usage : remplir g_cfg dans OnInit, puis appeler SafeInit().       |
//+------------------------------------------------------------------+
#include <Trade\Trade.mqh>

struct SafeConfig
  {
   int               magic;            // identifiant unique de l'EA
   double            riskPct;          // risque par trade, % du capital
   double            maxDailyLossPct;  // perte du jour max (%) -> pause jusqu'au lendemain
   double            maxDdPct;         // drawdown max depuis le pic (%) -> arret definitif
   double            commissionLotRT;  // commission aller-retour par lot (devise du compte)
   double            maxLots;          // plafond de volume
   int               maxSpreadPts;     // spread max en points
   int               maxDeviationPts;  // slippage max en points
   int               serverUtcWinter;  // decalage UTC du serveur en hiver (IC Markets : 2)
  };

SafeConfig g_cfg;
CTrade     g_trade;

//--- Heure : serveurs "cloture New York" = UTC+2 en hiver, UTC+3 pendant l'heure d'ete US
int NthSunday(const int year, const int month, const int n)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = year;
   d.mon  = month;
   d.day  = 1;
   MqlDateTime f;
   TimeToStruct(StructToTime(d), f);
   return 1 + (7 - f.day_of_week) % 7 + 7 * (n - 1);
  }

int LastSunday(const int year, const int month)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year = (month == 12) ? year + 1 : year;
   d.mon  = (month == 12) ? 1 : month + 1;
   d.day  = 1;
   MqlDateTime l;
   TimeToStruct((datetime)(StructToTime(d) - 86400), l);
   return l.day - l.day_of_week;
  }

bool UsDstActive(const datetime t)
  {
   MqlDateTime s;
   TimeToStruct(t, s);
   if(s.mon < 3 || s.mon > 11) return false;
   if(s.mon > 3 && s.mon < 11) return true;
   if(s.mon == 3) return s.day >= NthSunday(s.year, 3, 2);
   return s.day < NthSunday(s.year, 11, 1);
  }

datetime ServerToUtc(const datetime server)
  {
   return (datetime)(server - (g_cfg.serverUtcWinter + (UsDstActive(server) ? 1 : 0)) * 3600);
  }

int LondonHour(const datetime server)
  {
   const datetime utc = ServerToUtc(server);
   MqlDateTime s;
   TimeToStruct(utc, s);
   bool bst = (s.mon > 3 && s.mon < 10);
   if(s.mon == 3)
     {
      const int ls = LastSunday(s.year, 3);
      bst = (s.day > ls || (s.day == ls && s.hour >= 1));
     }
   if(s.mon == 10)
     {
      const int ls = LastSunday(s.year, 10);
      bst = (s.day < ls || (s.day == ls && s.hour < 1));
     }
   MqlDateTime l;
   TimeToStruct((datetime)(utc + (bst ? 3600 : 0)), l);
   return l.hour;
  }

//--- Initialisation
string SafeKey(const string suffix)
  {
   return StringFormat("%s_%d_%s", MQLInfoString(MQL_PROGRAM_NAME), g_cfg.magic, suffix);
  }

bool SafeInit(const bool resetHalt)
  {
   g_trade.SetExpertMagicNumber((ulong)g_cfg.magic);
   g_trade.SetDeviationInPoints((ulong)g_cfg.maxDeviationPts);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol)) Print("Mode de remplissage non determine pour ", _Symbol);
   g_trade.SetMarginMode();
   g_trade.LogLevel(LOG_LEVEL_ERRORS);
   if(resetHalt || MQLInfoInteger(MQL_TESTER))   // etat propre a chaque passe du testeur
     {
      GlobalVariableDel(SafeKey("halt"));
      GlobalVariableDel(SafeKey("peak"));
      if(resetHalt) Print("Arret de securite rearme : remettre le parametre de rearmement a false.");
     }
   PrintFormat("Dossier commun des exports : %s\\Files", TerminalInfoString(TERMINAL_COMMONDATA_PATH));
   if(!MQLInfoInteger(MQL_TESTER))
     {
      const int live = (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
      const int rule = g_cfg.serverUtcWinter + (UsDstActive(TimeTradeServer()) ? 1 : 0);
      if(live != rule)
         PrintFormat("ATTENTION : serveur a UTC%+d mais la regle donne UTC%+d - verifier serverUtcWinter", live, rule);
     }
   return g_cfg.magic > 0 && g_cfg.riskPct > 0.0 && g_cfg.riskPct <= 2.0 && g_cfg.maxDdPct > 0.0
          && g_cfg.maxDailyLossPct > 0.0 && g_cfg.maxSpreadPts > 0 && g_cfg.maxLots > 0.0;
  }

//--- Volumes et prix
int VolumeDigits(const double step)
  {
   int d = 0;
   double s = step;
   while(d < 8 && MathAbs(s - MathRound(s)) > 1e-8)
     {
      s *= 10.0;
      d++;
     }
   return d;
  }

double NormPrice(const double p)
  {
   const double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   return NormalizeDouble(ts > 0.0 ? MathRound(p / ts) * ts : p, _Digits);
  }

double VolumeForRisk(const ENUM_ORDER_TYPE type, const double entry, const double sl)
  {
   const double capital = MathMin(AccountInfoDouble(ACCOUNT_EQUITY), AccountInfoDouble(ACCOUNT_BALANCE));
   double pnl = 0.0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, sl, pnl) || pnl >= 0.0) return 0.0;
   const double lossPerLot = -pnl + g_cfg.commissionLotRT;
   const double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   const double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = MathMin(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), g_cfg.maxLots);
   const double vlim = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_LIMIT);
   if(vlim > 0.0) vmax = MathMin(vmax, vlim);
   if(step <= 0.0) return 0.0;
   const double lots = MathFloor(capital * g_cfg.riskPct / 100.0 / lossPerLot / step + 1e-9) * step;
   if(lots < vmin) return 0.0;   // ne jamais forcer le lot minimum : le risque depasserait la limite
   return NormalizeDouble(MathMin(lots, vmax), VolumeDigits(step));
  }

//--- Controles avant envoi
bool IsNewBar(const ENUM_TIMEFRAMES tf)   // une seule unite de temps par EA (variable statique)
  {
   static datetime last = 0;
   const datetime t = iTime(_Symbol, tf, 0);
   if(t == 0 || t == last) return false;
   last = t;
   return true;
  }

bool TradingPermitted()
  {
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED)) return false;
   if(!AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT)) return false;
   return SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE) == SYMBOL_TRADE_MODE_FULL;
  }

bool SpreadOk()
  {
   MqlTick t;
   return SymbolInfoTick(_Symbol, t) && (t.ask - t.bid) <= g_cfg.maxSpreadPts * _Point;
  }

bool StopsOk(const ENUM_ORDER_TYPE type, const double sl, const double tp)
  {
   MqlTick t;
   if(!SymbolInfoTick(_Symbol, t) || sl <= 0.0) return false;   // stop loss obligatoire
   const double minDist = (double)(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point;
   if(type == ORDER_TYPE_BUY)
      return sl < t.bid - minDist && (tp <= 0.0 || tp > t.bid + minDist);
   return sl > t.ask + minDist && (tp <= 0.0 || tp < t.ask - minDist);
  }

bool CanModify(const ulong ticket)   // respecte le freeze level avant de deplacer SL/TP
  {
   if(!PositionSelectByTicket(ticket)) return false;
   const double freeze = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL) * _Point;
   if(freeze <= 0.0) return true;
   MqlTick t;
   if(!SymbolInfoTick(_Symbol, t)) return false;
   const bool isBuy = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
   const double ref = isBuy ? t.bid : t.ask;
   const double sl = PositionGetDouble(POSITION_SL);
   const double tp = PositionGetDouble(POSITION_TP);
   return (sl <= 0.0 || MathAbs(ref - sl) > freeze) && (tp <= 0.0 || MathAbs(ref - tp) > freeze);
  }

int MyPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      const ulong tk = PositionGetTicket(i);
      if(tk > 0 && PositionGetInteger(POSITION_MAGIC) == g_cfg.magic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         n++;
     }
   return n;
  }

//--- Ouverture : SL obligatoire, volume par le risque, nouvel essai seulement si le prix a bouge
bool OpenMarket(const ENUM_ORDER_TYPE type, const double slDist, const double tpDist, const string tag)
  {
   for(int attempt = 0; attempt < 3; attempt++)
     {
      MqlTick t;
      if(!SymbolInfoTick(_Symbol, t)) return false;
      const bool buy = (type == ORDER_TYPE_BUY);
      const double price = buy ? t.ask : t.bid;
      const double sl = NormPrice(buy ? price - slDist : price + slDist);
      const double tp = (tpDist > 0.0) ? NormPrice(buy ? price + tpDist : price - tpDist) : 0.0;
      if(!StopsOk(type, sl, tp))
        {
         Print("Trade annule : SL/TP absents ou trop proches");
         return false;
        }
      const double lots = VolumeForRisk(type, price, sl);
      double margin = 0.0;
      if(lots <= 0.0 || !OrderCalcMargin(type, _Symbol, lots, price, margin)
         || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.5)
        {
         Print("Trade annule : volume ou marge insuffisants pour le risque demande");
         return false;
        }
      const bool sent = buy ? g_trade.Buy(lots, _Symbol, price, sl, tp, tag)
                            : g_trade.Sell(lots, _Symbol, price, sl, tp, tag);
      const uint rc = g_trade.ResultRetcode();
      if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL || rc == TRADE_RETCODE_PLACED))
         return true;
      if(rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED || rc == TRADE_RETCODE_PRICE_OFF)
        {
         Sleep(300);
         continue;
        }
      PrintFormat("Ordre refuse : %u (%s)", rc, g_trade.ResultRetcodeDescription());
      return false;   // jamais de renvoi aveugle : apres un timeout, la position existe peut-etre deja
     }
   return false;
  }

//--- Garde-fous : perte du jour (pause jusqu'au lendemain) et drawdown max (arret definitif)
void SafeCloseAll()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      const ulong tk = PositionGetTicket(i);
      if(tk > 0 && PositionGetInteger(POSITION_MAGIC) == g_cfg.magic)
         if(!g_trade.PositionClose(tk))
            PrintFormat("Fermeture impossible #%I64u : %u", tk, g_trade.ResultRetcode());
     }
  }

void SafeHalt(const string reason)
  {
   GlobalVariableSet(SafeKey("halt"), (double)TimeCurrent());
   SafeCloseAll();
   const string msg = StringFormat("%s %s ARRET DE SECURITE : %s", MQLInfoString(MQL_PROGRAM_NAME), _Symbol, reason);
   Print(msg);
   if(!MQLInfoInteger(MQL_TESTER)) SendNotification(msg);
  }

bool RiskGuardOk()
  {
   if(GlobalVariableCheck(SafeKey("halt"))) return false;
   const double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double peak = GlobalVariableCheck(SafeKey("peak")) ? GlobalVariableGet(SafeKey("peak")) : 0.0;
   if(eq > peak)
     {
      peak = eq;
      GlobalVariableSet(SafeKey("peak"), peak);
     }
   if(peak > 0.0 && (peak - eq) / peak * 100.0 >= g_cfg.maxDdPct)
     {
      SafeHalt("drawdown maximal atteint");
      return false;
     }
   MqlDateTime d;
   TimeToStruct(TimeCurrent(), d);
   d.hour = 0;
   d.min  = 0;
   d.sec  = 0;
   double closed = 0.0, floating = 0.0;
   if(HistorySelect(StructToTime(d), TimeCurrent() + 60))
      for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
        {
         const ulong tk = HistoryDealGetTicket(i);
         if(tk == 0 || HistoryDealGetInteger(tk, DEAL_MAGIC) != g_cfg.magic) continue;
         closed += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION)
                   + HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
        }
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      const ulong tk = PositionGetTicket(i);
      if(tk > 0 && PositionGetInteger(POSITION_MAGIC) == g_cfg.magic)
         floating += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   const double dayStart = AccountInfoDouble(ACCOUNT_BALANCE) - closed;
   if(dayStart <= 0.0) return false;
   return -(closed + floating) / dayStart * 100.0 < g_cfg.maxDailyLossPct;
  }

//--- Testeur : export des trades (dossier commun) et critere d'optimisation robuste
void ExportTrades()
  {
   if(MQLInfoInteger(MQL_OPTIMIZATION) || !HistorySelect(0, TimeCurrent())) return;
   long     pid[];
   datetime tOut[];
   double   vol[];
   double   gross[];
   double   comm[];
   double   swp[];
   int      dir[];
   const int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      const ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || HistoryDealGetInteger(tk, DEAL_MAGIC) != g_cfg.magic) continue;
      const long id = HistoryDealGetInteger(tk, DEAL_POSITION_ID);
      int k = ArraySize(pid) - 1;
      while(k >= 0 && pid[k] != id) k--;
      if(k < 0)
        {
         k = ArraySize(pid);
         ArrayResize(pid, k + 1);
         ArrayResize(tOut, k + 1);
         ArrayResize(vol, k + 1);
         ArrayResize(gross, k + 1);
         ArrayResize(comm, k + 1);
         ArrayResize(swp, k + 1);
         ArrayResize(dir, k + 1);
         pid[k] = id; tOut[k] = 0; vol[k] = 0.0; gross[k] = 0.0; comm[k] = 0.0; swp[k] = 0.0; dir[k] = 0;
        }
      gross[k] += HistoryDealGetDouble(tk, DEAL_PROFIT);
      comm[k]  += HistoryDealGetDouble(tk, DEAL_COMMISSION) + HistoryDealGetDouble(tk, DEAL_FEE);
      swp[k]   += HistoryDealGetDouble(tk, DEAL_SWAP);
      if(HistoryDealGetInteger(tk, DEAL_ENTRY) == DEAL_ENTRY_IN)
        {
         vol[k] = HistoryDealGetDouble(tk, DEAL_VOLUME);
         dir[k] = (HistoryDealGetInteger(tk, DEAL_TYPE) == DEAL_TYPE_BUY) ? 1 : -1;
        }
      else
         tOut[k] = (datetime)HistoryDealGetInteger(tk, DEAL_TIME);
     }
   const string name = StringFormat("%s_%s_trades.csv", MQLInfoString(MQL_PROGRAM_NAME), _Symbol);
   const int h = FileOpen(name, FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ',');
   if(h == INVALID_HANDLE)
     {
      PrintFormat("Export des trades impossible (erreur %d)", GetLastError());
      return;
     }
   FileWrite(h, "close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl");
   for(int k = 0; k < ArraySize(pid); k++)
      if(tOut[k] > 0)
         FileWrite(h, TimeToString(tOut[k], TIME_DATE | TIME_SECONDS), dir[k], DoubleToString(vol[k], 2),
                   DoubleToString(gross[k], 2), DoubleToString(comm[k], 2), DoubleToString(swp[k], 2),
                   DoubleToString(gross[k] + comm[k] + swp[k], 2));
   FileClose(h);
  }

double RobustScore(const double minTrades)   // rendement / drawdown, PF plafonne, penalite si peu de trades
  {
   const double trades = TesterStatistics(STAT_TRADES);
   const double profit = TesterStatistics(STAT_PROFIT);
   if(trades < minTrades || profit <= 0.0) return 0.0;
   const double ret = profit / TesterStatistics(STAT_INITIAL_DEPOSIT) * 100.0;
   const double dd  = MathMax(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1.0);
   const double pf  = MathMin(TesterStatistics(STAT_PROFIT_FACTOR), 3.0);
   return ret / dd * pf * MathSqrt(MathMin(trades / minTrades, 4.0));
  }

//--- Exemple d'utilisation dans <NomBot>.mq5 :
// #include "SafeCore.mqh"
// int OnInit()
//   {
//    g_cfg.magic = InpMagic; g_cfg.riskPct = InpRiskPct; /* ... remplir tous les champs ... */
//    if(!SafeInit(InpResetHalt)) return INIT_PARAMETERS_INCORRECT;
//    EventSetTimer(60);
//    return INIT_SUCCEEDED;
//   }
// void OnDeinit(const int reason) { EventKillTimer(); /* IndicatorRelease(...) */ }
// void OnTimer() { RiskGuardOk(); }   // le drawdown max est surveille meme sans signal
// void OnTick()
//   {
//    if(!IsNewBar(PERIOD_M15)) return;
//    if(!TradingPermitted() || !SpreadOk() || MyPositions() >= InpMaxPositions || !RiskGuardOk()) return;
//    // signaux sur barres cloturees (shift >= 1), sessions via LondonHour(TimeCurrent())
//    // OpenMarket(ORDER_TYPE_BUY, slDistance, tpDistance, "entree");
//   }
// double OnTester() { ExportTrades(); return RobustScore(100); }
