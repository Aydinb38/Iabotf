# Dossier D/E/F: MQL5 technical, IC Markets broker parameters, market context

Prepared: 2026-11-26 to 2026-12-01 (research paused by a rate limit and resumed on 2026-12-01).
Scope: MT5 Expert Advisor for EURUSD intraday (European session), plus an optional BTCUSD CFD intraday module (7 days a week). Broker: IC Markets (EU) Ltd (CySEC licence 362/18), Raw Spread MT5 account, EUR deposit of 2,000.

Rules followed: every number below comes from a page that was opened and read (WebFetch or curl), or it is marked **[computed]** (my arithmetic or calendar rule) or **[UNVERIFIED]**. Pages that would not open are listed at the end of the source table.

Note on domains: during this session `icmarkets.com` returned 301 redirects to `ic.com`, and `icmarkets.eu/blog/...` redirected to `ic.com/eu/en/blog/...`. The `icmarkets.eu/en/...` product pages still loaded directly. Both domains carry the IC Markets (EU) Ltd footer on the EU pages.

---

## 1. Sources read

Grades: A = official documentation, regulator or central bank. B = official broker page or reputable financial media or data. C = forum, blog or affiliate review. D = marketing.

### D: MQL5 / MT5 technical (20 read)

| id | type | title | author/org | date | URL | grade | key facts |
|---|---|---|---|---|---|---|---|
| D1 | doc | Trade Server Return Codes | MetaQuotes (MQL5 Reference) | live doc, accessed 2026-11-26 | https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes | A | 10004 REQUOTE, 10006 REJECT, 10008 PLACED, 10009 DONE, 10010 DONE_PARTIAL, 10013 INVALID, 10014 INVALID_VOLUME, 10015 INVALID_PRICE, 10016 INVALID_STOPS, 10018 MARKET_CLOSED, 10019 NO_MONEY, 10021 PRICE_OFF, 10024 TOO_MANY_REQUESTS, 10027 CLIENT_DISABLES_AT, 10030 INVALID_FILL, 10033 LIMIT_ORDERS, 10034 LIMIT_VOLUME, 10040 LIMIT_POSITIONS, 10044 CLOSE_ONLY, 10045 FIFO_CLOSE |
| D2 | doc | OrderSend | MetaQuotes | live doc | https://www.mql5.com/en/docs/trading/ordersend | A | A `true` return means only that the basic structure check passed. Always check `result.retcode`. For a market order, true "means only that the order has been successfully placed in the trading system". OnTradeTransaction fires several times per request |
| D3 | doc | OrderCheck | MetaQuotes | live doc | https://www.mql5.com/en/docs/trading/ordercheck | A | Checks funds and parameters, then fills MqlTradeCheckResult (retcode, balance, equity, profit, margin, margin_free, margin_level, comment). Passing the check does not guarantee execution. The doc example shows a check passing and then OrderSend failing with 10018 (market closed) |
| D4 | doc | OrderCalcMargin | MetaQuotes | live doc | https://www.mql5.com/en/docs/trading/ordercalcmargin | A | `bool OrderCalcMargin(type,symbol,volume,price,&margin)`. The result is in account currency and calculated "as if there were no pending orders and open positions" |
| D5 | doc | OrderCalcProfit | MetaQuotes | live doc | https://www.mql5.com/en/docs/trading/ordercalcprofit | A | `bool OrderCalcProfit(type,symbol,volume,open,close,&profit)`. Account currency, used for pre-evaluation. The page does not say whether commission or swap is included, so add them yourself |
| D6 | doc | Symbol Properties (ENUM_SYMBOL_INFO_*) | MetaQuotes | live doc | https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants | A | SYMBOL_FILLING_FOK=1, IOC=2, BOC=4. ORDER_FILLING_RETURN is the default when no filling type is set, and it is disabled in Market execution. STOPS_LEVEL is the minimal distance in points for stops. FREEZE_LEVEL is the distance that freezes operations. VOLUME_MIN, MAX, STEP and LIMIT. SWAP_MODE values. Example `IsFillingTypeAllowed()` |
| D7 | doc | Economic Calendar (function list) | MetaQuotes | live doc | https://www.mql5.com/en/docs/calendar | A | Lists 10 functions. "All functions for working with the economic calendar use the trade server time" |
| D8 | doc | CalendarValueHistory | MetaQuotes | live doc | https://www.mql5.com/en/docs/calendar/calendarvaluehistory | A | `int CalendarValueHistory(values[],from,to=0,country_code=NULL,currency=NULL)`. Filters are combined with AND. Times are in trade-server time. The page has no remark about the tester |
| D9 | doc (book) | MQL5 Programming for Traders, "Economic calendar" | MetaQuotes | live | https://www.mql5.com/en/book/advanced/calendar | A | In the tester every calendar call fails with **FUNCTION_NOT_ALLOWED (4014)**. Workaround: save calendar entries to files while running on a live chart, then load them in the tester. Calendar times follow the server time zone and its current DST, so historical events need adjusting |
| D10 | doc | Testing Trading Strategies | MetaQuotes | live doc | https://www.mql5.com/en/docs/runtime/testing | A | "During testing, the local time TimeLocal() is always equal to the server time TimeTradeServer()". "The server time is always equal to the time corresponding to the GMT time - TimeGMT()". Alert, SendMail, SendNotification and WebRequest are not executed. Print is not executed during optimization. Sleep does not delay the test. Tester global variables are emulated |
| D11 | doc | MT5 Help: Strategy Tester settings | MetaQuotes | live | https://www.metatrader5.com/en/terminal/help/algotrading/testing | A | Modes: Every tick, Every tick based on real ticks, 1 minute OHLC, Open prices, Math. Random delay: "possibility of a delay for 0-8 seconds is 90%, … 9-18 second delay is 10%". Fixed delay can use measured ping. Delays apply to order placing only. Forward split options: 1/2, 1/3, 1/4, custom. Commission settings (instant, daily or monthly; per deal or per lot; units). You can set sessions where trading is not allowed |
| D12 | doc | Event Handling Functions | MetaQuotes | live | https://www.mql5.com/en/docs/basis/function/events | A | OnTester() returns a double used as the "Custom max" criterion and runs just before OnDeinit. Use the int version of OnTesterInit (non-INIT_SUCCEEDED aborts optimization). OnTesterPass and OnTesterDeinit handle frames. FrameAdd() is called after a pass |
| D13 | doc | TesterStatistics | MetaQuotes | live | https://www.mql5.com/en/docs/common/testerstatistics | A | `double TesterStatistics(ENUM_STATISTICS)`. Valid only inside OnTester() or OnDeinit() in the tester. The example uses STAT_PROFIT, STAT_PROFIT_FACTOR, STAT_TRADES, STAT_PROFIT_TRADES and STAT_LOSS_TRADES |
| D14 | doc | ONNX models (overview) | MetaQuotes | live | https://www.mql5.com/en/docs/onnx | A | OnnxCreate (file), OnnxCreateFromBuffer (array), OnnxRun, OnnxRelease, OnnxSetInputShape and OnnxSetOutputShape. Automatic type conversion. Models can be tested in the Strategy Tester |
| D15 | doc | ONNX intro | MetaQuotes | live | https://www.mql5.com/en/docs/onnx/onnx_intro | A | Execution speed "comparable to that of C++". The page states no runtime version, opset or build number. A search snippet (not an opened page) said the docs point to the ONNX Runtime **1.14.0** operator list **[UNVERIFIED]** |
| D16 | doc | MT5 Help: Platform start (command line, .ini) | MetaQuotes | live | https://www.metatrader5.com/en/terminal/help/start_advanced/start | A | `/config:`, `/portable`, `/login:` and `/profile:`. [Tester] keys: Expert, ExpertParameters, Symbol, Period, Login, Model (0 every tick, 1 1-min OHLC, 2 open, 3 math, **4 real ticks**), ExecutionMode (0 normal, -1 random, >0 fixed delay in ms, max 600000), Optimization (0, 1 slow, 2 genetic, 3 all Market Watch symbols), OptimizationCriterion (0 to 7, **6 = custom OnTester**), FromDate, ToDate, ForwardMode (0 to 4), ForwardDate, Report, ReplaceReport, ShutdownTerminal, Deposit, Currency, Leverage, UseLocal, UseRemote, UseCloud, Visual, Port |
| D17 | doc | Account Properties | MetaQuotes | live | https://www.mql5.com/en/docs/constants/environment_state/accountinformation | A | ACCOUNT_MARGIN_MODE: RETAIL_NETTING (one position per symbol), EXCHANGE, RETAIL_HEDGING (several positions per symbol). ACCOUNT_LIMIT_ORDERS. ACCOUNT_TRADE_EXPERT. ACCOUNT_FIFO_CLOSE (always false on non-hedging accounts). ACCOUNT_MARGIN_SO_MODE, SO_CALL and SO_SO |
| D18 | doc | Trade Operation Types (ENUM_TRADE_REQUEST_ACTIONS) | MetaQuotes | live | https://www.mql5.com/en/docs/constants/tradingconstants/enum_trade_request_actions | A | DEAL, PENDING, SLTP (needs `position` ticket), MODIFY, REMOVE, CLOSE_BY (`position` plus `position_by`) |
| D19 | doc | Trade Request Structure (MqlTradeRequest) | MetaQuotes | live | https://www.mql5.com/en/docs/constants/structures/mqltraderequest | A | Market execution needs 5 fields: action, symbol, volume, type, type_filling. No price is required. Hedging: "make sure to specify its ticket (MqlTradeRequest::position)" when modifying or closing. Netting: the position is identified by symbol |
| D20 | article | The checks a trading robot must pass before publication in the Market | MetaQuotes | 2016-08-01 | https://www.mql5.com/en/articles/2555 | A | CheckMoneyForTrade (OrderCalcMargin against free margin). CheckVolumeValue (min, max, step). ACCOUNT_LIMIT_ORDERS. SYMBOL_VOLUME_LIMIT. Stops level measured from Bid for buys and Ask for sells. Freeze-level table. Avoid modifications that change nothing (10025 NO_CHANGES). No DLLs. Put indicators in resources. Check array bounds, zero divide and history. Keep the first OnCalculate on M1 history under about 100 ms |

### E: IC Markets broker and symbols (20 read)

| id | type | title | author/org | date | URL | grade | key facts |
|---|---|---|---|---|---|---|---|
| E1 | broker page | Raw Spread Account (EU) | IC Markets (EU) Ltd | live, accessed 2026-11-26 and re-checked 2026-12-01 | https://www.icmarkets.eu/en/trading-accounts/raw-spread-account | B | "average EUR/USD spread is 0.1 pips". "$3.50 per lot payable per side". "built for day traders, scalpers and expert advisors". MT4/5 Raw servers in "Equinix NY4 data center in New York". "no minimum order distance and a freeze level of 0". No FIFO, hedging allowed. 1:30. **73.46%** of retail accounts lose money |
| E2 | broker page | Trading Costs (EU) | IC Markets (EU) Ltd | live | https://www.icmarkets.eu/en/trading-pricing/trading-costs (same content at https://ic.com/eu/en/trading-pricing/trading-costs) | B | MT4 Raw table, per side per lot: USD 3.50 (7.0 round turn), **EUR 3.25 (6.5 RT)**, GBP 2.75 (5.5 RT). Micro lot EUR 0.0325 per side. cTrader: $3 per $100k per side. Illustrative EURUSD swap: long -6.25 pts, short +2.56 pts. Triple swap on Wednesday for FX and metals. 73.46% |
| E3 | broker page | Account Overview (EU) | IC Markets (EU) Ltd | live | https://www.icmarkets.eu/en/trading-accounts/overview | B | Raw MT: $3.5 per side, spreads from 0.0, 1:30, **max 200 position orders per account** (cTrader 2000), server New York, stop-out 50%. Company HE 356877, CySEC 362/18. 73.46% |
| E4 | broker page | Forex CFDs (EU) | IC Markets (EU) Ltd | live | https://www.icmarkets.eu/en/trading-markets/forex | B | EURUSD Raw spread table: min 0, **avg 0.06**. The text says average 0.1. "Up to 1:30 leverage". "Open 24 hours a day 5 days a week". Micro lot is 1,000 units |
| E5 | broker blog index | Trading Schedule category | IC (ic.com) | accessed 2026-11-26 | https://ic.com/blog/category/trading-schedule/ | B | Newest notices: Thanksgiving 2026, Poland Independence Day 2026, "US Daylight Savings & Server Time Changing to GMT+2 – 2026". **No Christmas/New Year 2026-27 schedule had been published by 2026-11-26** |
| E6 | broker notice | Holiday Trading Schedule Dec 2025 – Jan 2026 | IC | 2025-12-11 | https://ic.com/blog/holiday-trading-schedule-dec-2025-jan-2026/ | B | MT4/5 times are platform time (GMT+2). "Liquidity over the holidays is expected to be particularly thin". The hour tables are images, so they could not be read |
| E7 | broker notice | US Daylight Savings & Server Time Changing to GMT+2 – 2026 | IC | 2026-10-29 | https://ic.com/blog/us-daylight-savings-server-time-changing-to-gmt2-2026/ | B | The change follows the end of US DST on Sunday 1 Nov 2026. Most products are unaffected. Hours change for indices, softs, bond futures and shares (shown as images) |
| E8 | broker notice | US Thanksgiving Day Holiday Trading Schedule 2026 | IC | 2026-11-11 | https://ic.com/blog/us-thanksgiving-day-holiday-trading-schedule-2026/ | B | Covers Thu 26 and Fri 27 Nov 2026. "All times … Platform time (GMT +2)". Hours are shown as images |
| E9 | broker page | Cryptocurrency CFDs (EU) | IC Markets (EU) Ltd | live | https://www.icmarkets.eu/en/trading-markets/cryptocurrency (same at https://ic.com/eu/en/trading-markets/cryptocurrency) | B | "trade Crypto 7 days a week*", with the caveat "some symbols may not be available on weekends". BTCUSD spread **MIN 1.85 / AVG 6.46** (units not stated). "No commissions". "Leverage up to 1:2". 20 crypto symbols |
| E10 | broker page | Cryptocurrency CFDs (Global, for contrast only) | Raw Trading Ltd (IC Markets Global, Seychelles FSA) | live | https://ic.com/en/trading-markets/cryptocurrency | B | **Not the EU entity.** BTCUSD spread 12 / 12.01. Up to 1:500. "MT5 Max Net Position 100 BTC". Shows that conditions differ by entity |
| E11 | broker data | MT4/5 Swaps (EU) | IC Markets (EU) Ltd | 2026-01-16 | https://ic.com/eu/en/blog/trading-data/mt4-5-swaps | B | **EURUSD swap long -8.654, short +2.846** (units not stated, probably points). BTCUSD is not listed |
| E12 | broker blog index | Trading data category (EU) | IC Markets (EU) Ltd | accessed 2026-11-26 | https://ic.com/eu/en/blog/category/trading-data/ | B | No MT4/5 swap update after Jan 2026. No crypto swap table |
| E13 | broker notice | Crypto now available on the weekends with cTrader | IC Markets (EU) Ltd | 2024-04-04 | https://ic.com/eu/en/blog/trading-schedule/crypto-now-available-on-the-weekends-with-ctrader/ | B | cTrader crypto 7 days a week from Sat 13 Apr 2024. Nothing said about MT5 |
| E14 | broker notice | Scheduled Maintenance for Crypto CFD | IC Markets (EU) Ltd | 2024-03-12 | https://ic.com/eu/en/blog/trading-schedule/scheduled-maintenance-for-crypto-cfd-4/ | B | Crypto unavailable Sat 16 Mar 2024 00:00 to 01:00 (GMT+3, server time). This shows weekend maintenance windows exist and are announced ad hoc |
| E15 | broker PDF | Forex Product Specification Sheet | IC (ic.com, global sheet) | undated, current CDN file | https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf | B | Stop level **0**. Contract **100,000**. Min **0.01**, step **0.01**, max 200 lots (majors). Hedging and scalping allowed. Margin call 100%, stop-out 50%. Raw commission "6.50EUR … per lot round turn" ($7 USD). Triple swap Wednesday. **FX opens 00:01 Monday and closes 23:57 Friday server time. Daily break 23:59-00:01.** Server time is "GMT + 2 or GMT + 3 when daylight savings is in effect" (aligned to the 5pm New York close). Leverage figures on this sheet belong to the global entity |
| E16 | broker PDF | Cryptocurrency Product Specification Sheet (2018) | International Capital Markets Pty Ltd (AU) | 2018-03 (outdated) | https://www.icmarkets.com/blog/wp-content/uploads/2018/03/Cryptocurrency-Specification-Sheet.pdf | B (stale) | BTCUSD: 1 lot = **1 BTC**, min 0.01, max 10 lots, 2 digits, swap "-20.00%" annual with triple on Friday, stop level 0. **Outdated (2018, AU entity): use only as a hint** |
| E17 | broker page | Virtual Private Server (AU/Global page) | IC (Raw Trading Ltd footer) | live | https://ic.com/au/en/forex-trading-tools/virtual-private-server | B | IC VPS is free with monthly volume: Standard 15 lots, Pro 30, Premium 75 (FX and metals only). Cancelled after 2 months below the threshold. ForexVPS is co-located in Equinix with cross-connects to IC servers in NY4, "1 millisecond latency". **The EU VPS page returned 404**, so EU terms are unverified |
| E18 | platform listing | IC Markets (EU) Ltd on MetaTrader 5 broker directory | MetaQuotes | live | https://www.metatrader5.com/en/find-broker/icmarkets-eu | B | Regulator CySEC. "NY4 & LD5 servers" (marketing line). "leverage up to 1:30". No server names listed |
| E19 | broker page | Spreads (AU entity, ASIC) | International Capital Markets Pty Ltd | live | https://www.icmarkets.com.au/en/trading-pricing/spreads | B | Full MT4 Raw commission table by currency, consistent with E2: EUR 3.25 (6.5 RT), CHF 3.30 and others. For cTrader and TradingView, the USD commission is converted at spot |
| E20 | review | IC Markets Review 2026 | CompareForexBrokers | updated 2026-11-16 | https://www.compareforexbrokers.com/reviews/ic-markets-review/ | C | Raw: $3.50 or **€3.25** per 100k. Measured EURUSD Raw spread 0.19 pips (test date not given). MT4/MT5 in NY4, cTrader in LD5 |

### F: Market context (14 read)

| id | type | title | author/org | date | URL | grade | key facts |
|---|---|---|---|---|---|---|---|
| F1 | central bank | Governing Council meeting calendar | ECB | accessed 2026-11-26 | https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html | A | Monetary policy meetings: **17 Dec 2026**, then 2027: **4 Feb**, **18 Mar**, 29 Apr, 10 Jun, 22 Jul, 9 Sep, 28 Oct, 16 Dec |
| F2 | central bank | Monetary policy decisions, 29 Oct 2026 | ECB | 2026-10-29 | https://www.ecb.europa.eu/press/pr/date/2026/html/ecb.mp261029~9a493adf17.en.html | A | Rates unchanged: **DFR 2.50%, MRO 2.65%, MLF 2.90%**. "Energy prices have continued to rise, posing upside risks to the inflation outlook and downside risks to the growth outlook". Financing conditions have tightened. Meeting-by-meeting, no pre-commitment. Decision at 14:15 CET, press conference 14:45 CET |
| F3 | central bank | FOMC meeting calendars | Federal Reserve Board | accessed 2026-11-26 | https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm | A | 2026: Dec **8-9** (with SEP). 2027: **Jan 26-27**, **Mar 16-17**, Apr 27-28, Jun 8-9, Jul 27-28, Sep 14-15, Oct 26-27 (strategy meeting), Nov 16-17 (as listed). Dates are tentative until confirmed. October 2026 minutes were released 18 Nov 2026 |
| F4 | central bank | FOMC statement, 28 Oct 2026 | Federal Reserve Board | 2026-10-28 | https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm | A | **Held at 3-3/4 to 4%**, vote 10-2 (Cook and Hammack dissented in favour of a +25 bp hike). "Inflation remains elevated." "Economic activity is expanding at a strong pace" |
| F5 | central bank | FOMC statement, 16 Sep 2026 | Federal Reserve Board | 2026-09-16 | https://www.federalreserve.gov/newsevents/pressreleases/monetary20260916a.htm | A | **Hike of 25 bp to 3-3/4 to 4%**, vote 12-0 |
| F6 | central bank | FOMC statement, 29 Jul 2026 | Federal Reserve Board | 2026-07-29 | https://www.federalreserve.gov/newsevents/pressreleases/monetary20260729a.htm | A | Held at 3-1/2 to 3-3/4%, vote 9-3 (Hammack, Kashkari and Logan wanted a hike). Inflation elevated, partly from supply shocks including energy. Conflict in the Middle East |
| F7 | central bank | FOMC statement, 17 Jun 2026 | Federal Reserve Board | 2026-06-17 | https://www.federalreserve.gov/newsevents/pressreleases/monetary20260617a.htm | A | Held at 3-1/2 to 3-3/4%, vote 12-0. "elevated uncertainty that owes, in part, to the conflict in the Middle East" |
| F8 | central bank data | Euro foreign exchange reference rates, full history (eurofxref-hist) | ECB | data to 2026-11-30 | https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip | A | EUR/USD fixing **1.0894 on 30 Nov 2026**. 2026 high 1.1974 (28 Jan). 2026 YTD **-7.06%**. Realized-volatility statistics are in §3 **[computed]** |
| F9 | market data | CoinGecko API, BTC/USD daily market chart (365 days) | CoinGecko | data to 2026-12-01 | https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=365&interval=daily | B | BTC about **60,356 USD** on 1 Dec 2026. 2026 YTD **-31.1%**. Statistics in §3 **[computed]** |
| F10 | market data | Coinbase Exchange API, BTC-USD daily candles | Coinbase | data to 2026-12-01 | https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400 | B | 1 Dec 2026 range 59,188.94 to 60,420. Average daily high-low range over the last 30 days is **4.51%** **[computed]** |
| F11 | statistics agency | Employment Situation release schedule | US BLS | accessed 2026-12-01 | https://www.bls.gov/schedule/news_release/empsit.htm | A | 08:30 ET: **4 Dec 2026, 8 Jan 2027, 5 Feb 2027, 5 Mar 2027**, 2 Apr 2027 |
| F12 | statistics agency | CPI release schedule | US BLS | accessed 2026-12-01 | https://www.bls.gov/schedule/news_release/cpi.htm | A | 08:30 ET: **10 Dec 2026, 13 Jan 2027, 11 Feb 2027, 10 Mar 2027**, 13 Apr 2027 |
| F13 | media/analysis | EUR/USD Q4 2026 Outlook: Euro at a Crossroads as Fed, ECB Tighten | Michael Boutros, StoneX | 2026-09-25 | https://www.stonex.com/en-gb/news-and-analysis/eur-usd-q4-2026-outlook-euro-at-a-crossroads-as-fed-ecb-tighten/ | B | ECB hiked 25 bp in **June and September 2026**, taking the DFR to 2.50%. Market priced about 93% for a December hike to 2.75% (as of 25 Sep). The Fed's September hike was its first since 2023. Euro-area HICP was 3.3% in August, up from 2.9% in July. Driver is the Middle East conflict and energy shock. Key levels at the time: support 1.1355/94, then 1.1228, 1.1110/64, 1.0954 |
| F14 | media | Bitcoin slides as much as 23% in November 2026, reviving 2022 bear market comparisons | Vivian Nguyen, Crypto Briefing | 2026-11-17 | https://cryptobriefing.com/bitcoin-falls-23-november-2026-bear-market/ | C | Mid-November low about $62k. Down 16-23% month to date. Six straight weekly losses. About $1.9bn in spot ETF net outflows. More than $2bn liquidated in 24 hours. Prior peak about $126k (Oct 2025). Support zone $60-62k |

**Total sources opened and read: 54** (D 20, E 20, F 14). Several broker pages put their hour tables in images (E6, E7, E8), so only the text part could be read.

**Could not open or not usable:**
- https://www.icmarkets.eu/en/forex-trading-tools/virtual-private-server returned 404.
- https://ic.com/eu/en/forex-trading-tools/virtual-private-server returned 404.
- cdn.icmarkets.com crypto specification sheet URLs (3 variants tried) returned 403.
- The ECB "monetary policy decisions" index page gave no list, so the 29 Oct press release was read directly instead.
- BLS pages returned 403 to curl but loaded through WebFetch.
- Search snippets that were never opened (TradingNews, FXStreet, Stocktwits and others) are **not** counted and are not used for any number.

---

## 2. MQL5 implementation checklist (with doc links)

**Order sending and error handling**
1. Always call `OrderCheck()` before `OrderSend()` and log `MqlTradeCheckResult.retcode`, `margin` and `margin_free` ([D3](https://www.mql5.com/en/docs/trading/ordercheck)). A `true` from OrderSend only means the structure was accepted. Decide on `result.retcode` ([D2](https://www.mql5.com/en/docs/trading/ordersend)).
2. Retcode policy ([D1](https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes)):
   - Treat 10009 DONE and 10008 PLACED as success.
   - Treat 10010 DONE_PARTIAL as partial success: re-read the position volume.
   - Retry with fresh prices, at most 2 or 3 times with backoff, on 10004 REQUOTE, 10020 PRICE_CHANGED, 10021 PRICE_OFF and 10024 TOO_MANY_REQUESTS.
   - Stop and alert on 10014, 10015, 10016 (bad volume, price or stops), 10019 NO_MONEY, 10027 AUTOTRADING_DISABLED, 10030 INVALID_FILL, 10033/10034/10040 (limits reached), 10044 CLOSE_ONLY and 10045 FIFO_CLOSE.
   - On 10018 MARKET_CLOSED, wait for the session.
3. Use `OrderCalcMargin()` for position sizing. It ignores existing positions ([D4](https://www.mql5.com/en/docs/trading/ordercalcmargin)).
4. Use `OrderCalcProfit()` for the money value of the SL distance. Add commission and swap yourself, because the docs do not say they are included ([D5](https://www.mql5.com/en/docs/trading/ordercalcprofit)).
5. Volume normalisation: clamp to `SYMBOL_VOLUME_MIN/MAX`, round down to `SYMBOL_VOLUME_STEP`, and respect `SYMBOL_VOLUME_LIMIT` ([D6](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants), [D20](https://www.mql5.com/en/articles/2555)).

**Filling, stops and freeze**

6. Choose the filling type at runtime from `SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE)` with bit tests: FOK=1, IOC=2, BOC=4. `ORDER_FILLING_RETURN` is not allowed in Market execution. Pending orders should use RETURN ([D6](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants)). Market-execution requests need action, symbol, volume, type and type_filling. Price is not required ([D19](https://www.mql5.com/en/docs/constants/structures/mqltraderequest)). IC's MT5 filling flags are **[UNVERIFIED]**, so read them in the terminal.
7. Stops level and freeze level: read `SYMBOL_TRADE_STOPS_LEVEL` and `SYMBOL_TRADE_FREEZE_LEVEL` on every request. Do not hard-code them. IC says both are 0 on Raw MT4/5 ([E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf)), but keep the checks from [D20](https://www.mql5.com/en/articles/2555): buy SL/TP measured from Bid, sell from Ask, and freeze checks before any modify.
8. Skip modifications that change nothing, to avoid 10025 NO_CHANGES ([D20](https://www.mql5.com/en/articles/2555)).

**Account mode, symbols and limits**

9. Netting or hedging: read `ACCOUNT_MARGIN_MODE`. On RETAIL_HEDGING, always set `request.position` (the ticket) for SLTP and close requests ([D17](https://www.mql5.com/en/docs/constants/environment_state/accountinformation), [D18](https://www.mql5.com/en/docs/constants/tradingconstants/enum_trade_request_actions), [D19](https://www.mql5.com/en/docs/constants/structures/mqltraderequest)). IC states that hedging is allowed and there is no FIFO ([E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account)). Still check `ACCOUNT_FIFO_CLOSE`. Filter positions by magic number and symbol.
10. Maximum orders: check `ACCOUNT_LIMIT_ORDERS` (0 means unlimited). IC EU lists "Max position orders per account 200" on MT ([E3](https://www.icmarkets.eu/en/trading-accounts/overview)).
11. Symbol suffixes: never hard-code `"EURUSD"`. Use `_Symbol` or an input string, check `SymbolSelect(name,true)`, and resolve the BTC name (BTCUSD) at OnInit. Whether IC EU MT5 uses suffixes is **[UNVERIFIED]**.
12. Check `ACCOUNT_TRADE_EXPERT`, `ACCOUNT_TRADE_ALLOWED`, `TERMINAL_TRADE_ALLOWED` and `MQL_TRADE_ALLOWED` in OnInit ([D17](https://www.mql5.com/en/docs/constants/environment_state/accountinformation)).

**Time handling (critical for a European-session EA)**

13. IC server time is GMT+2, or GMT+3 while **US** DST is in effect (aligned to the 5pm New York close). The server moved back to GMT+2 after Sun 1 Nov 2026 ([E7](https://ic.com/blog/us-daylight-savings-server-time-changing-to-gmt2-2026/), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf)). Next switch to GMT+3: **Sun 14 Mar 2027** **[computed from the US DST rule; IC notice not yet published]**.
14. In the tester, `TimeGMT() == TimeTradeServer() == TimeLocal()` ([D10](https://www.mql5.com/en/docs/runtime/testing)). Do not derive the GMT offset from TimeGMT() in backtests. Write a deterministic function `ServerToUTC(t)` that applies +2 or +3 by the US DST rule (second Sunday of March to first Sunday of November), and define session windows in UTC or London time.
15. Mismatch windows: while the US is on DST and Europe is not (about 2 to 3 weeks in March, and the week between the last Sunday of October and the first Sunday of November), the London open moves from 10:00 to **11:00 server time**. Example **[computed]**: 14-28 Mar 2027.

**Economic calendar and news filter**

16. Calendar functions return **4014 FUNCTION_NOT_ALLOWED** in the tester ([D9](https://www.mql5.com/en/book/advanced/calendar)). Times are in server time ([D7](https://www.mql5.com/en/docs/calendar), [D8](https://www.mql5.com/en/docs/calendar/calendarvaluehistory)). Plan:
    - Live: call `CalendarValueHistory(values, from, to, NULL, "EUR")` and again for "USD", filtered by importance.
    - Offline: a script exports the events to a CSV in `FILES\Common`. The EA reads that CSV when `MQLInfoInteger(MQL_TESTER)` is true.
    - Normalise all times to UTC (DST caveat in [D9](https://www.mql5.com/en/book/advanced/calendar)).

**Tester realism**

17. Use `Model=4` (every tick based on real ticks) and a fixed `ExecutionMode` in ms equal to the VPS ping, or random delay as a stress test. Random delay is 0-8 s with 90% probability and 9-18 s with 10% ([D11](https://www.metatrader5.com/en/terminal/help/algotrading/testing), [D16](https://www.metatrader5.com/en/terminal/help/start_advanced/start)).
18. Set the tester commission to match the account: EUR 3.25 per lot per side (see §3) and "per lot", or use "predefined commissions" if the account's history server provides them ([D11](https://www.metatrader5.com/en/terminal/help/algotrading/testing)).

**Optimization**

19. Compute a custom criterion in `OnTester()` with `TesterStatistics(STAT_PROFIT, STAT_PROFIT_FACTOR, STAT_TRADES, STAT_EQUITY_DDREL_PERCENT, …)`. Return a penalised score, for example 0 when trades are below a minimum ([D12](https://www.mql5.com/en/docs/basis/function/events), [D13](https://www.mql5.com/en/docs/common/testerstatistics)). Use `FrameAdd()` in OnTester and `OnTesterPass/OnTesterDeinit` to collect per-pass data for walk-forward analysis ([D12](https://www.mql5.com/en/docs/basis/function/events)).
20. Command-line batch run ([D16](https://www.metatrader5.com/en/terminal/help/start_advanced/start)): `terminal64.exe /config:tester.ini` with a `[Tester]` section such as:
    ```
    Expert=MyEA
    Symbol=EURUSD
    Period=M5
    Model=4
    ExecutionMode=50
    Optimization=2
    OptimizationCriterion=6
    FromDate=2023.01.01
    ToDate=2026.11.30
    ForwardMode=4
    ForwardDate=2026.01.01
    Deposit=2000
    Currency=EUR
    Leverage=1:30
    Report=reports\run1
    ReplaceReport=1
    ShutdownTerminal=1
    ```
    The report subfolder must already exist.

**ONNX (optional)**

21. Embed the model with `#resource` plus `OnnxCreateFromBuffer`, set the shapes with `OnnxSetInputShape/OutputShape`, call `OnnxRun`, and release with `OnnxRelease` ([D14](https://www.mql5.com/en/docs/onnx)). It runs in the Strategy Tester. Runtime and opset limits are **[UNVERIFIED]**: test the exported opset locally.

**Market-validation hygiene**

22. No DLLs. Put custom indicators in resources. Check bar and array bounds. Guard every division. Make sure the EA runs on any symbol and timeframe without crashing ([D20](https://www.mql5.com/en/articles/2555)).
23. The tester does not execute Alert, SendNotification, SendMail or WebRequest, and optimization suppresses Print ([D10](https://www.mql5.com/en/docs/runtime/testing)). Use file logging for diagnostics.

---

## 3. IC Markets Raw: exact cost and symbol parameters (EURUSD, BTCUSD)

**Entity:** IC Markets (EU) Ltd, Cyprus HE 356877, CySEC licence 362/18. Retail-loss disclaimer: **73.46%** of retail investor accounts lose money ([E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E2](https://www.icmarkets.eu/en/trading-pricing/trading-costs), [E3](https://www.icmarkets.eu/en/trading-accounts/overview), [E9](https://www.icmarkets.eu/en/trading-markets/cryptocurrency)).

### EURUSD (Raw Spread, MT5, EUR account)

| Parameter | Value | Source |
|---|---|---|
| Commission, EUR account | **EUR 3.25 per lot per side = EUR 6.50 per lot round turn** (0.01 lot: EUR 0.0325 per side). This is IC's MetaTrader Raw table, labelled MT4. The global spec sheet says "6.50EUR … per lot round turn" without naming a platform | [E2](https://www.icmarkets.eu/en/trading-pricing/trading-costs), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf), [E19](https://www.icmarkets.com.au/en/trading-pricing/spreads), [E20](https://www.compareforexbrokers.com/reviews/ic-markets-review/) |
| Commission, USD account | **USD 3.50 per lot per side = USD 7.00 round turn** | [E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E3](https://www.icmarkets.eu/en/trading-accounts/overview) |
| Caveat | No official table labelled "MT5, EUR". **Verify on the first live or demo deal** (`HistoryDealGetDouble(DEAL_COMMISSION)`). If MT5 charges USD 3.50 converted at spot, that is about EUR 3.21 per side at 1.0894 **[computed]** | |
| Raw spread | Average **0.1 pip** (Raw page). The EU forex table shows avg **0.06**, min 0. A review measured 0.19 (C grade) | [E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E4](https://www.icmarkets.eu/en/trading-markets/forex), [E20](https://www.compareforexbrokers.com/reviews/ic-markets-review/) |
| All-in round-turn cost | Commission 6.50 EUR plus 0.1 pip × (10 USD/pip ÷ 1.0894 = 9.18 EUR/pip), about 0.92 EUR. **Total about EUR 7.42 per lot, about 0.81 pip.** For 0.10 lot, about EUR 0.74 **[computed]** | |
| Contract size | **100,000** | [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) |
| Min lot / step / max | **0.01 / 0.01 / 200 lots** (majors) | [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) |
| Stop level / freeze level | **0 / 0** | [E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) |
| Leverage (EU retail) | **1:30**, so margin for 1 lot EURUSD is 100,000 EUR ÷ 30 = **EUR 3,333**. With 2,000 EUR equity the largest position is about 0.6 lot, before any safety buffer **[computed]** | [E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E4](https://www.icmarkets.eu/en/trading-markets/forex) |
| Margin call / stop-out | 100% / **50%** | [E3](https://www.icmarkets.eu/en/trading-accounts/overview), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) |
| Swap (latest official table, 16 Jan 2026) | **Long -8.654, short +2.846** (probably points; 1 point = 0.00001 = USD 1 per lot). The cost page's illustrative example says -6.25 / +2.56. **Triple swap on Wednesday.** The Fed has since hiked to 3.75-4.00% against an ECB DFR of 2.50%, so the long swap has probably become more negative **[UNVERIFIED]**. Read `SYMBOL_SWAP_LONG/SHORT` live. An intraday EA that is flat before 23:59 server time pays no swap | [E11](https://ic.com/eu/en/blog/trading-data/mt4-5-swaps), [E2](https://www.icmarkets.eu/en/trading-pricing/trading-costs) |
| Server time | GMT+2 in winter, GMT+3 during US DST. Currently **GMT+2 since 1 Nov 2026** | [E7](https://ic.com/blog/us-daylight-savings-server-time-changing-to-gmt2-2026/), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) |
| Trading hours | FX opens **Monday 00:01** and closes **Friday 23:57** server time. **Daily break 23:59-00:01** server time | [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) |
| Execution venue | MT4/5 Raw servers in **Equinix NY4** (New York). cTrader is in LD5 London. MetaQuotes' directory mentions "NY4 & LD5" | [E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E20](https://www.compareforexbrokers.com/reviews/ic-markets-review/), [E18](https://www.metatrader5.com/en/find-broker/icmarkets-eu) |
| EA / algo | Allowed: "built for day traders, scalpers and expert advisors". No minimum order distance, no FIFO, hedging allowed | [E1](https://www.icmarkets.eu/en/trading-accounts/raw-spread-account), [E3](https://www.icmarkets.eu/en/trading-accounts/overview) |
| VPS | IC VPS is free with ≥15, 30 or 75 lots a month (FX and metals) on the AU/Global page. ForexVPS is in Equinix with cross-connects to NY4, about 1 ms. **EU page returned 404, so EU terms are unverified.** Recommendation: a VPS in New York (NY4 proximity) for the MT5 Raw servers | [E17](https://ic.com/au/en/forex-trading-tools/virtual-private-server) |
| Max orders | 200 position orders per account (MT) | [E3](https://www.icmarkets.eu/en/trading-accounts/overview) |

### BTCUSD CFD (IC Markets EU)

| Parameter | Value | Source |
|---|---|---|
| Trading days | "7 days a week*", with the caveat "some symbols may not be available on weekends". Sessions are only shown in the platform | [E9](https://www.icmarkets.eu/en/trading-markets/cryptocurrency) |
| Spread | **MIN 1.85 / AVG 6.46** on the EU page (units not stated, probably USD). The global entity shows 12 / 12.01. Treat both as indicative. At about 60,000 USD, 6.46 USD is about 1.1 bp **[computed]**. Log the real spread from the terminal | [E9](https://www.icmarkets.eu/en/trading-markets/cryptocurrency), [E10](https://ic.com/en/trading-markets/cryptocurrency) |
| Commission | **"No commissions"** (the cost sits in the spread) | [E9](https://www.icmarkets.eu/en/trading-markets/cryptocurrency) |
| Leverage (EU retail) | **1:2**, so margin is 50% of notional. Example: 0.01 lot = 0.01 BTC ≈ USD 604 notional, margin ≈ USD 302 ≈ EUR 277 **[computed; contract size assumed from E16]** | [E9](https://www.icmarkets.eu/en/trading-markets/cryptocurrency) |
| Contract size / min lot | 1 lot = **1 BTC**, min **0.01**, max 10 lots, according to the **2018 AU sheet (outdated)**. Verify `SYMBOL_TRADE_CONTRACT_SIZE` and `SYMBOL_VOLUME_MIN` | [E16](https://www.icmarkets.com/blog/wp-content/uploads/2018/03/Cryptocurrency-Specification-Sheet.pdf) |
| Swap / financing | **No current official figure found.** The 2018 sheet said -20% a year with triple swap on Friday (stale). Not in the Jan 2026 EU swap table. Read `SYMBOL_SWAP_MODE/LONG/SHORT` in the terminal. An intraday design avoids it | [E16](https://www.icmarkets.com/blog/wp-content/uploads/2018/03/Cryptocurrency-Specification-Sheet.pdf), [E11](https://ic.com/eu/en/blog/trading-data/mt4-5-swaps) |
| Weekend maintenance | Ad-hoc windows have been announced, for example Sat 16 Mar 2024 00:00-01:00 server time (crypto unavailable). The EA must handle 10018 MARKET_CLOSED and PRICE_OFF on weekends | [E14](https://ic.com/eu/en/blog/trading-schedule/scheduled-maintenance-for-crypto-cfd-4/) |
| Global entity (not applicable) | Raw Trading Ltd: 1:500, "MT5 Max Net Position 100 BTC" | [E10](https://ic.com/en/trading-markets/cryptocurrency) |

---

## 4. Market context, November 2026

**Federal Reserve** ([F4](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm), [F5](https://www.federalreserve.gov/newsevents/pressreleases/monetary20260916a.htm), [F6](https://www.federalreserve.gov/newsevents/pressreleases/monetary20260729a.htm), [F7](https://www.federalreserve.gov/newsevents/pressreleases/monetary20260617a.htm), [F3](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm))

| Date | Decision | Vote |
|---|---|---|
| 17 Jun 2026 | Held at 3.50-3.75% | 12-0 |
| 29 Jul 2026 | Held | 9-3 (3 dissents for a hike) |
| 16 Sep 2026 | **Hiked +25 bp to 3.75-4.00%** | 12-0 |
| 28 Oct 2026 | **Held at 3.75-4.00%** | 10-2 (Cook and Hammack wanted another hike) |

The 28 Oct statement says "Inflation remains elevated" and "Economic activity is expanding at a strong pace". The bias is hawkish. Next meeting: **8-9 Dec 2026** (with SEP), then 26-27 Jan and 16-17 Mar 2027.

**ECB** ([F2](https://www.ecb.europa.eu/press/pr/date/2026/html/ecb.mp261029~9a493adf17.en.html), [F13](https://www.stonex.com/en-gb/news-and-analysis/eur-usd-q4-2026-outlook-euro-at-a-crossroads-as-fed-ecb-tighten/), [F1](https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html))
- The ECB hiked in June and September 2026 (per StoneX) and **held on 29 Oct 2026**: DFR **2.50%**, MRO 2.65%, MLF 2.90%.
- The ECB cites an energy shock with "upside risks to the inflation outlook and downside risks to the growth outlook". Financing conditions have tightened.
- Euro-area HICP was 3.3% in August 2026 (StoneX). The October HICP figure was **not verified from an opened source**.
- Next meeting: **17 Dec 2026**, then 4 Feb and 18 Mar 2027.
- Policy gap: Fed upper bound 4.00% vs ECB DFR 2.50%, a 150 bp gap **[computed]**. This weighs on EUR/USD and makes the EURUSD long swap negative.

**EURUSD regime** (ECB 14:15 CET fixings, [F8](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip). All figures **[computed]**.)
- Last fixing **1.0894 (30 Nov 2026)**. This is the lowest fixing of 2026. The 2026 high was 1.1974 (28 Jan). From 1.1721 on 2 Jan, YTD is **-7.06%**. 2025 was +13.85%.
- Month-end fixings: Jan 1.1919, Mar 1.1498, Jun 1.1394, Sep 1.1355, Oct 1.1172, Nov 1.0894. This is a steady downtrend in the second half of the year. SMA50 is 1.1170 and SMA200 is 1.1479: price is below both.
- Realized volatility (close-to-close, annualized √252): 20d **6.0%**, 60d 5.2%, 120d 5.1%, 250d 5.6%. 2026 YTD is 5.6%, against 7.9% for 2025.
- Monthly realized volatility fell to about 3.9-4.0% in Aug-Sep and rose back to 6.0% in November.
- Fixing data understates intraday range. Calibrate ATR on IC tick or M1 data.
- Implication for the EA: a trending, low-to-moderate volatility regime with an energy and Fed-driven USD bid. Breakout or trend-following logic is favoured over pure mean reversion, but this must be validated out of sample.

**BTC regime** ([F9](https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=365&interval=daily), [F10](https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400), [F14](https://cryptobriefing.com/bitcoin-falls-23-november-2026-bear-market/). Statistics are **[computed]**.)
- About **60,356 USD on 1 Dec 2026**. 2026 YTD **-31.1%** from 87,575. 365-day high 96,899 (15 Jan 2026). 2026 low 58,566 (1 Jul 2026).
- November 2026: from 77,275 to about 59,963, **-22.4%**. Price is below SMA50 (72,878) and SMA200 (71,513).
- Realized volatility (√365): 30d **46.5%**, 90d 40.0%, 1y 44.1%. Average daily high-low range over the last 30 days is **4.5%** (Coinbase).
- Crypto Briefing (17 Nov 2026): six straight weekly losses, about $1.9bn in spot ETF outflows, more than $2bn liquidated in one 24-hour window, peak about $126k in Oct 2025, support zone $60-62k. The regime is a **bear market with high volatility**.
- At 1:2 leverage with a 2,000 EUR account, position size must be driven by volatility. A 4.5% daily range on 0.01 BTC is about USD 27 **[computed]**.

**Not found or not verified:** the October 2026 euro-area HICP print, market-implied probabilities for the December Fed and ECB decisions as of late November (only search snippets, not opened), and the Eurostat flash-HICP dates for Dec 2026 to Mar 2027.

---

## 5. Dates to block, Dec 2026 to Mar 2027

Server time is IC MT5: GMT+2 until 14 Mar 2027, then GMT+3 **[computed]**. US data at 08:30 ET always falls at **15:30 server time**, because the US and the IC server switch DST together. FOMC decisions at 14:00 ET fall at **21:00 server time**. ECB decisions at 14:15 CET fall at 15:15 server time in winter, but at **16:15 server time between 14 and 28 Mar 2027** **[computed]**.

| Date (weekday) | Event | Time (server) | Source | Action |
|---|---|---|---|---|
| Fri 4 Dec 2026 | US Employment Situation (Nov) | 15:30 | [F11](https://www.bls.gov/schedule/news_release/empsit.htm) | Block about 15:00-16:30 |
| Tue-Wed 8-9 Dec 2026 | FOMC (SEP); decision on Wed 9 Dec | 21:00 Wed | [F3](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) | Outside the EU session. Flat overnight. Be careful on Thu 10 Dec morning |
| Thu 10 Dec 2026 | US CPI (Nov) | 15:30 | [F12](https://www.bls.gov/schedule/news_release/cpi.htm) | Block |
| Thu 17 Dec 2026 | **ECB decision** and press conference (14:45 CET) | 15:15 / 15:45 | [F1](https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html), [F2](https://www.ecb.europa.eu/press/pr/date/2026/html/ecb.mp261029~9a493adf17.en.html) | Block about 14:45-17:00 |
| Thu 24 Dec 2026 to Mon 4 Jan 2027 | Christmas / New Year thin liquidity. 25 Dec (Fri) and 1 Jan (Fri) are expected to be closed or reduced | n/a | [E6](https://ic.com/blog/holiday-trading-schedule-dec-2025-jan-2026/) (2025-26 pattern). **The 2026-27 IC schedule had not been published by 26 Nov** ([E5](https://ic.com/blog/category/trading-schedule/)) | Disable EURUSD trading. Recheck the IC notice in mid-December |
| Fri 8 Jan 2027 | US Employment Situation (Dec) | 15:30 | [F11](https://www.bls.gov/schedule/news_release/empsit.htm) | Block |
| Wed 13 Jan 2027 | US CPI (Dec) | 15:30 | [F12](https://www.bls.gov/schedule/news_release/cpi.htm) | Block |
| Mon 18 Jan 2027 | US holiday (MLK Day): thin US afternoon | n/a | **[computed from the 3rd-Monday rule; IC notice pending]** | Reduce size |
| Tue-Wed 26-27 Jan 2027 | FOMC; decision on Wed 27 Jan | 21:00 Wed | [F3](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) | Flat overnight |
| Thu 4 Feb 2027 | **ECB decision** | 15:15 | [F1](https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html) | Block |
| Fri 5 Feb 2027 | US Employment Situation (Jan) | 15:30 | [F11](https://www.bls.gov/schedule/news_release/empsit.htm) | Block |
| Thu 11 Feb 2027 | US CPI (Jan) | 15:30 | [F12](https://www.bls.gov/schedule/news_release/cpi.htm) | Block |
| Mon 15 Feb 2027 | US holiday (Presidents' Day) | n/a | **[computed]** | Reduce size |
| Fri 5 Mar 2027 | US Employment Situation (Feb) | 15:30 | [F11](https://www.bls.gov/schedule/news_release/empsit.htm) | Block |
| Wed 10 Mar 2027 | US CPI (Feb) | 15:30 | [F12](https://www.bls.gov/schedule/news_release/cpi.htm) | Block |
| **Sun 14 Mar 2027** | US DST starts, **IC server moves to GMT+3** | n/a | **[computed]**; mechanism per [E7](https://ic.com/blog/us-daylight-savings-server-time-changing-to-gmt2-2026/), [E15](https://cdn.icmarkets.com/uploads/Forex+Product+Specification+Sheet.pdf) | Session filter must shift. London 08:00 = **11:00 server time** until 28 Mar |
| Tue-Wed 16-17 Mar 2027 | FOMC; decision on Wed 17 Mar | 21:00 Wed | [F3](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) | Flat overnight |
| Thu 18 Mar 2027 | **ECB decision** (inside the DST-mismatch window) | **16:15** | [F1](https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html) | Block about 15:45-18:00 |
| Fri 26 Mar 2027 | Good Friday: expect closures or reduced hours | n/a | **[computed: Easter Sunday is 28 Mar 2027]**; IC notice pending | Disable trading |
| Sun 28 Mar 2027 | EU DST starts. London 08:00 = 10:00 server time again | n/a | **[computed]** | Session filter returns to normal |

**BTCUSD module:** add weekend maintenance handling (ad-hoc Saturday windows, [E14](https://ic.com/eu/en/blog/trading-schedule/scheduled-maintenance-for-crypto-cfd-4/)) and block the same US releases (CPI, NFP, FOMC). Crypto reacts strongly to them; that is an inference, not a sourced fact.
