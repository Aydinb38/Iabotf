// runner.cpp - back-test driver for the MQL5 emulator.
// Build: see build.sh (the translated EA is injected with -DEA_SOURCE="file").
#include "mql5.h"
#include EA_SOURCE
#include "emu_impl.h"

struct SymPreset { const char* name; const char* base; const char* quote; int digits; double contract; double spread; double comm; double swl; double sws; double qusd = 1.0; };
static const SymPreset PRESETS[] = {
  // spread in points, commission per lot round trip (USD), swaps per lot per night (USD, conservative)
  {"XAUUSD", "XAU", "USD", 2, 100, 25, 7.0, -35.0, -5.0},
  {"EURUSD", "EUR", "USD", 5, 100000, 3, 7.0, -7.0, -2.0},
  {"GBPUSD", "GBP", "USD", 5, 100000, 7, 7.0, -6.0, -3.0},
  {"AUDUSD", "AUD", "USD", 5, 100000, 5, 7.0, -4.0, -3.0},
  {"USDCAD", "USD", "CAD", 5, 100000, 7, 7.0, -3.0, -4.0},
  {"USDJPY", "USD", "JPY", 3, 100000, 5, 7.0, -2.0, -10.0},
  {"USDCHF", "USD", "CHF", 5, 100000, 7, 7.0, -2.0, -8.0},
  {"NZDUSD", "NZD", "USD", 5, 100000, 8, 7.0, -4.0, -3.0},
  // crosses: last field = USD value of 1 unit of the quote currency (approximation, only affects lot size)
  {"EURJPY", "EUR", "JPY", 3, 100000, 9, 7.0, -6.0, -6.0, 0.0090},
  {"EURCAD", "EUR", "CAD", 5, 100000, 13, 7.0, -6.0, -6.0, 0.76},
  {"EURGBP", "EUR", "GBP", 5, 100000, 6, 7.0, -6.0, -6.0, 1.30},
  {"EURCHF", "EUR", "CHF", 5, 100000, 9, 7.0, -6.0, -6.0, 1.02},
  {"GBPJPY", "GBP", "JPY", 3, 100000, 17, 7.0, -6.0, -6.0, 0.0090},
  // index CFDs (1 lot = 1 unit of quote currency per point), Fusion Markets Zero averages; swaps conservative
  {"NAS100", "NAS", "USD", 2, 1, 80, 0.0, -6.0, -2.0},
  {"US500", "SPX", "USD", 2, 1, 32, 0.0, -2.0, -1.0},
  {"US30", "DJI", "USD", 2, 1, 174, 0.0, -14.0, -4.0},
  {"GER40", "DAX", "EUR", 2, 1, 129, 0.0, -6.0, -2.0, 1.08},
};

static datetime parse_date(const std::string& s) {
  MqlDateTime d{}; int y = 0, m = 0, dd = 0, hh = 0, mi = 0, ss = 0;
  if (sscanf(s.c_str(), "%d-%d-%d %d:%d:%d", &y, &m, &dd, &hh, &mi, &ss) < 3) { fprintf(stderr, "bad date %s\n", s.c_str()); exit(2); }
  d.year = y; d.mon = m; d.day = dd; d.hour = hh; d.min = mi; d.sec = ss; return StructToTime(d);
}

// Test extensions (second independent review): time running without quotes (--idle-timer: OnTimer every minute while
// TimeCurrent stays on the last quote, like a live terminal over the week-end), balance deals visible only after a delay
// (--balance-lag), terminal global variables changed by another instance (--gv-at), account number changed just
// before OnDeinit (--deinit-login) and closing deals that reach the history after the balance (--close-deal-lag-ms,
// Sleep() lets that time pass). Third review: account credit, account operations of any deal type (--acct-op:
// balance, credit, bonus, correction, optionally visible in the history after a delay), history deals dated freely and
// visible at a given time without any balance change (--hist-deal: history ahead of or behind the balance), phase of
// the minute timer (--timer-phase: first OnTimer N s after OnInit, set in MT5 by the time the EA was attached) and a
// reinitialisation during the run (--reinit-at: OnDeinit(reason), new inputs, then OnInit in the same program, its
// global variables kept, as MT5 does on a change of parameters). None of them is active by default: runs without
// these options are unchanged.
struct GvOp { datetime t; std::string name; std::string val; };
struct PendingDeal { datetime visible; datetime t; double amt; };
static std::vector<GvOp> g_gvops; static size_t g_next_gv = 0;
static std::vector<PendingDeal> g_pending;
// --acct-op and --hist-deal (see above)
struct AcctOp { datetime t; double amt; int type; long lag; bool done; };
struct HistDeal { datetime visible; datetime t; double amt; int type; bool done; };
static std::vector<AcctOp> g_acct; static std::vector<HistDeal> g_hist;
static void add_typed_deal(datetime t, double amt, int type, const char* why) {
  EmuPos none{}; add_deal(type, DEAL_ENTRY_IN, none, 0, 0, amt, 0, 0, DEAL_REASON_CLIENT, string(why));
  E.deals.back().time = t; E.deals.back().time_msc = (long)t * 1000;
}
static void account_ops(datetime now) {
  for (auto& o : g_acct) if (!o.done && o.t <= now) {
    o.done = true; if (o.type == DEAL_TYPE_CREDIT) E.credit += o.amt; else E.balance += o.amt;
    if (o.lag <= 0) add_typed_deal(o.t, o.amt, o.type, "acctop"); else g_hist.push_back(HistDeal{o.t + o.lag, o.t, o.amt, o.type, false});
    if (!E.cfg.quiet) printf("acct op type %d %+.2f at %s (lag %ld s, balance %.2f, credit %.2f)\n", o.type, o.amt, fmt_time(o.t).c_str(), o.lag, E.balance, E.credit);
  }
  for (auto& h : g_hist) if (!h.done && h.visible <= now) {
    h.done = true; add_typed_deal(h.t, h.amt, h.type, "histdeal");
    if (!E.cfg.quiet) printf("hist deal type %d %+.2f (time %s) visible at %s\n", h.type, h.amt, fmt_time(h.t).c_str(), fmt_time(now).c_str());
  }
}
static void apply_gv_ops(datetime now) {
  while (g_next_gv < g_gvops.size() && g_gvops[g_next_gv].t <= now) {
    GvOp& o = g_gvops[g_next_gv];
    if (o.val == "DEL") E.gv.erase(o.name); else E.gv[o.name] = std::stod(o.val);
    if (!E.cfg.quiet) printf("gv op %s=%s at %s\n", o.name.c_str(), o.val.c_str(), fmt_time(now).c_str());
    g_next_gv++;
  }
}
static void flush_pending(datetime now) {
  for (size_t i = 0; i < g_pending.size();) {
    if (g_pending[i].visible <= now) {
      EmuPos none{}; double amt = g_pending[i].amt;
      add_deal(DEAL_TYPE_BALANCE, DEAL_ENTRY_IN, none, 0, 0, amt, 0, 0, DEAL_REASON_CLIENT, string(amt >= 0 ? "deposit" : "withdrawal"));
      E.deals.back().time = g_pending[i].t; E.deals.back().time_msc = (long)g_pending[i].t * 1000;
      if (!E.cfg.quiet) printf("balance deal %+.2f (time %s) visible at %s\n", amt, fmt_time(g_pending[i].t).c_str(), fmt_time(now).c_str());
      g_pending.erase(g_pending.begin() + (long)i);
    } else i++;
  }
}

struct ReinitOp { std::string when; int reason; std::string sets; };
static std::vector<ReinitOp> g_reinit;
static size_t g_next_reinit = 0;

int main(int argc, char** argv) {
  std::string data, trades_out, equity_out, log_out; std::vector<std::pair<std::string, std::string>> sets;
  std::string from_s, to_s, stop_s, save_state, load_state, login_from_s; bool spread_set = false, comm_set = false, swap_set = false;
  std::vector<std::pair<std::string, double>> balance_ops_s;
  bool idle_timer = false; long balance_lag = 0; long deinit_login = -1; long timer_phase = -1; int fine_ticks = 0;
  double spread = 0, comm = 0, swl = 0, sws = 0, quote_usd_opt = 0, spread_add = 0; bool has_spread = false, use_data_spread = true, has_tv = false;
  for (int i = 1; i < argc; i++) {
    std::string a = argv[i];
    auto next = [&]() -> std::string { if (i + 1 >= argc) { fprintf(stderr, "missing value for %s\n", a.c_str()); exit(2); } return argv[++i]; };
    if (a == "--data") data = next();
    else if (a == "--symbol") E.cfg.symbol = next();
    else if (a == "--from") from_s = next();
    else if (a == "--to") to_s = next();
    else if (a == "--deposit") E.cfg.deposit = std::stod(next());
    else if (a == "--leverage") E.cfg.leverage = std::stod(next());
    else if (a == "--spread") { spread = std::stod(next()); spread_set = true; }
    else if (a == "--commission") { comm = std::stod(next()); comm_set = true; }
    else if (a == "--swap") { swl = std::stod(next()); sws = std::stod(next()); swap_set = true; }
    else if (a == "--stops-level") E.cfg.stops_level = std::stol(next());
    else if (a == "--freeze-level") E.cfg.freeze_level = std::stol(next());
    else if (a == "--filling") {
      std::string f = next(); E.cfg.filling_flags = 0; E.cfg.allow_return = false;
      if (f.find("FOK") != std::string::npos) E.cfg.filling_flags |= SYMBOL_FILLING_FOK;
      if (f.find("IOC") != std::string::npos) E.cfg.filling_flags |= SYMBOL_FILLING_IOC;
      if (f.find("RETURN") != std::string::npos) E.cfg.allow_return = true;
    }
    else if (a == "--vmin") E.cfg.vmin = std::stod(next());
    else if (a == "--vstep") E.cfg.vstep = std::stod(next());
    else if (a == "--netting") E.cfg.hedging = false;
    else if (a == "--quote-usd") quote_usd_opt = std::stod(next());
    else if (a == "--spread-add") spread_add = std::stod(next());
    else if (a == "--fixed-spread") use_data_spread = false;
    else if (a == "--requote-prob") E.cfg.requote_prob = std::stod(next());
    else if (a == "--ignore-sltp-on-open") E.cfg.ignore_sltp_on_open = true;
    else if (a == "--reject-sltp") E.cfg.reject_sltp = true;
    else if (a == "--algo-off") E.cfg.algo_allowed = false;
    else if (a == "--live") E.cfg.tester = false;
    else if (a == "--visual") E.cfg.visual = true;
    else if (a == "--news") E.cfg.news_file = next();
    else if (a == "--files-dir") E.cfg.files_dir = next();
    else if (a == "--aux") {  // SYMBOL=path.csv : extra symbol readable by the EA (iClose, iTime, iBarShift...)
      std::string kv = next(); auto p = kv.find('='); EmuAux ax; ax.sym = kv.substr(0, p);
      ax.digits = ax.sym.find("JPY") != std::string::npos ? 3 : 5;
      FILE* f = fopen(kv.substr(p + 1).c_str(), "r"); if (!f) { fprintf(stderr, "cannot open %s\n", kv.c_str()); return 2; }
      char line[256]; if (!fgets(line, sizeof line, f)) return 2;
      while (fgets(line, sizeof line, f)) { long t; EmuBar b{}; if (sscanf(line, "%ld,%lf,%lf,%lf,%lf", &t, &b.o, &b.h, &b.l, &b.c) == 5) { b.t = t; b.tv = 1; ax.m1.push_back(b); } }
      fclose(f); E.aux.push_back(ax);
    }
    else if (a == "--warmup-days") E.cfg.warmup_days = std::stol(next());
    else if (a == "--trades") trades_out = next();
    else if (a == "--stop-at") stop_s = next();
    else if (a == "--deinit-reason") E.cfg.deinit_reason = std::stoi(next());
    else if (a == "--chart-id") E.cfg.chart_id = std::stol(next());
    else if (a == "--login") E.cfg.login = std::stol(next());
    else if (a == "--login-from") login_from_s = next();
    else if (a == "--balance-op") {  // "YYYY-MM-DD HH:MM=amount": deposit (+) or withdrawal (-) at that server time
      std::string kv = next(); auto p = kv.find('=');
      if (p == std::string::npos) { fprintf(stderr, "bad --balance-op %s\n", kv.c_str()); exit(2); }
      balance_ops_s.push_back({kv.substr(0, p), std::stod(kv.substr(p + 1))});
    }
    else if (a == "--acct-op") {  // "YYYY-MM-DD HH:MM:SS|amount|type[|lag]": balance (credit if type 3) changes then; deal of that type, in the history after lag s
      std::string kv = next(); std::vector<std::string> f; size_t b = 0, e;
      while ((e = kv.find('|', b)) != std::string::npos) { f.push_back(kv.substr(b, e - b)); b = e + 1; } f.push_back(kv.substr(b));
      if (f.size() < 3) { fprintf(stderr, "bad --acct-op %s\n", kv.c_str()); exit(2); }
      g_acct.push_back(AcctOp{parse_date(f[0]), std::stod(f[1]), std::stoi(f[2]), f.size() > 3 ? std::stol(f[3]) : 0, false});
    }
    else if (a == "--hist-deal") {  // "VISIBLE|DEALTIME|amount|type": deal added to the history at VISIBLE, dated DEALTIME, balance unchanged
      std::string kv = next(); std::vector<std::string> f; size_t b = 0, e;
      while ((e = kv.find('|', b)) != std::string::npos) { f.push_back(kv.substr(b, e - b)); b = e + 1; } f.push_back(kv.substr(b));
      if (f.size() < 4) { fprintf(stderr, "bad --hist-deal %s\n", kv.c_str()); exit(2); }
      g_hist.push_back(HistDeal{parse_date(f[0]), parse_date(f[1]), std::stod(f[2]), std::stoi(f[3]), false});
    }
    else if (a == "--timer-phase") timer_phase = std::stol(next());   // first OnTimer N s after OnInit (attach phase)
    else if (a == "--idle-timer") idle_timer = true;          // live: OnTimer keeps running between quotes
    else if (a == "--fine-ticks") {                           // N quotes per 15 s leg of the bar path (2..15)
      fine_ticks = std::stoi(next());
      if (fine_ticks < 2 || fine_ticks > 15) { fprintf(stderr, "--fine-ticks: 2 to 15\n"); return 2; }
    }
    else if (a == "--balance-lag") balance_lag = std::stol(next());   // seconds before a balance deal is visible
    else if (a == "--deinit-login") deinit_login = std::stol(next()); // ACCOUNT_LOGIN seen by OnDeinit on --stop-at
    else if (a == "--close-deal-lag-ms") E.cfg.close_deal_lag_ms = std::stol(next()); // closing deal late in the history
    else if (a == "--gv-at") {  // "YYYY-MM-DD HH:MM[:SS]=name=value" (value DEL: delete the variable)
      std::string kv = next(); auto p = kv.find('='); auto q = (p == std::string::npos) ? p : kv.find('=', p + 1);
      if (p == std::string::npos || q == std::string::npos) { fprintf(stderr, "bad --gv-at %s\n", kv.c_str()); exit(2); }
      g_gvops.push_back(GvOp{parse_date(kv.substr(0, p)), kv.substr(p + 1, q - p - 1), kv.substr(q + 1)});
    }
    else if (a == "--save-state") save_state = next();
    else if (a == "--load-state") load_state = next();
    else if (a == "--equity") equity_out = next();
    else if (a == "--log") log_out = next();
    else if (a == "--quiet") E.cfg.quiet = true;
    else if (a == "--reinit-at") {  // "YYYY-MM-DD HH:MM[:SS]|reason|Inp=val;Inp=val" : OnDeinit(reason) then OnInit() in the same program (globals kept)
      std::string v = next(); auto p1 = v.find('|'); auto p2 = v.find('|', p1 + 1);
      g_reinit.push_back({v.substr(0, p1), std::stoi(v.substr(p1 + 1, p2 - p1 - 1)), p2 == std::string::npos ? std::string() : v.substr(p2 + 1)});
    }
    else if (a == "--set") { std::string kv = next(); auto p = kv.find('='); sets.push_back({kv.substr(0, p), kv.substr(p + 1)}); }
    else { fprintf(stderr, "unknown option %s\n", a.c_str()); return 2; }
  }
  bool found = false;
  // exact name first, then a broker suffix (EURUSD.a, EURUSDm...): parameters of the preset that begins the name
  for (int pass = 0; pass < 2 && !found; pass++)
    for (auto& p : PRESETS) {
      std::string nm(p.name);
      bool match = pass == 0 ? E.cfg.symbol == nm : (E.cfg.symbol.size() > nm.size() && E.cfg.symbol.compare(0, nm.size(), nm) == 0);
      if (!match || found) continue;
      found = true; E.cfg.base = p.base; E.cfg.quote = p.quote; E.cfg.digits = p.digits; E.cfg.contract = p.contract;
      E.cfg.spread_points = p.spread; E.cfg.commission_rt = p.comm; E.cfg.swap_long = p.swl; E.cfg.swap_short = p.sws; E.cfg.quote_usd = p.qusd;
    }
  if (!found) { fprintf(stderr, "unknown symbol %s\n", E.cfg.symbol.c_str()); return 2; }
  if (spread_set) E.cfg.spread_points = spread;
  if (comm_set) E.cfg.commission_rt = comm;
  if (swap_set) { E.cfg.swap_long = swl; E.cfg.swap_short = sws; }
  if (quote_usd_opt > 0) E.cfg.quote_usd = quote_usd_opt;
  for (auto& kv : sets) {
    auto it = InputReg::table().find(kv.first);
    if (it == InputReg::table().end()) { fprintf(stderr, "unknown input %s\n", kv.first.c_str()); return 2; }
    it->second(kv.second);
  }
  if (!log_out.empty()) E.log = fopen(log_out.c_str(), "w");
  E.point = std::pow(10.0, -E.cfg.digits);
  _Symbol = string(E.cfg.symbol); _Point = E.point; _Digits = E.cfg.digits; _Period = PERIOD_M5;
  E.balance = E.cfg.deposit;
  if (!load_state.empty()) {
    std::ifstream sf(load_state); std::string tag;
    if (!sf) { fprintf(stderr, "cannot read state %s\n", load_state.c_str()); return 2; }
    while (sf >> tag) {
      if (tag == "balance") sf >> E.balance;
      else if (tag == "credit") sf >> E.credit;
      else if (tag == "next_ticket") sf >> E.next_ticket;
      else if (tag == "gv") { std::string k; double v; sf >> k >> v; E.gv[k] = v; }
      else if (tag == "pos") {
        EmuPos p; std::string cm; sf >> p.ticket >> p.identifier >> p.type >> p.volume >> p.open >> p.sl >> p.tp >> p.time >> p.time_msc
           >> p.magic >> p.swap >> p.initVolume >> p.initSL >> p.commission >> cm; p.comment = string(cm); E.pos.push_back(p);
      } else if (tag == "deal") {
        EmuDeal d; std::string cm; sf >> d.ticket >> d.order >> d.time >> d.time_msc >> d.type >> d.entry >> d.magic >> d.position_id
           >> d.volume >> d.price >> d.profit >> d.commission >> d.swap >> d.fee >> d.sl >> d.tp >> d.reason >> cm; d.comment = string(cm); E.deals.push_back(d);
      } else if (tag == "realized") { ulong t; double v; sf >> t >> v; g_realized[t] = v; }
      else if (tag == "risk") { ulong t; double v; sf >> t >> v; g_risk[t] = v; }
      else if (tag == "trade") {
        EmuTradeRec r; std::string ex; sf >> r.ticket >> r.type >> r.open_time >> r.close_time >> r.volume >> r.open >> r.close >> r.initSL
           >> r.tp >> r.profit >> r.riskMoney >> ex; r.exit_reason = string(ex); E.trades.push_back(r);
      }
    }
  }

  // news file (live mode): "YYYY-MM-DD HH:MM,CUR,importance,name"
  if (!E.cfg.news_file.empty()) {
    std::ifstream nf(E.cfg.news_file); std::string line;
    while (std::getline(nf, line)) {
      if (line.empty() || line[0] == '#') continue;
      std::stringstream ss(line); std::string t, c, imp, name;
      std::getline(ss, t, ','); std::getline(ss, c, ','); std::getline(ss, imp, ','); std::getline(ss, name);
      E.news.push_back(EmuNews{parse_date(t), string(c), std::stoi(imp), string(name)});
    }
  }

  // load M1 data
  struct M1 { datetime t; double o, h, l, c; double sp; long tv; };
  std::vector<M1> m1; m1.reserve(2000000);
  { FILE* f = fopen(data.c_str(), "r"); if (!f) { fprintf(stderr, "cannot open %s\n", data.c_str()); return 2; }
    char line[256]; if (!fgets(line, sizeof line, f)) return 2;
    has_spread = std::string(line).find("spread") != std::string::npos;
    has_tv = std::string(line).find("tick_volume") != std::string::npos;   // optional 7th column
    while (fgets(line, sizeof line, f)) {
      M1 b; long t; b.sp = 0; b.tv = -1;
      int k = sscanf(line, "%ld,%lf,%lf,%lf,%lf,%lf,%ld", &t, &b.o, &b.h, &b.l, &b.c, &b.sp, &b.tv);
      if (!has_tv || k < 7) b.tv = -1;
      if (k >= 5) { b.t = t; m1.push_back(b); }
    }
    fclose(f); }
  if (m1.empty()) { fprintf(stderr, "no data\n"); return 2; }
  datetime start = from_s.empty() ? m1.front().t + E.cfg.warmup_days * 86400 : parse_date(from_s);
  datetime end = to_s.empty() ? m1.back().t + 60 : parse_date(to_s);
  datetime stop_at = stop_s.empty() ? 0 : parse_date(stop_s);
  E.cfg.from = start; E.cfg.to = end;
  if (!login_from_s.empty()) E.cfg.login_from = parse_date(login_from_s);
  std::vector<std::pair<datetime, double>> balance_ops;
  for (auto& bo : balance_ops_s) balance_ops.push_back({parse_date(bo.first), bo.second});
  size_t next_bop = 0;
  std::sort(balance_ops.begin(), balance_ops.end());
  std::stable_sort(g_gvops.begin(), g_gvops.end(), [](const GvOp& x, const GvOp& y) { return x.t < y.t; });

  int init_rc = -1; E.peak_equity = E.cfg.deposit; E.peak_balance = E.cfg.deposit;
  long n_ticks = 0;
  for (size_t bi = 0; bi < m1.size() && !E.stopped; bi++) {
    const M1& b = m1[bi];
    if (b.t >= end) break;
    if (stop_at > 0 && b.t >= stop_at && E.started) { E.stopped = true; break; }
    // --idle-timer (live): between two quotes more than a minute apart (week-end, gap), the server clock keeps running,
    // TimeCurrent stays on the last quote, OnTimer is called every 60 s and balance operations happen at their own time
    if (idle_timer && E.started && !E.cfg.tester && b.t - E.tick.time > 60) {
      for (datetime w = E.tick.time + 60; w < b.t; w += 60) {
        E.wall = w;
        while (next_bop < balance_ops.size() && balance_ops[next_bop].first <= w) {
          double amt = balance_ops[next_bop].second; datetime t0 = balance_ops[next_bop].first;
          E.balance += amt;
          g_pending.push_back(PendingDeal{t0 + balance_lag, t0, amt});
          if (!E.cfg.quiet) printf("balance operation %+.2f at %s (no quote, TimeCurrent=%s)\n", amt, fmt_time(t0).c_str(), fmt_time(E.tick.time).c_str());
          next_bop++;
        }
        flush_pending(w);
        account_ops(w);
        apply_gv_ops(w);
#ifdef HAS_ONTIMER
        if (E.timer_sec > 0 && w >= E.next_timer) { E.next_timer = w + E.timer_sec; OnTimer(); }
#endif
      }
      E.wall = 0;
    }
    double p[4]; p[0] = b.o;
    if (std::fabs(b.h - b.o) < std::fabs(b.o - b.l)) { p[1] = b.h; p[2] = b.l; } else { p[1] = b.l; p[2] = b.h; }
    p[3] = b.c;
    if (has_spread && use_data_spread) E.cfg.spread_points = std::max(1.0, b.sp) + spread_add;
    // quotes of the bar: open, nearer extreme, farther extreme, close, 15 s apart; with --fine-ticks N each 15 s leg
    // is cut into N quotes on the straight line between its ends (price normalized to the symbol digits, like a real
    // quote), for checks made at every quote (the price then crosses the levels between the extremes)
    datetime qt[1 + 3 * 15]; double qp[1 + 3 * 15]; int nq = 0;
    qt[nq] = b.t; qp[nq++] = p[0];
    for (int k = 1; k < 4; k++) {
      if (fine_ticks > 1) {
        for (int j = 1; j <= fine_ticks; j++) {
          qt[nq] = b.t + (k - 1) * 15 + (15 * j) / fine_ticks;
          qp[nq++] = (j == fine_ticks) ? p[k] : NormalizeDouble(p[k - 1] + (p[k] - p[k - 1]) * j / fine_ticks, E.cfg.digits);
        }
      } else { qt[nq] = b.t + k * 15; qp[nq++] = p[k]; }
    }
    for (int k = 0; k < nq; k++) {
      if (k > 0 && (qp[k] == qp[k - 1] || qt[k] == qt[k - 1])) continue;
      if (stop_at > 0 && qt[k] >= stop_at && E.started) { E.stopped = true; break; }   // --stop-at to the second
      if (qt[k] >= end) break;                                                          // --to to the second
      E.on_tick_price(qt[k], qp[k], k == 0, b.tv);
      if (qt[k] < start) continue;                                                      // --from to the second
      if (!E.started) {
        E.started = true;
        // like MT5 (tester and real accounts): the initial deposit is the first balance deal of the history. Ticket 1,
        // outside the order/position sequence (from 1000), so position tickets do not move
        if (load_state.empty() && E.cfg.deposit != 0) {
          EmuPos none{}; ulong nt = E.next_ticket; E.next_ticket = 1;
          add_deal(DEAL_TYPE_BALANCE, DEAL_ENTRY_IN, none, 0, 0, E.cfg.deposit, 0, 0, DEAL_REASON_CLIENT, string("deposit"));
          E.next_ticket = nt;
        }
        std::feclearexcept(FE_ALL_EXCEPT);
        init_rc = OnInit();
        if (init_rc != INIT_SUCCEEDED) {  // like MT5: a failed OnInit generates Deinit with REASON_INITFAILED
          fprintf(stderr, "OnInit failed with code %d\n", init_rc);
          OnDeinit(REASON_INITFAILED);
          return 3;
        }
        E.last_day = b.t - b.t % 86400;
        if (timer_phase >= 0 && E.timer_sec > 0) E.next_timer = E.tick.time + timer_phase;
        continue;
      }
      // daily swap at server midnight (triple on the night to Thursday)
      datetime day = b.t - b.t % 86400;
      if (day != E.last_day) {
        MqlDateTime d; TimeToStruct(day, d);
        int mult = d.day_of_week == 4 ? 3 : 1;
        for (auto& ps : E.pos) ps.swap += (ps.type == 0 ? E.cfg.swap_long : E.cfg.swap_short) * ps.volume * mult;
        E.last_day = day;
      }
      // deposits and withdrawals (balance deals, magic 0)
      while (next_bop < balance_ops.size() && balance_ops[next_bop].first <= E.tick.time) {
        EmuPos none{}; double amt = balance_ops[next_bop].second;
        E.balance += amt;
        if (balance_lag > 0) g_pending.push_back(PendingDeal{E.tick.time + balance_lag, E.tick.time, amt});
        else add_deal(DEAL_TYPE_BALANCE, DEAL_ENTRY_IN, none, 0, 0, amt, 0, 0, DEAL_REASON_CLIENT, string(amt >= 0 ? "deposit" : "withdrawal"));
        if (!E.cfg.quiet) printf("balance operation %+.2f at %s\n", amt, fmt_time(E.tick.time).c_str());
        next_bop++;
      }
      if (!g_pending.empty()) flush_pending(E.tick.time);
      account_ops(E.tick.time);
      if (g_next_gv < g_gvops.size()) apply_gv_ops(E.tick.time);
      while (g_next_reinit < g_reinit.size() && E.tick.time >= parse_date(g_reinit[g_next_reinit].when)) {
        const ReinitOp& op = g_reinit[g_next_reinit++];
        printf("reinit at %s : OnDeinit(%d), inputs [%s], OnInit()\n", fmt_time(E.tick.time).c_str(), op.reason, op.sets.c_str());
        OnDeinit(op.reason);
        std::stringstream ss(op.sets); std::string kv;
        while (std::getline(ss, kv, ';')) {
          if (kv.empty()) continue;
          auto q = kv.find('='); auto it = InputReg::table().find(kv.substr(0, q));
          if (it == InputReg::table().end()) { fprintf(stderr, "unknown input %s\n", kv.c_str()); return 2; }
          it->second(kv.substr(q + 1));
        }
        int rc = OnInit();
        if (rc != INIT_SUCCEEDED) { fprintf(stderr, "OnInit failed with code %d (reinit)\n", rc); OnDeinit(REASON_INITFAILED); return 3; }
      }
      E.check_stops();
#ifdef HAS_ONTIMER
      if (E.timer_sec > 0 && E.tick.time >= E.next_timer) { E.next_timer = E.tick.time + E.timer_sec; OnTimer(); }
#endif
      OnTick();
      n_ticks++;
      double eq = E.equity();
      if (eq > E.peak_equity) E.peak_equity = eq;
      double dd = E.peak_equity - eq;
      if (dd > E.max_dd) E.max_dd = dd;
      if (E.peak_equity > 0 && dd / E.peak_equity * 100 > E.max_dd_rel) E.max_dd_rel = dd / E.peak_equity * 100;
      if (E.balance > E.peak_balance) E.peak_balance = E.balance;
      if (E.peak_balance - E.balance > E.max_bdd) { E.max_bdd = E.peak_balance - E.balance; E.max_bdd_rel = E.max_bdd / E.peak_balance * 100; }
      if (E.equity_curve.empty() || E.tick.time - E.equity_curve.back().first >= 3600) E.equity_curve.push_back({E.tick.time, eq});
    }
  }
  if (!E.started) { fprintf(stderr, "test range contains no data\n"); return 3; }
  if (stop_at > 0 && E.stopped) {  // simulated terminal shutdown: keep positions, persist state
    if (deinit_login >= 0) { E.cfg.login = deinit_login; printf("login seen by OnDeinit: %ld\n", deinit_login); }
    OnDeinit(E.cfg.deinit_reason);
    std::ofstream sf(save_state);
    sf.precision(10);
    sf << "balance " << E.balance << "\ncredit " << E.credit << "\nnext_ticket " << E.next_ticket << "\n";
    for (auto& kv : E.gv) sf << "gv " << kv.first << " " << kv.second << "\n";
    for (auto& p : E.pos) sf << "pos " << p.ticket << " " << p.identifier << " " << p.type << " " << p.volume << " " << p.open << " " << p.sl
       << " " << p.tp << " " << p.time << " " << p.time_msc << " " << p.magic << " " << p.swap << " " << p.initVolume << " " << p.initSL
       << " " << p.commission << " " << (p.comment.s.empty() ? "-" : p.comment.s) << "\n";
    for (auto& d : E.deals) sf << "deal " << d.ticket << " " << d.order << " " << d.time << " " << d.time_msc << " " << d.type << " " << d.entry
       << " " << d.magic << " " << d.position_id << " " << d.volume << " " << d.price << " " << d.profit << " " << d.commission << " " << d.swap
       << " " << d.fee << " " << d.sl << " " << d.tp << " " << d.reason << " " << (d.comment.s.empty() ? "-" : d.comment.s) << "\n";
    for (auto& kv : g_realized) sf << "realized " << kv.first << " " << kv.second << "\n";
    for (auto& kv : g_risk) sf << "risk " << kv.first << " " << kv.second << "\n";
    for (auto& r : E.trades) sf << "trade " << r.ticket << " " << r.type << " " << r.open_time << " " << r.close_time << " " << r.volume << " "
       << r.open << " " << r.close << " " << r.initSL << " " << r.tp << " " << r.profit << " " << r.riskMoney << " " << r.exit_reason.s << "\n";
    printf("state saved at %s with %zu open position(s), balance %.2f\n", fmt_time(E.tick.time).c_str(), E.pos.size(), E.balance);
    return 0;
  }
  // end of test: close remaining positions like the MT5 tester
  while (!E.pos.empty()) E.close_volume(E.pos.size() - 1, E.pos.back().volume, E.pos.back().type == 0 ? E.tick.bid : E.tick.ask, DEAL_REASON_CLIENT, string("end of test"));
  double criterion = 0;
#ifdef HAS_ONTESTER
  criterion = OnTester();
#endif
  OnDeinit(0);
  if (std::fetestexcept(FE_INVALID)) fprintf(stderr, "warning: invalid floating point operation (NaN) occurred during the run\n");

  // ---------------- report
  double gp = 0, gl = 0, sumR = 0; long w = 0, l = 0, nR = 0; double maxR = -1e9, minR = 1e9;
  std::map<int, std::pair<long, double>> by_year; std::map<std::string, long> exits;
  for (auto& t : E.trades) {
    if (t.profit > 0) { gp += t.profit; w++; } else { gl -= t.profit; l++; }
    if (t.riskMoney > 0) { double r = t.profit / t.riskMoney; sumR += r; nR++; maxR = std::max(maxR, r); minR = std::min(minR, r); }
    MqlDateTime d; TimeToStruct(t.open_time, d); by_year[d.year].first++; by_year[d.year].second += t.profit;
    exits[t.exit_reason.s]++;
  }
  long n = (long)E.trades.size();
  printf("==== IABot emulator report: %s  %s -> %s ====\n", E.cfg.symbol.c_str(), fmt_time(start, false).c_str(), fmt_time(E.tick.time, false).c_str());
  printf("ticks processed       : %ld\n", n_ticks);
  printf("initial deposit       : %.2f\n", E.cfg.deposit);
  printf("final balance         : %.2f  (net %+.2f, %+.2f%%)\n", E.balance, E.balance - E.cfg.deposit, (E.balance / E.cfg.deposit - 1) * 100);
  printf("trades                : %ld  (won %ld, lost %ld, win rate %.1f%%)\n", n, w, l, n ? 100.0 * w / n : 0.0);
  printf("profit factor         : %.2f\n", gl > 0 ? gp / gl : 0.0);
  printf("avg trade (R)         : %+.3f   best %+.2fR  worst %+.2fR\n", nR ? sumR / nR : 0.0, nR ? maxR : 0.0, nR ? minR : 0.0);
  printf("max equity drawdown   : %.2f (%.2f%%)\n", E.max_dd, E.max_dd_rel);
  printf("requests / modifies / rejected : %ld / %ld / %ld\n", E.n_requests, E.n_modify, E.n_rejected);
  printf("exit reasons          :"); for (auto& e : exits) printf(" %s=%ld", e.first.c_str(), e.second); printf("\n");
  printf("events                :"); for (auto& e : E.event_counts) printf(" %s=%ld", e.first.c_str(), e.second); printf("\n");
  printf("by year (trades, net) :"); for (auto& y : by_year) printf(" %d:(%ld, %+.0f)", y.first, y.second.first, y.second.second); printf("\n");
  printf("OnTester criterion    : %.4f\n", criterion);
  if (!E.cfg.tester || E.cfg.visual) printf("last chart comment    :\n%s\n", E.last_comment.c_str());
  if (!trades_out.empty()) {
    FILE* f = fopen(trades_out.c_str(), "w");
    fprintf(f, "ticket,type,open_time,close_time,volume,open,close,init_sl,tp,profit,risk_money,R,exit\n");
    for (auto& t : E.trades)
      fprintf(f, "%lu,%s,%s,%s,%.2f,%.5f,%.5f,%.5f,%.5f,%.2f,%.2f,%.3f,%s\n", t.ticket, t.type == 0 ? "BUY" : "SELL",
              fmt_time(t.open_time).c_str(), fmt_time(t.close_time).c_str(), t.volume, t.open, t.close, t.initSL, t.tp,
              t.profit, t.riskMoney, t.riskMoney > 0 ? t.profit / t.riskMoney : 0.0, t.exit_reason.c_str());
    fclose(f);
  }
  if (!equity_out.empty()) {
    FILE* f = fopen(equity_out.c_str(), "w"); fprintf(f, "time,equity\n");
    for (auto& e : E.equity_curve) fprintf(f, "%ld,%.2f\n", e.first, e.second);
    fclose(f);
  }
  if (E.log != stdout) fclose(E.log);
  return 0;
}
