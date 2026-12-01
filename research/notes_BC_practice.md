# Notes B + C: practitioner methods and real-world EA / AI-bot outcomes

Research date: 26 Nov - 1 Dec 2026. Scope: why retail algorithmic trading bots (MT5 EAs, "AI bots") succeed or fail live, and what that means for our EURUSD M5 rebound-sell EA (about 650 trades/yr, 73% win rate per position, PF about 1.3 in backtest, hard SL, partial close at +1R, up to 10 positions/day) and for the user's goals (>80% win rate, maximum monthly return, 24/7, 2000 EUR at IC Markets Raw).

Rules followed:
- Every source below was actually opened, and its text was read, unless its status says otherwise.
- Podcasts are marked "notes only". No transcript was available for any of them, and no video or audio was watched or listened to.
- Numbers come only from the text that was read. Where sources conflict, both figures are given.
- Arithmetic I did myself is labelled "(own calc.)".

Grades:
- A: peer-reviewed paper, or an official regulator or broker document.
- B: recognised practitioner, with data.
- C: forum or blog post with some evidence.
- D: marketing, or no evidence.

## 1. Source table

### Group B - practitioners and research (18 entries: 15 texts read, 3 podcasts with notes only)

| id | type | title | author | date | URL | grade | status | key ideas (numbers) | red flags spotted |
|---|---|---|---|---|---|---|---|---|---|
| B01 | research paper (Quantopian, SSRN) | All that Glitters Is Not Gold: Comparing Backtest and Out-of-Sample Performance on a Large Cohort of Trading Algorithms | T. Wiecki, A. Campbell, J. Lent, J. Stauth | 2016 | https://c.mql5.com/forextsd/forum/208/All%20that%20Glitters%20Is%20Not%20Gold%20-%20Comparing%20Backtest%20and%20Out-of-Sample%20Performance%20on%20a%20Large%20Cohort%20o.pdf | B | full PDF read (mirror) | 888 algos with at least 6 months OOS. In-sample Sharpe explains little of OOS Sharpe (R² about 0.02; all common metrics R² < 0.025). Volatility IS->OOS R² = 0.67 and max drawdown R² = 0.34, so risk is predictable but return is not. More backtesting means a larger Sharpe shortfall (evidence of overfitting). Best single predictor: Sharpe of the last IS year. | Practitioners pick the best backtest, which is the least reliable signal. |
| B02 | Quantpedia article | Quantopian's Academic Paper About In vs. Out-of-Sample Performance of Trading Algorithms | Quantpedia (no byline) | 2016-05-04 | https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/ | B | read | Confirms B01. Overall OOS predictability R² < 0.25. An ML classifier on backtest features reached R² 0.17. A portfolio chosen that way had OOS Sharpe 1.2 and beat a portfolio picked on top backtest Sharpe. Tail ratio and kurtosis matter. | The ML result may itself be period-specific (authors' caveat). |
| B03 | peer-reviewed paper | The Probability of Backtest Overfitting | D. Bailey, J. Borwein, M. Lopez de Prado, Q. Zhu | revised 2015-02-27 (later J. Computational Finance) | https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf | A | full PDF read | CSCV method gives the PBO. Worked example: 100% of IS Sharpes positive, about 78% of OOS Sharpes negative, PBO 74%. IS Sharpe of 1-3 "tell us nothing". Higher IS Sharpe went with lower OOS Sharpe. Suggests rejecting models with PBO > 0.05. Even a 5-parameter MA system has billions of combinations, and researchers rarely report how many trials they ran. | A high backtest Sharpe and an unreported number of trials. |
| B04 | peer-reviewed paper | Backtesting (J. Portfolio Management) | C. Harvey, Y. Liu | Fall 2015 | https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF | A | full PDF read | The industry rule of thumb is to cut backtest Sharpe by 50%. The right haircut is non-linear: usually above 50% (sometimes much more) when annual Sharpe < 0.4, and at most 25% when Sharpe > 1.0. Multiple testing: at least 316 factors have been tried in equity research. | Marginal strategies are mostly false discoveries. |
| B05 | working paper (GARP / SSRN; JPM 2018) | The 10 Reasons Most Machine Learning Funds Fail | M. Lopez de Prado | 2018-01-27 version | https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf | B | full PDF read | Pitfall 2: it takes about 20 iterations of "backtest and tweak" to find a false strategy at 5% significance. A walk-forward OOS does not fix this. Pitfall 9: walk-forward tests a single historical path and is easy to overfit. Pitfall 10: you must count the trials. Use the Deflated or Probabilistic Sharpe Ratio. PSR falls with negative skew and fat tails, which is exactly the profile of high win-rate strategies. | "Walk-forward passed" is not proof; the number of trials is missing. |
| B06 | practitioner blog | How fast should we trade? (This Blog is Systematic) | Robert Carver | 2020-04-02 | https://qoppac.blogspot.com/2020/04/how-fast-should-we-trade.html | B | read | Speed limit: "do not spend more than one third of your expected pre-cost returns on costs". Max trades/yr = (SR/3 - holding cost) / cost per trade. A realistic pre-cost SR for one rule on one instrument is about 0.24. Theory predicted SR 1.68 for a fast MA rule; the actual SR was 0.07. Faster rules lose money after costs. Overfitting is named as a major mistake. | Theoretical "more trades, more Sharpe" rarely survives costs. |
| B07 | practitioner blog | The life and death of a strategy | Ernest Chan | 2012-04-20 | https://epchan.blogspot.com/2012/04/life-and-death-of-strategy.html | B | read | A buy-on-gap strategy made 19% APR at SR 1.4 with 4% max DD (2007-2008), then -6% APR after its peak in Oct 2008. Causes: crowding, structural change, regime change. Warning sign: a drawdown longer than the backtest's maximum drawdown duration, which calls for drastic leverage cuts. A dying strategy "seldom comes back"; retire it rather than tweak it. Chan wants SR > 1 before going live, and 1.5 if it is the only strategy. | A good backtest record can decay permanently. |
| B08 | practitioner blog | Stop loss, profit cap, survivorship bias, and black swans | Ernest Chan | 2011-09-30 | https://epchan.blogspot.com/2011/09/stop-loss-profit-cap-survivorship-bias.html | B | read | For mean-reversion strategies, stops lower backtest returns, but a stop beyond any backtested loss guards against black swans and series that stopped reverting (survivorship bias). The stop should be "loose enough to have no effect on backtest, tight enough not to end your career". Use intraday stops. FX and futures suit stops better than equities. Trade less than half the Kelly leverage when SR < 1. | Mean-reversion behaves like selling options: unlimited tail risk without a stop. |
| B09 | podcast (Algo Advantage #036) | Kevin Davey Part I - It's All About Process in Algo Trading | Simon M (host), guest Kevin Davey | 2025-04-18 | https://algoadvantage.substack.com/p/036-kevin-davey-part-i-its-all-about | B | notes only (no transcript) | One-shot walk-forward (no re-tweaking after seeing OOS), then Monte Carlo on trades, then incubation for 6-12 months without real money. 85-90% of his students say incubation helped them reject bad strategies or confirm good ones. Library of 200+ strategies with about 20 live, across 40-50 futures markets and 7 sectors. Monthly review. A cocoa rally broke old algorithms. | n/a |
| B10 | podcast (Algo Advantage #037) | Kevin Davey II - Selecting Optimal Strategies for Peak Performance | Simon M (host), guest Kevin Davey | 2025-04-24 | https://algoadvantage.substack.com/p/037-kevin-davey-ii-selecting-optimal | B | notes only (no transcript) | Sets target return and acceptable DD before coding. 6-9 months of paper trading. Sizes so that max DD is half of his comfort zone. Monthly Monte Carlo for worst-case DD. Correlation screening and equal risk across 7 sectors. Funds typically make 10-20%/yr; a return/DD ratio of 1:1 is prudent; his personal target is 50%/yr with 25% max DD. | n/a |
| B11 | podcast (Better System Trader #214) | Trading Triumphs: Kevin Davey's Journey To Success Part 2 | Better System Trader | 2023-12-05 | https://directory.libsyn.com/episode/index/show/bettersystemtrader/id/28933843 | C | title/notes only | Early scale-trading led to repeated losses and margin calls. He then moved to data-driven algo trading, risk management and diversification. | n/a |
| B12 | book review (secondary) | Review of D. Aronson, Evidence-Based Technical Analysis | Steve LeCompte (CXO Advisory) | 2006-12-11 | https://www.cxoadvisory.com/?p=2526 | B | review read; book itself not accessible (O'Reilly 403) | 6,402 rules tested on the S&P 500 with costs, detrended data, and White's Reality Check or Monte Carlo permutation. After correcting for data-mining bias, no rule was significant. The bias grows with the number of rules tested. | The "best rule" chosen from many is biased upward. |
| B13 | practitioner interview (text) | More insights from Andreas Clenow | Tim du Toit (Quant Investing) | n.d. | https://www.quant-investing.com/blog/more-insights-from-andreas-clenow-author-of-stocks-on-the-move-beating-the-market-with-hedge-fund-momentum-strategies | B | read | "If you aim at 50% p.a. or more, your probability of sooner or later losing everything rapidly approaches one." 15%/yr over decades is "very good". The best traders average "a little more than 20%". Prefers volatility-parity sizing and diversification. "The number one reason why most retail traders fail is ... unrealistic expectations." | Return targets far above 20%/yr. |
| B14 | broker documentation (Darwinex) | What is VaR (Value-at-Risk)? | Darwinex | n.d. (2026 page) | https://help.darwinex.com/var | B | read | DARWINs are capped at 6.5% monthly VaR at 95% (a loss of 6.5% or more about 1 month in 20). Risk rises with trade frequency, leverage, duration and correlation. Darwinex's own disclosure: 55% of retail accounts lose money with this provider. | n/a |
| B15 | vendor documentation (TradeStation WFO; Pardo-style WFA) | Walk-Forward Optimizer: test results criteria | TradeStation | n.d. | https://help.tradestation.com/09_01/tswfo/topics/walkforward_test_results.htm | B | read (page does not credit Pardo; Pardo's book was not accessible) | Default pass criteria: total profit > 0; walk-forward efficiency >= 50%; >= 50% of WF runs profitable (80% = "distinction"); no single period >= 50% of net profit; max DD <= 40% in every run. All tests must pass. | n/a |
| B16 | forum (QuantConnect, staff answer) | Has anyone experienced drastically different results when running algorithms with real money? | Jared Broad (QuantConnect) | n.d. | https://www.quantconnect.com/forum/discussion/3532/running-an-algorithm-live/p1 | B | read | Backtest-vs-live gaps come from spread and fills, slippage and latency, unmodelled fees, and changed market dynamics. Fix: review live trading trade by trade. | n/a |
| B17 | MQL5 article | Applying the Monte Carlo method for optimizing trading strategies | Aleksey Nikolayev | 2018-08-07 | https://www.mql5.com/en/articles/4347 | C | read | Bootstraps trade sequences (tens of thousands). Criteria: mean/scatter of simulated profit, drawdown-limited profit, Wilcoxon-Mann-Whitney stationarity between the early and late parts of the trade list. Assumes independent trades; "a rough strategy appraisal tool". | The independence assumption fails for clustered trades. |
| B18 | MQL5 article | Stress Testing Trade Sequences with Monte Carlo in MQL5 | Duy Van Nguy | 2026-05-04 | https://www.mql5.com/en/articles/22291 | C | read | 1,000 bootstrap runs with optional commission and slippage. Use at least 200 trades. Plan around the 95th-percentile DD. The author saw stress DDs of about 1.5-2.5x the backtest DD. Example: 182 trades gave a 25.4% probability of a 20% DD. If VaR is too high, reduce lot size. | Planning around the single backtest DD. |

### Group C - real-world experience, regulators, reviews (21 entries, all read)

| id | type | title | author | date | URL | grade | status | key ideas (numbers) | red flags spotted |
|---|---|---|---|---|---|---|---|---|---|
| C01 | regulator advisory (CFTC) | Customer Advisory: AI Won't Turn Trading Bots into Money Machines | CFTC Office of Customer Education and Outreach | Jan 2024 (release 8854-24 per search; current page text now says "SI") | https://www.cftc.gov/LearnandProtect/AdvisoriesAndArticles/AITradingBots.html | A | read | "Can't predict the future or sudden market changes." Claims of "100 percent 'win' rates". Mirror Trading International: more than $1.7bn in bitcoin from at least 23,000 people; it promised at least 10%/month, and its balances were faked with MetaTrader demo accounts. Red flags: guaranteed returns, "no experience needed", referral bonuses. | 100% win rate, 10%/month, demo-account "proof". |
| C02 | regulator press release (CFTC 7429-16) | CFTC charges TradeMasters USA and Mirko Schacke (automated trading software) | CFTC | 2016-08-17 | https://www.cftc.gov/PressRoom/PressReleases/7429-16 | A | read | Software sold for $1,500-$20,000. Claimed 300% in 3 months and $5-10k/month for most users. At least $155,626 taken from 36 people. Missing testimonial disclosures. The owner traded by hand for clients when the software underperformed. | Testimonials, monthly-income claims. |
| C03 | regulator press release (CFTC 8179-20) | CFTC charges Silver Star FX / David Mayer ("fully automated" forex system) | CFTC | 2020-06-11 | https://www.cftc.gov/PressRoom/PressReleases/8179-20 | A | read | Misrepresented the automated system's performance history. The seller never opened a live account with the system. | A track record with no live account behind it. |
| C04 | regulator press release (ESMA) | ESMA agrees to prohibit binary options and restrict CFDs to protect retail investors | ESMA | 2018-03-27 | https://www.esma.europa.eu/node/84933 | A | read | 74-89% of retail CFD accounts typically lose money; average loss per client EUR 1,600-29,000. Measures: leverage 30:1 on major FX, margin close-out at 50% of required margin, negative balance protection. | n/a |
| C05 | regulator warning (ESMA factsheet) | Using Artificial Intelligence for Investing: What you should consider | ESMA | 2025-03-25 | https://www.esma.europa.eu/sites/default/files/2025-03/ESMA_Warning_on_the_use_of_AI_-_EN.pdf | A | full PDF read | "No one and nothing, including AI tools, can accurately predict financial markets." Warns against AI "signal" apps sold for expensive subscriptions and promises of "excessively high returns". Public AI tools are not supervised and have no duty to act in your interest. | AI branding, signal subscriptions. |
| C06 | regulator warning (AMF France) | L'AMF met en garde le public sur des offres frauduleuses d'investissement par le biais de robots de trading | AMF | 2023-03-02 | https://www.amf-france.org/fr/actualites-publications/communiques/communiques-de-lamf/lamf-met-en-garde-le-public-sur-des-offres-frauduleuses-dinvestissement-par-le-biais-de-robots-de | A | read | Forex "robot" offers promising "5% to 15% per month" and "up to 400% per year". Paid licences, unauthorised "partner" brokers, deposits in crypto, MLM affiliation. | Monthly-return promises, "passive income". |
| C07 | regulator warning (FCA) | FX AUTOMATED BOT TRADING (unauthorised firm warning) | FCA | 2023-05-18 | https://www.fca.org.uk/news/warnings/fx-automated-bot-trading | A | read | Unauthorised firm: no access to FOS or FSCS. One of many FCA warnings on "AI trader / trading bot" names (the search listed more than 15). | Unregistered bot vendors. |
| C08 | broker disclosure (IC Markets EU) | Risk warning / range of markets / FAQ | IC Markets (EU) Ltd | read 2026-11 | https://www.icmarkets.eu/en/range-of-markets | A | read (also MT5 broker page, https://www.metatrader5.com/en/find-broker/icmarkets-eu) | "73.46% of retail investor accounts lose money when trading CFDs with this provider". Retail leverage up to 1:30 on forex. Other sites quoted 71.33% and 73.42% at other dates. | n/a |
| C09 | industry data (Finance Magnates, from NFA/CFTC filings) | Q4 2013 US Retail Forex Profitability Report | Ron Finberg | 2014-01-27 | https://www.financemagnates.com/forex/brokers/exclusive-q4-us-retail-forex-profitability-report-ib-1-again-while-oanda-slipping/amp/ | B | read | 33.6% of 96,587 active US retail FX accounts were profitable in the quarter (66.4% lost). Range by broker: IB 45.3%, OANDA 32.5%, GAIN 27%. | n/a |
| C10 | news | Four out of six AI models suffer losses in trading tournament (Alpha Arena S1) | ForkLog | 2025-11-04 | https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/ | C | read | 18 Oct - 3 Nov 2025, $10k each. Final balances: Qwen3 Max $12,231, DeepSeek $10,489, Claude Sonnet 4.5 $5,799, Gemini 2.5 Pro $5,445, Grok $4,208, GPT-5 $4,126. Founder: LLMs handle numeric time series poorly. | These balances conflict with C11/C12 (snapshot issue). |
| C11 | news | Alpha Arena results (ChatGPT lost 63%...) | Protos staff | 2025-11-04 | https://protos.com/?p=108637 | C | read | Qwen +$2,232; DeepSeek +$489; Claude -$3,081; Grok -$4,531; Gemini -$5,671; GPT -$6,267. Gemini made 238 trades and paid $1,331 in fees (about 13% of capital); Claude made 38 trades. Win rates of all six were 25-30%. Nof1: agents "over-traded and took quick, tiny gains that fees erased". | Overtrading; fees larger than the edge. |
| C12 | blog/news | Qwen Wins Alpha Arena AI Trading Battle | iWeaver | dated 2026-08-04 (updated) | https://iweaver.ai/blog/alpha-arena-ai-trading-season-1-results | C | read | Returns: +22.3%, +4.89%, -30.81%, -45.3%, -56.71%, -62.66% (consistent with C11). Qwen made about 43 trades. No single cause isolated. Nof1 published no significance test. | Tiny sample (17 days, 1 path). |
| C13 | marketplace reviews (MQL5 Market) | Quantum Emperor MT5 - product page and reviews | Bogdan Ion Puscasu (seller); reviewers | reviews 2026-06 to 2026-10 | https://www.mql5.com/en/market/product/103452 | C | page HTML read (latest reviews) | Rating 4.83 from 504 ratings. Low-star reviews: "just another Grid system ... [Quantum Queen] blown my accounts twice". A $1,000 live account with 1:2000 leverage lost $254 (25%) in about 1 month; the seller blamed a JPY account and missing fixed lots (100x lot size). Seller's own description: "splits a single trade into five smaller trades"; "price will increase by $50 with every 10 purchases. Final price $1999". A 5-star review says "not a single open position has been negative". | Price ladder, holding losers, settings that blow up when misused. |
| C14 | forum thread (MQL5) | Why are people still using Martingale/Grid systems when it's 90% chance of blowing your account? | L. Laeremans (OP), F. Cavalloni, E. Dangeroux et al. | 2026-07-04 | https://www.mql5.com/en/forum/512226 | C | read | The "90%" figure is unsupported. One averaging trader's signal showed 30% underwater before recovering. Claim: Quantum Queen blew an account in a 1-year tester run. Averaging "masks non-edge systems". One averaging trader says he never found a fixed SL/TP system with PF above 1.5-1.7. | Smooth curves hiding open losses. |
| C15 | MQL5 blog | Top-Selling Gold EAs: High Win Rates, Big Stop Losses - and the Realities Behind the Reviews | Barbaros Bulent Kortarla | 2024-12-06 | https://mql5.com/en/blogs/post/760211 | D | read | "AI"/"GPT" gold EAs (CyNera, AI Golden Jet Fighter GTX, AI Gen XII). Large SL vs small TP: one loss erases "6, 7, or even 10" wins. Early 5-star reviews were followed by loss reviews. Developer cut lot size on the live signal. | Author sells competing EAs (conflict of interest). |
| C16 | MQL5 blog (independent backtests) | We Backtested 43 Popular Gold EAs on 11.5 Years of Real Data - 1 in 5 Blew Up the Account | Kenichiro Sakamoto | 2026-07-26 | https://www.mql5.com/en/blogs/post/773167 | C | read | 2015-2026 XAUUSD, default inputs. About 40% excellent, 26% decent, 19% blew up (equity DD 60-102%). The $1,999 EA had PF 0.23 and 99% DD. "Review counts predicted nothing." Median price of blown-up EAs was $499 vs $299 for good ones. | Price and reviews are not quality signals. Author is a competing seller. |
| C17 | MQL5 blog | I real-tick tested 800+ market EAs - here is how many survived | Kenichiro Sakamoto | 2026-07-31 | https://www.mql5.com/en/blogs/post/773468 | C | read | About 1 in 5 finished cleanly with a profit. Many top EAs were compiled after the test window (hindsight fitting). None of the survivors had a live track record. Gold scalpers often lost the account on real ticks. | Build date later than backtest window. |
| C18 | MQL5 blog | Every signal list has already been filtered: survivorship in plain numbers | Aller Uja | 2026-10-19 | https://www.mql5.com/en/blogs/post/777995 | C | read | Illustration: 20 signals start and 16 hit -100%. The survivors average +23.75%, but all starters average -75.25%. Sort by account age; ask providers what they closed. The author closed 3 of his own signals since August. | Ranking lists show survivors only. |
| C19 | blog analysis of Myfxbook accounts | Waka Waka EA: 8 Years of Real Myfxbook Data | "admin" / Alex Nguyen (Oreshnikbot) | n.d. (2026) | https://oreshnikbot.com/waka-waka-ea-myfxbook-analysis/ | C | read (Myfxbook itself blocked) | Grid EA, 4 Myfxbook accounts. One went from $2,844 to about $6,021 (+400%), then to $0 between 9 and 11 Feb 2022 (98.69% DD). Others show 66.5% and 35% max DD. Grids "punish patience": the longer the run, the larger the stake at risk. | Smooth equity with open losers. Site sells its own EA. |
| C20 | blog post-mortem | Your Backtest Says +47%. Your Live Account Says -12%. | Paarthurnax (DEV.to) | 2026-03 | https://dev.to/paarthurnax_3f967358857ce/your-backtest-says-47-your-live-account-says-12-heres-what-happened-32i1 | D | read | RSI dip-buy on BTC: backtest +47% with 68% win rate in a 2023-24 bull market; -12% live in a 2026 range. Main cause was regime mismatch. Rule of thumb: OOS within about 30% of IS. Its regime numbers are illustrative, not real. | Sells a "regime detection" kit. |
| C21 | blog (copy-trading screening) | Does "50% Monthly Return with Low Drawdown" Actually Exist in MQL5 & XM Copy Trading? | note.com user quirky_elk627 | 2026-11-19 | https://note.com/quirky_elk627/n/n610b7e648ad3?hl=en | D | read | 50%/month compounded = x129.7/yr, so the author says it is not sustainable. 50-100%/month accounts use 1:500-1:1000 leverage or grid. MSC SuperGold Pro: +19,000% cumulative, then -53%. Long-lived signals make about 3%/month with DD under 10%. | Affiliate links; still promotes a +91%/month signal. |

### Not opened (not counted)

These were blocked or unavailable, so none of them supplied evidence:
- Myfxbook community threads, e.g. "The fallacy of Martingale/Grid systems": 403 / Cloudflare.
- Forex Peace Army EA review pages, e.g. ForexGridTraderEA: Cloudflare.
- ForexFactory posts: 403.
- Reddit r/algotrading and r/Forex: blocked to all tools.
- BabyPips thread "A guide to using and recognising myfxbook accounts": Cloudflare.
  - A search snippet attributed to it says only 4 of 40 accounts were profitable and estimates that 89-92% of Myfxbook traders fail. I could not verify either figure, so I use neither.
- AMS Notices 2014 "Pseudo-Mathematics and Financial Charlatanism": 403. The companion PBO paper (B03) was read instead.
- O'Reilly chapters of Aronson and Pardo: 403.
- nof1.ai blog: 404.
- Benzinga Alpha Arena article: 403.
- Metacast Better System Trader #180 (Carver): 403.
- No Chat With Traders or Top Traders Unplugged transcript was found.

No primary data source gave a rigorous median lifetime for Myfxbook or MQL5 systems. C18, C19 and C21 are the only quantified evidence on that question, and it is anecdotal.

## 2. Synthesis

### Top 15 causes of live failure (with source ids)

1. **Overfitting and data-mining (selection) bias.** Picking the best of many backtests guarantees disappointment.
   - The example PBO was 74%, with 78% of OOS Sharpes negative (B03).
   - About 20 tweak iterations are enough to "find" a false strategy (B05).
   - The backtest Sharpe barely predicts live Sharpe (R² about 0.02), and more backtesting means more shortfall (B01, B02).
   - None of 6,402 TA rules survived correction (B12).
   - Many market EAs were compiled after their test window (C17).
2. **Too few trials disclosed, and no haircut.** Marginal Sharpe ratios (< 0.4) deserve a haircut above 50% (B04). Walk-forward alone does not fix this (B05). Funnel survivorship applies (C18).
3. **Costs larger than the edge, and overtrading.**
   - Faster rules lose after costs; keep costs under 1/3 of the pre-cost edge (B06).
   - In Alpha Arena, Gemini paid fees of about 13% of capital over 238 trades, and "fees erased tiny gains" (C11).
4. **Execution gap: spread, slippage, latency, fills, unmodelled fees** (B16, B18).
   - Real-tick testing killed gold scalpers (C17). The 1-minute OHLC model flatters thin-TP scalpers (C16).
5. **Regime change and edge decay.**
   - Chan's strategy went from 19% APR at SR 1.4 to -6% APR (B07).
   - A cocoa rally broke older algorithms (B09).
   - A bull-market backtest failed in a range (C20).
   - Walk-forward tests a single path (B05).
6. **Grid, martingale and averaging blow-ups** (C13, C14, C16, C19, C21).
   - Waka Waka: +400% then 0 within 3 days (C19).
   - 19% of 43 gold EAs blew up, with DD of 60-102% (C16).
   - Reviewers report "blown my accounts twice" (C13).
7. **Over-leverage and oversized positions.**
   - ESMA's 30:1 cap was adopted because 74-89% of retail accounts lose (C04).
   - One user ran 1:2000 leverage and the wrong lot settings and lost 25% in a month (C13).
   - Aiming at 50%/yr or more makes ruin probability approach 1 (B13).
   - Chan: use less than half Kelly (B08).
8. **Negative skew from a high win rate with a big SL and a small TP.**
   - One loss erases 6-10 wins (C15).
   - PSR penalises negative skew (B05).
   - Mean-reversion is like selling options (B08).
9. **Tail events and news spikes not in the sample.** Black swans call for intraday hard stops (B08). Waka Waka blew up in the pre-invasion volatility of Feb 2022 (C19).
10. **Demo or backtest presented as live, and fake track records.**
    - Mirror Trading International faked balances with MetaTrader demo accounts (C01).
    - Silver Star's seller never had a live account (C03).
    - TradeMasters used testimonial claims (C02).
11. **Survivorship bias in rankings, reviews and signal lists.**
    - Survivors average +23.75% while the whole cohort averages -75% (C18, illustrative).
    - 504 ratings at 4.83 coexist with blown-account reports (C13).
    - Review counts predicted nothing (C16).
12. **Unrealistic return targets, which drive leverage.**
    - Regulators flag 5-15%/month and "up to 400%/yr" (C06), and 10%/month (C01).
    - 50%/month means x129.7/yr (C21).
    - Elite traders average about 20%/yr (B13).
    - Funds make 10-20%/yr (B10).
13. **Broker and account differences.**
    - Account currency, leverage and lot-mode mismatches cause losses (C13).
    - Results differ between data feeds (C16).
    - The share of losing retail accounts varies by provider: 73.46% at IC Markets EU vs 55% at Darwinex (C08, B14).
14. **No incubation or monitoring, and no rule for stopping.**
    - Davey incubates for 6-12 months and reviews monthly (B09, B10).
    - Chan's signal to cut leverage or retire is a DD duration beyond the backtest maximum (B07).
    - Absent such rules, losers keep running.
15. **"AI/LLM" hype instead of edge.**
    - 4 of 6 LLMs lost money; all had win rates of 25-30%; 17 days on 1 path (C10, C11, C12).
    - Regulators say AI cannot predict markets (C01, C05).
    - "AI/GPT" gold EAs collected loss reviews after launch (C15).

Notes on coverage:
- **VPS and connectivity** failures were not directly evidenced in the sources I could read. Only latency is mentioned (B16). They remain a plausible operational risk.
- **Base rate:** 66-89% of retail FX/CFD accounts lose money in any given period (C04, C08, C09).

### What survivors do

- **Pre-register the process.**
  - Davey fixes the target return and acceptable DD before coding.
  - He runs a one-shot walk-forward and never re-tweaks after seeing OOS (B09, B10).
  - Count every trial and report PBO or the Deflated Sharpe Ratio (B03, B05).
- **Use hard robustness gates** (B15, B04, B06):
  - Walk-forward efficiency >= 50%.
  - >= 50% (better 80%) of WF windows profitable.
  - No single period >= 50% of profit.
  - Apply a Sharpe haircut.
  - Keep costs <= 1/3 of the pre-cost edge.
- **Monte Carlo on the trade list, and plan for the tail.** Size for the 95th-percentile DD, which ran about 1.5-2.5x the backtest DD in one author's systems (B18, B17, B10).
- **Incubate before committing capital.** Davey uses 6-12 months, and 85-90% of his students say it helped (B09). Then reconcile live trades with backtest trades one by one (B16).
- **Size by risk, not by greed.**
  - Volatility-parity sizing (B13).
  - Max DD at half your comfort level (B10).
  - Less than half Kelly (B08).
  - Darwinex caps monthly 95% VaR at 6.5% (B14).
  - Volatility and DD are predictable out of sample even when returns are not, so size on them (B01).
- **Diversify across strategies, markets and sectors.** Davey runs about 20 live strategies in 7 sectors with correlation screening (B09, B10). Clenow: no single position should matter (B13).
- **Monitor and retire.**
  - Review monthly (B09).
  - Cut leverage when DD duration or depth leaves the backtest/MC envelope.
  - Retire decaying strategies instead of tweaking them (B07).
- **Use hard stops and no averaging.**
  - Intraday stops beyond the backtested worst loss (B08).
  - No grid or martingale (C14, C16, C19).
- **Keep realistic targets.** 10-20%/yr is professional; about 20%/yr is elite over the long run (B10, B13).
- **Get an independent, real-money, long-lived track record.** Sort by account age and disclose closed systems (C17, C18).

### Red flags checklist (for any EA, signal or our own reports)

- [ ] Win rate claims >= 90-100%, or "never a losing month" (C01, C15, C21).
- [ ] Return promises of 5-15%/month or more, "passive income", guaranteed returns (C01, C06).
- [ ] Grid, martingale, averaging, "recovery", "splits trades", no hard SL, "never a negative position" (C13, C14, C19).
- [ ] Average loss much larger than average win (e.g. one loss = 6-10 wins) with no hard cap (C15).
- [ ] Backtest only; demo account; no verified real-money record; record shorter than about 1 year (C03, C17, C21).
- [ ] Build or optimisation date after the backtest window; unreported number of trials (B05, C17).
- [ ] Backtest Sharpe far above 1-2 on one instrument; equity curve "too smooth" (B03, B04, C16).
- [ ] Results that vanish with real ticks, commission or slippage, or with ±10% parameter changes (B06, C16, C17).
- [ ] Price ladders ("+$50 every 10 sales"), bonus EAs, review incentives, very high price used as a quality signal (C13, C16).
- [ ] "AI", "GPT" or "LLM" in the name used as the edge argument (C01, C05, C15).
- [ ] Unregistered vendor, crypto-only deposits, MLM referral scheme (C06, C07).
- [ ] Minimum-deposit or leverage requirements far above 1:30, or settings that fail on non-USD accounts (C13).
- [ ] Ranking or leaderboard shown without the dead accounts (C18).

### Specific implications for our EURUSD bot and for the user's goals

These are my own calculations, applied to the stated backtest figures.

1. **The edge is thin. Costs and slippage decide everything.**
   - Assume a 73% win rate and PF 1.3 (own calc.).
     - Avg win / avg loss = 1.3 × 0.27 / 0.73 ≈ 0.48.
     - Expectancy ≈ 0.73 × 0.48 - 0.27 ≈ **+0.08 × avg loss per trade**.
     - Break-even win rate at that payoff ≈ 1 / (1 + 0.48) ≈ **67.5%**.
   - The bot is only about 5.5 percentage points of win rate above break-even.
   - If the average loss is, say, 10 pips, an extra ~0.8 pip per round trip of spread widening, slippage or commission wipes the edge out (hypothetical stop size; check against the real one).
   - Actions:
     - Re-test on IC Markets Raw real ticks with commission included.
     - Add +0.3, +0.5 and +1.0 pip slippage stress tests.
     - Apply Carver's rule: costs should be at most 1/3 of the pre-cost edge (B06).
     - Reject any version whose PF drops below about 1.15 under realistic costs.
2. **The >80% win-rate goal should not be an objective.**
   - Win rate is cheap to buy: tighten the TP, widen the SL, or average down. All three increase negative skew and tail risk (B05, B08, C15).
   - At 80% wins, PF 1.3 needs avg win/avg loss ≥ 0.325 (own calc.). A single slipped stop then erases more than 3 wins.
   - The Alpha Arena winner had a win rate of 25-30% (C11).
   - Optimise for expectancy after costs, PF, Deflated Sharpe and max DD, and report win rate for information only.
   - Never add grid, martingale or averaging to lift win rate (C13, C14, C16, C19).
3. **Up to 10 positions/day on the same pair and the same signal family is one correlated bet, not 10 independent ones.**
   - Monte Carlo that assumes independent trades understates DD (B17, B18).
   - Use a block or day-level bootstrap.
   - Cap total open risk and daily loss: for example, max 1-2% of equity at risk across all open positions, and stop for the day after -2%.
   - Margin at 1:30 (C04, C08) also binds (own calc.):
     - 2,000 EUR supports only about 0.6 lot of EURUSD notional in total (2,000 × 30 = 60,000 EUR).
     - 10 simultaneous positions must fit inside that.
     - The 50% margin close-out (C04) must never be approached.
4. **Overfitting audit before anything else.**
   - Log the number of parameter sets tried, then compute PBO via CSCV (target < 0.05) and the Deflated Sharpe Ratio (B03, B05).
   - Walk-forward criteria: WFE ≥ 50%, ≥ 50-80% of windows profitable, no window above 50% of profit, max DD ≤ 40% per run (B15).
   - Check for a parameter plateau.
   - Apply a Sharpe haircut of at least 50% if the true Sharpe is modest (B04).
   - A naive annualised Sharpe from 650 "independent" trades looks spectacular. Treat that as a red flag, not a selling point (B03, B04).
5. **Position sizing for 2,000 EUR.**
   - Size from the Monte Carlo 95th-percentile DD, which ran about 1.5-2.5x the backtest DD in B18. Keep that DD at or below half of what the user can tolerate (B10).
   - In practice, start at the minimum lot (0.01) or about 0.25-0.5% risk per position, with the aggregate daily cap above.
   - Use less than half Kelly (B08).
6. **Incubation and kill switches.**
   - Forward-test on demo, then at micro size live on the IC Markets Raw account for at least 3-6 months. Davey uses 6-12 months (B09).
   - Reconcile every live fill against the tester: spread, slippage, entry delay (B16).
   - Automatic halts:
     - Daily loss limit.
     - Equity DD above the MC 95th percentile.
     - DD duration longer than the backtest maximum (B07).
     - Rolling 100-trade PF below 1.0 or expectancy below 0.
     - Spread above a threshold.
   - Restart only after review, never with parameters re-fitted to the drawdown (B07).
7. **"Maximum monthly return" must be reframed.**
   - Regulators treat 5-15%/month as a fraud marker (C06, C01).
   - 50%/yr targets lead to ruin (B13).
   - Professionals make 10-20%/yr, and Davey's aggressive personal target is 50%/yr with 25% DD (B10).
   - A defensible goal is to maximise return subject to monthly 95% VaR of about 5-6.5% (B14) and an MC-based max-DD budget.
   - With 2,000 EUR, absolute gains will be small. The temptation to over-leverage to compensate is the most common cause of failure in this research (C04, C08, C13).
8. **"24/7" means 24/7 monitoring and uptime, not 24/7 trading.**
   - The edge was found in the European session. Trading other hours (Asia, rollover) is a different, untested regime (B07, C20).
   - Spot FX is closed at weekends anyway.
   - Keep the session filter. Run on a VPS with heartbeat or connection alerts and a max-spread filter. These are operational safeguards; this research produced no direct evidence on VPS failures.
9. **No LLM in the order path.**
   - Alpha Arena: 4 of 6 LLMs lost 30-63% in 17 days; all had win rates of 25-30%; overtrading and fees hurt (C10, C11, C12).
   - Regulators warn that AI cannot predict markets (C01, C05).
   - Any "AI" component should be an offline research aid, validated under the same PBO, walk-forward and incubation gates.
10. **Base rate.** 73.46% of IC Markets EU retail accounts lose money (C08). Under the current backtest stats, the most likely outcome is a small edge eroded by costs. Treat the first live months as a measurement exercise, not an income source.
