# g1-xauusd: desk study of where a gold edge could live

Written 2026-11-10. Desk study only: no backtest was run, no market data was loaded, no git. Nothing here
describes how any strategy performed in 2022-2026, and the suggestions are not tuned to those years.

## How to read this document

Evidence grades: **PR** peer-reviewed, **WP** working paper or preprint, **INST** institutional or primary
document (exchange, LBMA, WGC, central bank, broker or prop-firm own page), **PRAC** serious practitioner
research, **ANEC** anecdote, blog, affiliate site, student thesis.

Verification flags: **[F]** I fetched and read the primary text or page this session. **[S]** only seen as an
abstract or search-engine summary (the claim is as reliable as that summary). **UNVERIFIED** means I could not
confirm it and it must not be relied on.

Sources about 2022-2026 that exist but were deliberately not read for results: a 2025 arXiv preprint on gold
futures that backtests 2015-2025; 2026 blog replications of opening-range and "smart money" ideas; a 2026 New York
Fed note on the equity overnight drift; broker blogs about recent NFP and CPI days; WGC attribution commentary
for 2023-2026 (only the model structure is used). They are listed so a later session knows they exist.

Two things the whole study depends on: gold's drift is large relative to most timing signals, so every claim below
must be tested as timing net of average exposure (the mission's primary metric); and the discovery window is only
seven years (2015-2021), so anything monthly or seasonal has almost no statistical power there.

---

## 1. Microstructure relevant to timing

- **Price discovery is not where the volume is.** London OTC spot is about 78% of global gold turnover and COMEX
  futures about 7.7%, yet in 17 years of one-second data (1997-2014) COMEX contributes more to price discovery on
  average; shares vary by hour (London leads in UK daylight, New York in US daylight), by year and around US
  announcements; a 2006 move of COMEX to near-24h electronic trading cut noise in futures prices. A 2013 daily-data
  paper found no stable leader. Implication: XAUUSD CFD prices follow COMEX/LBMA flows; US-hours moves are
  futures-led, so a US500/EURUSD or session conditioning is meaningful. Grade PR [F].
  https://opus.lib.uts.edu.au/bitstream/10453/41414/4/GoldILS%20JFutMkt%20Forthcoming.pdf
  (Hauptfleisch, Putnins, Lucey, J. Futures Markets 2016); https://econpapers.repec.org/RePEc:taf:apeclt:v:20:y:2013:i:8:p:813-817 [S]
- **Shanghai.** Within China, price discovery sits in SHFE futures rather than the SGE spot market, and in the
  night session, per a Hull working paper; whether Shanghai leads the global price in Asian hours is not
  established by anything I found. Grade WP [S]. https://hull-repository.worktribe.com/output/1113497/price-discovery-in-the-chinese-gold-market
  SGE benchmark times and Beijing sessions: UNVERIFIED (from memory, do not use).
- **Intraday periodicity is strong and documented.** Five-minute spot and futures data, May 2000 to April 2015: strong
  intraday periodicity in returns, volatility and volume tied to the opening and closing of major markets; the
  bid-ask spread is lowest while European markets are open; spreads narrowed over time; returns and volatility
  Granger-cause each other. The Tokyo day session is dominated by uninformed trading, New York day by informed
  trading (platinum and gold futures). Grade PR [F for Batten abstract; S for Iwatsubo].
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0174232 (Batten et al., PLoS ONE 2017);
  https://econpapers.repec.org/RePEc:eee:jocoma:v:11:y:2018:i:c:p:59-71 (Iwatsubo, Watkins, Xu 2018)
- **LBMA Gold Price.** Two electronic, tradeable, anonymous auctions at 10:30 and 15:00 UK time in USD, administered
  by IBA since 20 March 2015 (it replaced the conference-call London Fix). Schedule: Grade INST [F]
  https://www.lbma.org.uk/prices-and-data/lbma-gold-price/lbma-gold-price . The 10,000 oz imbalance tolerance is
  from a secondary page: UNVERIFIED. All fix research below predates the 2015 change, so it describes a
  different mechanism.
- **COMEX/CME.** GC trades Globex Sunday-Friday with a 60-minute daily break from 17:00 ET; the daily settlement
  period is 13:29-13:30 ET (CME client documentation). US data release at 08:30 ET (NFP, CPI) and FOMC at 14:00 ET
  are the structural volatility events. Grade INST [S, CME pages blocked from this host; hours and settlement from
  a CME fact card and client wiki seen in search]. https://www.cmegroup.com/content/dam/cmegroup/market-regulation/files/gold-futures-and-options-fact-card.pdf
- **Spot gold CFD financing and rollover.** Brokers roll positions at 17:00 New York (swap applied if held past
  it), triple swap for metals on Wednesday at most brokers, swap = rate differential plus broker markup (a "market
  rate", not fixed). Spreads widen around the 17:00-18:00 ET rollover as liquidity providers pull quotes (mechanism
  claim from a practitioner blog; magnitude UNVERIFIED). Grade INST/PRAC [S].
  https://pepperstone.com/en-gb/ways-to-trade/pricing [F]; https://afterprime.com/glossary/triple-swap-wednesday [S]
- **Design consequence (not in any source, but follows from the above).** Define sessions in exchange-local time
  (London for the fixes, New York for data and settlement), not fixed UTC. The UK and US shift clocks on different
  dates, so London-New York offsets differ by an hour for about three weeks a year. Prop-server clocks: FTMO MT
  servers are GMT+2 with DST; The5ers hours are given in EET (GMT+2/+3).

## 2. Documented return regularities and whether they survived

- **Session drift (Asia up, Western hours down).** The only direct claim is a 2019 master's thesis: a "hat-shaped"
  intraday pattern, gold appreciating in Eastern hours and depreciating otherwise, partly tied to Eastern physical
  buying. No peer-reviewed confirmation found; no out-of-sample test found. Closest peer-reviewed analogue in FX:
  currencies tend to weaken during their home market's hours because locals are net buyers of foreign currency
  (Breedon and Ranaldo, JMCB 2013), which by analogy would make USD strength (gold weakness) a New York-hours
  tendency. Grade ANEC (thesis) plus PR (analogue) [S]. https://research.cbs.dk/en/studentProjects/gold-price-dynamics-around-the-clock/ ;
  https://www.snb.ch/en/publications/research/working-papers/2011/working_paper_2011_04
- **Around the fixes.** Caminschi and Heaney (J. Futures Markets 2014): in the old PM fixing, volume and volatility
  in GC futures and GLD rise at the start of the fixing, early trades predict the fixing price direction (above 90%
  in some cases) and informed traders earned abnormal returns in the first 4 minutes. Abrantes-Metz and Metz
  (unpublished, 2014): from 2004, large PM-fix moves skewed downward at least two-thirds of the time in six years,
  absent in the AM fix; challenged by other analysts, never proven as manipulation. Both predate the 2015 auction
  redesign; whether anything survives is UNVERIFIED. Grade PR [S] and WP [S].
  https://econpapers.repec.org/RePEc:wly:jfutmk:v:34:y:2014:i:11:p:1003-1039 ; https://www.lbma.org.uk/alchemist/issue-73/has-there-been-a-decade-of-london-pm-gold-fixing-manipulation
- **Day of week, turn of month.** COMEX 1982-2002: negative Monday effect, weak in means, strong in variance, no
  ARCH-in-mean (Lucey and Tully, Applied Financial Economics 2006). Shanghai 2003-2017: Mondays have higher returns
  and the largest volatility; London shows no return seasonality, only a Thursday volatility effect in 2013-2017
  (Wang, Liu, Huang, Resources Policy 2019). Turn-of-month for gold rests on ETF and practitioner write-ups, no rigorous
  source found. Effects are tiny against a $0.3-0.6 round trip. Grade PR [S].
  https://ideas.repec.org/a/taf/apfiec/v16y2006i4p319-333.html ; https://ideas.repec.org/a/eee/jrpoli/v61y2019icp522-531.html [F abstract]
- **Autumn and seasonal demand.** Baur (Research in Int. Business and Finance 2013): monthly 1980-2010, only
  September and November show positive significant changes (about 2.2% and 1.8% per summaries); explanation is
  jewellery and festival demand plus pre-Halloween hedging. A 2024 follow-up suggests it faded; a precious-metals
  study found no calendar effects. Seven Septembers in discovery data cannot test this. Grade PR [S].
  https://econpapers.repec.org/RePEc:eee:riibaf:v:27:y:2013:i:1:p:1-11
- **Time-series momentum.** Moskowitz, Ooi, Pedersen (JFE 2012): persistence at 1-12 months across 58 futures,
  partial reversal beyond; Hurst, Ooi, Pedersen: positive trend-following results over a century, aggregate not
  gold-specific. Critique: Kim, Tse, Wald find the results are driven by volatility scaling and weakened in 2009-2013.
  Gold specifically: technical rules on 15 commodity futures incl. gold (daily, 1984-2005) lose significance after
  data-snooping adjustment for 14 of 15 (Marshall, Cahan, Cahan, J. Banking and Finance 2008). Grade PR [S].
  https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:228-250 ; https://www.cxoadvisory.com/technical-trading/does-technical-trading-work-with-commodity-futures/
- **Intraday trend rules in gold.** Spot gold 5-minute data, 2008-2014: with the standard moving-average
  parameters rules are not profitable; across a large parameter universe about 20% of SMA rules are significantly
  profitable and longer look-backs do better; in-sample/out-of-sample split and bootstrap give SMA support; none for
  silver (Urquhart et al., JIFMIM 2018). Text search shows no transaction-cost charge in the body (only literature
  citations): treat results as gross, UNVERIFIED. Grade PR [F].
  https://c.mql5.com/forextsd/forum/174/does_technical_analysis_beat_the_market__evidence_from_high_frequency_trading_in_gold_and_silver.pdf
- **Short-horizon reversal / intraday momentum.** Cross-sectional reversal does not pay in commodity futures
  (Miffre and Rallis 2007; Zhang and Urquhart 2020). First-half-hour predicts last-half-hour in S&P 500 ETFs and ten
  other ETFs (Gao, Han, Li, Zhou, JFE 2018), small R-squared, driven by extreme days; no gold test found.
  Grade PR [S]. https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414
- **Volatility clustering and forecastability.** Volatility and returns Granger-cause each other in gold at 5-minute
  frequency (Batten 2017 [F]); extended HAR-RV models forecast gold realized volatility out of sample with
  risk-aversion, jumps, policy uncertainty and oil-shock terms adding some value (Demirer, Gkillas, Gupta, Pierdzioch)
  while jump terms add little in energy (Prokopczuk et al.). This is the most robust regularity here, but it
  forecasts magnitude, not direction. Grade PR [S].
- **News and jumps.** Intraday 2002-2008: gold, silver, copper react quickly to US surprises, NFP and durable goods
  at 08:30 largest; better-than-expected economic news lowers gold; volume and volatility rise (Elder, Miao,
  Ramchander, JBF 2012). Gold futures react more to good news, mostly complete within 90 seconds, larger when
  forecasters disagree (Smales and Yang, IRFA 2015); VAR-GARCH study shows higher volatility and costs and lower
  volume around announcements (Smales et al., AEL 2015). Implication: the first move is not capturable at 1-minute
  bars and is largely inside prop-firm blackout windows; only post-release drift or reversal beyond a few minutes is
  open, and nothing credible says it exists. Grade PR [S]. https://ideas.repec.org/a/eee/jbfina/v36y2012i1p51-65.html ;
  https://econpapers.repec.org/RePEc:eee:finana:v:41:y:2015:i:c:p:292-302
- **Pre-announcement drift.** Equities rise before FOMC (Lucca and Moench); absent in bonds and currencies per the
  authors' slides; no gold evidence found. UNVERIFIED for gold. Grade PR (equities) [S].

## 3. Drivers and cross-asset signals

- **Real yields.** Level correlation of 10-year TIPS yield with the real gold price is -0.82 since 1997 (Erb and
  Harvey, Financial Analysts Journal 2013); PIMCO's regression gives about -18% in real price per +100bp real yield
  (empirical "duration" of 18), with episodes where the link breaks. These are level relationships, contemporaneous
  at best; no source shows real-yield changes leading gold at daily or intraday horizons. The lab has no yields yet
  (FRED daily DFII10 and DGS10 are the minimum). Grade PR [S] / PRAC [S].
  https://www.pimco.com/gbl/en/resources/education/understanding-gold-prices
- **Dollar.** Gold and the dollar are usually negatively related, and gold in each currency relates to that currency's
  depreciation; a literature reads this as dollar moves driving the dollar price of gold (Pukthuanthong and Roll,
  JBF 2011, 1971-2009 data). At 1-minute resolution EURUSD is a contemporaneous variable; any lead-lag is seconds and
  inside the spread. Grade PR [S]. https://econpapers.repec.org/RePEc:eee:jbfina:v:35:y:2011:i:8:p:2070-2083
- **Equities and risk sentiment.** Gold is a safe haven (negative correlation in the lowest return quantiles) for
  developed-market equities, short-lived (Baur and Lucey 2010; Baur and McDermott 2010); an intraday realized-covariance study
  at about 22-minute sampling also finds haven behaviour. Not a timing rule on its own; events are rare. Grade PR [S].
- **WGC attribution.** Weekly gold returns regressed on economic expansion, risk and uncertainty, opportunity cost
  (rates and FX) and momentum, with a residual attributed mostly to central-bank buying and event risk; sensitivities
  drift (five-year yield sensitivity markedly lower than full-sample in one WGC note). It supports "momentum
  exists as a factor" and "relationships are unstable". Grade INST [S]. https://www.gold.org/goldhub/gold-focus/2023/07/the-drivers-behind-golds-june-and-h1-performance
- **Positioning (COT).** Hedger and speculator positions carry two opposite-signed premiums in commodity futures
  (Kang, Rouwenhorst, Tang, JF 2020); managed-money positioning is trend-following. No gold-specific predictive test
  found. COT is weekly with a three-day lag, so it is a weekly regime variable at best (about 360 observations in
  discovery). Grade PR [S] for the premium decomposition; gold predictive power UNVERIFIED.
  https://econpapers.repec.org/RePEc:bla:jfinan:v:75:y:2020:i:1:p:377-417
- **ETF flows and central-bank buying.** The causal direction of ETF flows is argued both ways (price attracts flows
  via creations, versus flows moving price); I found no rigorous identification and no intraday study. Central-bank
  purchases arrive as monthly or quarterly aggregates with reporting lags and cannot be intraday or daily signals.
  Grade PRAC/ANEC for ETFs, INST for central-bank data availability. Leading power: UNVERIFIED.
- **Silver and the ratio.** Mean reversion of the gold/silver ratio is asserted by practitioner and promotional
  pieces whose "mean" varies from about 59 to 70; one dynamic-cointegration paper exists (Lucey and Tully) but I did
  not see its results; no out-of-sample trading test found. Oil: no usable evidence found.
  Grade ANEC. https://www.tcd.ie/triss/assets/PDFs/iiis/iiisdp55.pdf [S]
- **Net.** Everything cross-asset is contemporaneous or slow. The credible role is as a conditioning variable for a
  gold-only signal (regime, confirmation, risk filter), not as a stand-alone intraday predictor.

## 4. Retail price-action concepts: what is known

Template for any test: Osler's own design. For each "level", compare behaviour at that level with behaviour at 10,000
sets of arbitrary levels in the same range with the same number of significant digits (binomial test across
sub-intervals); condition on direction of approach (averaging approaches from above and below cancels effects).

- **Support, resistance, round numbers.** Rigorous, Fed-based. Minute data for DM, yen, pound in New York hours,
  Jan 1996-Apr 1998: levels published by dealers, and round numbers chosen only by proximity, predicted trend
  interruption (Osler 2000, 2001). Order data from one large dealing bank (about 9,700 orders, Sept 1999-Apr 2000,
  yen, pound, euro): take-profit orders cluster at round numbers (about 9.3% executed exactly at "00"), stop-loss orders cluster just beyond
  round numbers; that explains reversal at the level and acceleration after it (Osler, JF 2003). The effect is hours,
  not days. Gold: psychological-barrier studies find significant mean and variance shifts at prices ending in 0 and
  00 on several gold series including intraday (TCD IIIS discussion paper 53, authors not verified, plus London-fix studies 1975-2015),
  evidence is mixed over time; a retail test claims effects only within about $1-2 of $20 levels (ANEC). Mechanism:
  conditional-order clustering. Falsifier: bounce or continuation at round numbers is no different from the arbitrary-level
  benchmark once approach direction is controlled for. Grade PR (FX), WP (gold) [F for Osler 2001/2002 drafts].
  https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf ; https://www.tcd.ie/triss/assets/PDFs/iiis/iiisdp53.pdf [S]
- **Stop cascades and "stop hunting".** Positive-feedback stop-loss orders contribute to rapid, self-reinforcing moves; trends are
  unusually fast at levels where stops cluster; response to stops is larger and longer-lasting than to take-profits,
  significant for hours, not days; the paper explicitly does not say that anyone hunts stops, nor that stops are the
  main cause of large moves (Osler, JIMF 2005). Deliberate hunting by dealers: no direct evidence found. Mechanism
  for "liquidity sweeps": a breach of a visible extreme triggers resting stops, then price either cascades or the
  liquidity gets absorbed. Falsifier: after a breach of the prior-day extreme, reversal and continuation
  frequencies are not different from breaches of placebo levels shifted by random offsets. Grade PR (FX) [F].
  https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf
- **Prior-day/week highs and lows.** No rigorous gold study found. Same mechanism as above; also the natural anchor
  for channel-breakout trend rules. Falsifier: placebo levels. Grade: none (mechanism-only).
- **Breakouts versus false breakouts.** The surveys: 56 of 95 modern studies report positive technical-trading
  results but with data snooping, ex post rule choice and weak cost treatment (Park and Irwin, J. Economic Surveys
  2007); formalised chart patterns carry some incremental information for US stocks daily (Lo, Mamaysky, Wang, JF
  2000); commodity daily rules fail snooping adjustment (Marshall et al.). "False breakout" has no standalone
  evidence; it is just the other side of a breakout statistic. Grade PR.
- **Opening-range breakout.** The paper is for US stocks "in play" (top relative-volume names), 5-minute ORB
  (Zarattini, Barbon, Aziz, working paper 2024) and relies on a per-day selection filter gold does not have; a
  later blog replication on index CFDs exists and is not read here. Gold trades 24h, so there is no single opening
  range; candidates are the London open and the NY 08:30 ET data time. Grade WP [S].
- **Fair value gaps and imbalances, order blocks, market-structure breaks, "inducement", Asian-range raids.**
  No peer-reviewed or rigorous test of any of them found. Broker education pages themselves say there is no
  peer-reviewed body of research; the concepts are defined with hindsight (zones are marked on finished charts) so
  they cannot be tested without a mechanical definition, which then becomes something else: a gap fill is a
  revisit of a price level, and revisits are very likely under a random walk; an "order block" is the last
  opposite candle before a move; a "market structure break" is a swing-high/low breakout, i.e. a trend or channel rule;
  an "Asian-range sweep" is a session-extreme breach. Mechanism claim (institutions leave unfilled orders at
  imbalances): no evidence; the only supporting microstructure is the stop/limit clustering above. Falsifier: fill rate and
  forward return identical to a vol-matched GARCH random-walk simulation, and to randomly chosen bars. Grade ANEC.
  https://www.xs.com/en/test-blog/smc-smart-money-concepts-explained/ (broker, describes absence of research)
- **Session ranges (Asian range, London open).** Time-of-day periodicity in volume, volatility and spread is
  documented (section 1); the claim that an Asian range sets up a London breakout is not tested in anything I found.
  Mechanism: range expansion at London open as liquidity arrives; trade-off: wide Asian spreads and stops placed
  where other traders place theirs. Grade: mechanism PR, strategy ANEC.
- **Bluntly.** Level clustering is real in FX and plausibly in gold; it supports a short-horizon conditional
  statement (breaks accelerate for hours, touches of take-profit clusters bounce), not a tradable rule. Everything branded ICT/SMC
  is anecdote until someone publishes a mechanical definition with a placebo comparison.

## 5. Machine learning at intraday to daily horizons

- **What has credibly worked out of sample.** I found no credible out-of-sample, cost-net ML result for gold at
  these horizons. Gold ML papers and blogs report 52% to 75% directional accuracy, but in single regimes, with leakage-prone
  validation, without costs, or with no significance test against a baseline (one paper's own paired tests fail at 5%);
  Grade ANEC/WP [S]. Comparable assets: the best-known deep-learning equity result (LSTM, S&P 500 constituents)
  earned large pre-cost returns to 2009 and fluctuated around zero after costs from 2010 (Fischer and Krauss, EJOR 2018;
  a 2026 re-examination corroborates the decay) [S]. ML at monthly stock cross-sections works with value-weighted
  tests (Gu, Kelly, Xiu 2020) [not checked]. Limit-order-book deep models forecast short-horizon returns well
  but need book data we do not have and are cost-limited (Kolm, Turiel, Westray, Math. Finance 2023) [S].
- **Common leakage and overfitting mistakes in this literature.** Shuffled K-fold on autocorrelated data; labels from
  overlapping forward returns without purge and embargo; features scaled or selected on the full sample; signal and fill
  on the same bar close; asynchronous alignment of auxiliary series (daily yields stamped at the wrong time, revised
  macro releases); hyperparameters tuned on the "test" year; reporting accuracy or R-squared of price levels instead
  of cost-net P&L; ignoring the number of trials (Bailey and Lopez de Prado: a few dozen configurations can produce
  in-sample Sharpe 1 with expected OOS Sharpe 0; Harvey, Liu, Zhu: t above 3 for new factors); single favourable regime
  windows. All map onto lab rules (ledger, causality gate G1, deflated Sharpe). Grade PR [S].
  https://papers.ssrn.com/abstract=2326253 ; https://www.nber.org/papers/w23394.pdf
- **Feature families that carry signal.** (1) Volatility state and its seasonality: strongest, predicts range and
  cost-adjusted opportunity, not direction. (2) Time of day and event calendar: predicts spread, liquidity and
  volatility. (3) Cross-asset state (EURUSD, US500, yields): contemporaneous, useful as regime. (4) Order flow and
  book imbalance: strongest in the HF ML literature, but the lab has no real volume or book, so only range, tick-count
  and signed-return proxies exist. (5) Positioning: weekly, slow.
- **Implication.** Use ML to forecast volatility, range and trade-quality (meta-labelling a mechanical rule), under purged,
  embargoed, nested cross-validation inside 2015-2021, with the ledger counting every fit. Do not expect a
  direction model on 1-minute gold mid prices to survive costs.

## 6. Realistic trading costs, XAUUSD, 2025-2026

**What is published (fetched on 2026-11-10 unless stated):**

- Pepperstone Razor: spot gold spreads "from 0.08 points", commission USD 7 per lot round turn on MT4/MT5/cTrader
  (a lot is 100 oz, so $0.07/oz round trip, $0.035 a side), TradingView USD 7 round trip, Pepperstone platform USD 3.5 per side;
  Standard account has no commission and a marked-up spread; UK retail gold leverage 1:20; overnight funding is a
  "market rate". Grade INST [F]. https://pepperstone.com/en-gb/ways-to-trade/pricing
- IC Markets Raw: commission $7 round turn per lot on gold; spec sheet lists average XAUUSD spread "0.63" and
  minimum 0.00 in pips with undated sheet and unclear unit: UNVERIFIED. Grade INST [F].
  https://cdn.icmarkets.com/uploads/Commodity+Specification+Sheet.pdf
- Swap snapshot, 3 September 2026 (ForexBenchmark via FinanceMagnates): all 32 broker-account combinations with
  XAUUSD data had negative long swaps; IC Markets Raw -$57.55 per lot per night, Afterprime -$70.26, Pepperstone UK
  -$95.58, normalised to a 100 oz contract. Late-2025 monthly reviews gave -$9 to -$17 per lot at several smaller brokers
  and a range of about -$6 to over -$44. Short swaps: not reported in the sample; one low-quality page lists
  a positive short swap: UNVERIFIED. Grade PRAC [F for the 2026 sample, S for earlier]. https://coinspectator.com/mainstream/2026/09/03/the-battle-for-gold-traders-moves-overnight-32-accounts-charge-one-offers-positive-swaps/
- FTMO: XAUUSD leverage on Standard accounts went from 1:30 to 1:50 (Swing 1:9 to 1:15) on 1 Feb 2026; FTMO says
  swaps change regularly and must be read from the symbol specification; FTMO commission and spread for gold not
  obtained (UNVERIFIED). Grade INST [F]. https://ftmo.com/au/blog/trading-updates/trading-update-2-feb-2026/
- The5ers: metals trade Mon-Fri 01:05-23:50 EET; swaps "see MT5"; High Stakes leverage 1:100 page-wide, metals
  specifically not stated (UNVERIFIED); gold commission and spread not published on pages read. Grade INST [F].
  https://the5ers.com/faqs/ , https://the5ers.com/high-stakes/
- FundingPips: nothing verified (bot protection on the firm's site and help centre, not bypassed). Affiliate sites
  quote $0.20-$0.50 gold spreads; unverifiable. Grade ANEC.
- OANDA XAUUSD: third-party-measured typical 0.38 ($) vs 0.32 cross-broker average, undated. Grade ANEC [S].

**Session pattern and news (all weak):** The spread is lowest while Europe is open (Batten 2017, PR, 2000-2015 sample).
Retail blogs put Asia and the 17:00-18:00 ET rollover wider, giving no sample or method. Indicative slippage bands from a
broker blog: calm $0-0.30, moderate news $0.30-1.50, high-impact spikes $2 or more; one blog reports a bid-ask going from
$0.15 to $2.80 at an NFP release (single source). Grade ANEC. UNVERIFIED as measurements; right in direction (spread is
a multiple of normal at releases, and a stop can be triggered by the spread alone).

**Conversions, round trip per ounce.** Spread levels other than Pepperstone's 0.08 floor are *my working ranges*, not
measurements: raw London/NY all-in $0.37 (spread $0.20 + commission $0.07 + 2 x $0.05 slippage), raw Asia/rollover
$0.57, "typical prop" $0.65 (spread $0.40, markup commission $0.10, slippage $0.15), prop in news/stress $1.04.

| Gold price | Lab model RT | Raw London/NY | Raw Asia | Typical prop | Prop stress |
|---|---|---|---|---|---|
| $1,200 | $0.54 = 4.5 bps | $0.37 = 3.1 bps | $0.57 = 4.8 bps | $0.65 = 5.4 bps | $1.04 = 8.7 bps |
| $2,000 | $0.84 = 4.2 bps | $0.37 = 1.9 bps | $0.57 = 2.9 bps | $0.65 = 3.3 bps | $1.04 = 5.2 bps |
| $4,000 | $1.58 = 3.95 bps | $0.37 = 0.9 bps | $0.57 = 1.4 bps | $0.65 = 1.6 bps | $1.04 = 2.6 bps |

Lab model RT = 3 bps spread + 2 x 0.35 bps commission + 2 x $0.05. Financing: lab 1 bp/day long is $0.12/oz at $1,200,
$0.20 at $2,000, $0.40 at $4,000; the 2026 sample is $0.58 (IC Raw) to $0.96 (Pepperstone UK) per oz per night =
1.3 to 2.4 bps/day at about $4,000-4,400 (FinanceMagnates quotes gold near $4,410 that day).

**Verdict (for the notes):**
- Raw-spread account: the 3 bps model is too high by roughly 2-4x in London/NY hours at $2,000-4,000, about right
  for Asia, rollover and $1,200 prices, and too low for stop fills inside news windows. The 0.35 bps commission is 2x
  too high at $2,000 and 4x at $4,000 because the commission is fixed in dollars ($0.035 a side).
- Typical prop account: 3 bps is about 1.5-2.5x too high at current price levels, about right at the discovery-era
  price levels ($1,100-2,000) where gold's dollar spread was a similar $0.3-0.6.
- Financing: 1 bp/day long is about 0.4-0.8x of the 2026 measured level but too high for the low-rate years inside the
  discovery window (swap tracks policy rates plus a markup, so it is not constant in bps). The zero short swap is
  UNVERIFIED and probably optimistic for a retail account (brokers charge both sides at some venues).
- Structural point worth more than the level: the dollar spread did not scale with the gold price, so a constant-bps
  model overcharges the high-price era and undercharges the low-price era; spread and slippage are strongly
  time-of-day and event dependent. Per rule 7 do not lower anything on this evidence; log it as an input for G8 and
  add time-of-day and news multipliers to stress tests.

## 7. Prop-firm constraints that matter for gold

- **FTMO (fetched 2026-11-10).** Order execution banned 2 minutes before and after selected releases for all accounts
  except Swing accounts and accounts in the Challenge or Verification phase; applies to any execution including stop-loss
  and take-profit; breach can terminate the account; positions opened more than 2 minutes before may be held. XAUUSD is
  explicitly affected by USD events: Federal Funds Rate and statement, Non-Farm Employment Change, Unemployment Rate
  and Wages, Advance GDP, FOMC Minutes, CPI y/y. Funded Standard accounts must close positions before a market
  break longer than 2 hours (so flat for the weekend); allowed in Challenge and Verification and on Swing accounts.
  The daily gold break is about an hour, so it does not trigger this. Grade INST [F].
  https://ftmo.com/en/faq/can-i-trade-news/ ; https://ftmo.com/en/faq/can-i-hold-positions-overnight-or-over-the-weekend/
- **FTMO other.** XAUUSD leverage 1:50 Standard, 1:15 Swing (effective 1 Feb 2026); "gap trading" is a forbidden
  practice (opening trades when major news is scheduled that might affect the market, or within 2 hours before a closure of 2
  hours or more), which sits awkwardly with the statement that news can be traded freely in the Challenge; I could not
  resolve this from the pages. More than 2,000 server requests per day is hyperactivity; 200 orders at once and 2,000
  positions a day are server limits; "ultra-high-speed tools" are forbidden; the consistency rule applies to the 1-Step
  and Instant accounts only (the lab's config uses a 50% best-day share); I found no minimum holding time on the pages read.
  Grade INST [F]. https://ftmo.com/en/forbidden-trading-practices/ ; https://ftmo.com/en/faq/how-does-your-consistency-rule-work/
- **The5ers High Stakes (fetched 2026-11-10).** Holding through news is allowed; executing orders from 2 minutes before to
  2 minutes after high-impact news (Forex Factory, server time) is prohibited and the rule is applied at the moment an order is
  triggered, including pending orders; profit from such trades is removed from the target and losses stay. Weekend and
  overnight holding allowed. Metals trade Mon-Fri 01:05-23:50 EET. High Stakes leverage 1:100 on the page, Pro/Bootcamp pages say
  1:30; the metals figure itself is UNVERIFIED. EA only if you own the code; tick scalping, HFT and stealth stops prohibited;
  Bootcamp and Hyper Growth also ban bracket strategies around news. Grade INST [F].
  https://the5ers.com/faqs/ ; https://the5ers.com/high-stakes/
- **FundingPips: UNVERIFIED.** Pages blocked (HTTP 429 and 403 for this host). Search summaries (grade ANEC/INST [S]) say:
  no news restriction in evaluation phases but deliberately trading the spike is prohibited; on funded accounts a window of 5
  minutes either side of high-impact USD-related releases, with profits not counted if a trade opened under 5 hours before was
  closed inside the window (Standard and Pro), 10 minutes on Flex; weekend holding differs by model (Master accounts need a
  Swing add-on per some pages; the Zero model forbids it); metals leverage reported as 1:30 by one source and 1:100 by another.
  Check manually: https://help.fundingpips.com/hc/en-us/articles/34504137479441-News-Trading-Weekend-Holding ;
  https://help.fundingpips.com/hc/en-us/articles/34501809112081-2-Step-Standard
- **What this means for gold strategies.** (1) All three keep a roughly 2-minute news blackout that includes triggered stops
  and take-profits (FundingPips possibly longer): any intraday strategy must be backtested with "no entries and a forced
  flat from about 3 minutes before to 3 minutes after" for NFP, CPI, FOMC, GDP and rate decisions, and with stop fills
  in the window counted as breaches on funded accounts. (2) FTMO funded accounts (non-Swing) cannot hold over weekends: test a
  Friday-flat variant of every multi-day idea. (3) Gold leverage of 1:50 or lower caps notional at about 50x equity at FTMO,
  rarely binding for a 1%-risk strategy but binding for tight-stop high-lot ideas. (4) Request counts and "ultra-high-speed"
  language rule out anything near tick or 1-minute scalping with order churn. (5) The lab needs a point-in-time
  economic calendar (NFP, CPI, FOMC dates from public schedules) before any test of the above.

---

## Hypothesis map

Prior = my probability that the idea survives as a **net-of-cost, net-of-exposure positive timing Sharpe on
the 2022-2024 confirmation window after the lab's costs**, judged from mechanisms and pre-2022 evidence only. HIGH ones are
statistical regularities that are robust but are filters or enablers, not stand-alone profit. Data needs: the lab
has 1-minute gold mid from 2015, EURUSD and US500 1-minute, no real volume, no book, no yields yet. "Needs calendar"
means a point-in-time economic calendar built from public release schedules. "Expected fail if popular" marks the
retail favourites. Discovery sample is 2015-2021 (about 1,800 trading days, 84 months); anything monthly is nearly
untestable there.

| # | Hypothesis | Mechanism | Data needed | Hold / frequency | Why it might survive costs | Prior |
|---|---|---|---|---|---|---|
| H1 | **Cost-and-range gating.** Only allow entries when predicted range over the holding period exceeds k x round-trip cost (London and NY-overlap windows, away from rollover and releases). Test as a gate on every other family. | Spread is lowest in European hours, volatility and volume are periodic and forecastable | Gold 1m; hour-of-day range and spread proxies (bar range, tick direction) | Modifies others; cuts trade count by 30-60% | Removes the trades where cost is a multiple of normal | HIGH: periodicity and spread pattern are peer-reviewed; effect is on cost, not alpha |
| H2 | **Forecast-volatility sizing** (HAR-RV or GARCH forecast instead of trailing vol) in `vol_target_units`. | Volatility clustering is the most robust gold regularity | Gold 1m realized variance | Sizing only | Lowers variance drag and tail days that wreck prop drawdown limits | HIGH for forecast accuracy, MEDIUM for Sharpe uplift |
| H3 | **Daily and multi-day time-series momentum**, lookbacks 20-250 days, vol-scaled, long/flat and long/short; judge the timing component against buy-and-hold. | Slow information diffusion, hedging demand; documented across futures at 1-12 months | Gold daily from 1m; no extras | Days to months; 5-20 trades a year | Costs are trivial at this frequency | MEDIUM: aggregate evidence is strong, gold-specific is mixed after snooping (Marshall et al.), seven years give poor power |
| H4 | **Intraday trend at 1h-4h bars with long look-backs** (SMA or Donchian crossovers; long lookbacks beat standard parameters). | Same, plus session-hand-off persistence | Gold 1m resampled | Hours to 2 days; 100-300 trades a year | At 1h+ the $0.4-0.6 cost is under 15% of a typical hourly range | MEDIUM: only peer-reviewed positive gold intraday rule result, but cost treatment UNVERIFIED and rules selected in-sample |
| H5 | **Regime-conditioned trend:** take H3/H4 signals only when forecast volatility is rising or above its median; stay flat in compression. | Trend rules lose in range-bound, low-vol regimes | Gold; H2 forecast | As H3/H4, fewer trades | Cuts whipsaw trades | MEDIUM: plausible, easy to overfit with thresholds |
| H6 | **Stop-cascade continuation:** after price breaks the prior-day high/low (or week extreme, or round number) by more than x spreads, enter in the direction of the break for 15-120 minutes; compare with placebo levels. | Stop-loss orders cluster just beyond the level and produce rapid, self-reinforcing moves lasting hours (Osler 2005) | Gold 1m; prior-day/week extremes in NY-close time | 15-120 min; 1-2 per day | Move after a break often exceeds $1-3, versus a $0.4-0.6 cost | MEDIUM: best microstructure mechanism available, but evidence is FX 1999-2000 and entries are stop orders that pay spread and slippage |
| H7 | **Asia-hours long bias versus NY-hours:** be long (or overweight) during Asia and early London, flat or short in NY hours, net of average gold exposure. | Eastern physical buying; USD home-hours buying in NY (FX analogue) | Gold 1m; DST-aware session clocks | One round trip a day | Needs about 1-2 bps net per day over $0.4-0.6 | MEDIUM: ~1,800 days give good power, but only a thesis claims it and a popular drift would be traded away |
| H8 | **Volatility compression to expansion:** narrow-range hours or days (NR7, squeeze) forecast a larger next-period range; trade a directional break with trend confirmation. | Volatility clustering, orders accumulate in compression | Gold 1m | Hours to days; 50-150 a year | Large expected range relative to cost | MEDIUM: expansion is forecastable, direction is not, so only works with H3/H4 as direction |
| H9 | **Asia-session reversal at the London open:** Asia moves (low informed trading, wide spreads) partly reverse after 08:00 London. | Uninformed Tokyo flow, informed London and NY flow (Iwatsubo et al.) | Gold 1m | 1-3 hours; 1 a day | Reversal needed above $0.6 after Asian-spread costs | LOW: inference from a trading-quality paper, no direct test |
| H10 | **Round-number conditional behaviour:** touch of a $50/$100 level, split by approach direction, tested against arbitrary levels (Osler design); continuation if touched after a trend, fade if first touch in a range. | Take-profit clusters at round numbers, stops just beyond | Gold 1m | 5-60 min | Only if bounce frequency beats the arbitrary-level benchmark by more than costs | LOW: gold barrier evidence is mean/variance not direction; fills on limit orders suffer adverse selection |
| H11 | **Round-number volatility effect as a filter:** vol rises when price is within $1-2 of a barrier; widen stops or skip entries there. | Barrier-related volatility changes in gold series | Gold 1m | Filter only | Avoids stop-outs at predictable noise | LOW-MEDIUM filter, no standalone P&L |
| H12 | **London-fix windows** (pre-fix drift, post-fix reversal around 10:30 and 15:00 London) under the post-2015 electronic auction. | Dealer hedging and auction order imbalance; old PM fix showed early informed trading | Gold 1m, DST-aware | 10-30 min; 2 a day | Cost is large relative to a few-minute move | LOW: all evidence predates March 2015 |
| H13 | **Post-release drift** (5-60 min after NFP, CPI, FOMC): continue or fade the first 5-minute move; execution outside the ban window. | First move done in 90 seconds; the remaining question is drift versus overshoot | Gold 1m; needs calendar | 5-60 min; about 30 events/year | Large post-event ranges | LOW: spread and slippage are worst here and no evidence of drift exists |
| H14 | **Pre-event drift in gold** (long into FOMC/CPI) analogous to the equity pre-FOMC drift. | Risk premium for event uncertainty (equities only) | Gold 1m; calendar | Hours; 8-20 events/year | n/a | LOW: absent in FX and bonds per the authors; no gold evidence |
| H15 | **Intraday momentum:** sign of the return from session open (NY 08:30 or COMEX settlement anchor) to T-30 predicts the last 30 minutes. | Day-trader and informed-trader flow (Gao et al.) | Gold 1m | 30 min; daily | Mid-sized in volatile days only | LOW: equity ETF result, small R-squared, no gold test |
| H16 | **US500 shock to gold haven bid:** after a US500 intraday drawdown beyond x%, buy gold for hours to days. | Safe-haven flow, short-lived | Gold and US500 1m | Hours to days; under 10 a year | Few trades, low cost | LOW: events rare in discovery data, 2020 liquidity phases ran the other way |
| H17 | **Dollar-residual reversion:** regress gold 1h returns on EURUSD and US500; fade large residuals next hours. | Gold-specific order flow decays while macro factors persist | Gold, EURUSD, US500 1m | Hours; 100-250 a year | Residual moves can exceed cost | LOW: no evidence; contemporaneous betas drift |
| H18 | **EURUSD to gold lead-lag at 1-5 minutes.** | Dollar-driven information diffuses to gold slowly | Gold, EURUSD 1m | Minutes | Rarely survives spread | LOW: any lead-lag is under the spread at 1-minute bars |
| H19 | **Real-yield shock continuation:** after a large daily move in the 10-year TIPS yield with a small gold response, gold follows next day. | Opportunity-cost channel, under-reaction | FRED DFII10 (new data); daily gold | 1-3 days; 20-60 a year | Daily moves are large against cost | LOW: relationship documented as level and contemporaneous, instability documented |
| H20 | **COT extremes (weekly):** managed-money net position at multi-year extremes predicts next-weeks return. | Crowding, hedging pressure (Kang et al.) | CFTC weekly (new data) | Weeks; 5-15 a year | Costless | LOW: gold-specific evidence missing, 3-day publication lag, about 360 observations |
| H21 | **Gold/silver ratio reversion.** | Co-movement of two precious metals | Silver 1m (not in mission inputs) | Days to weeks | Low frequency | LOW: promotional evidence only, regime-dependent mean |
| H22 | **Calendar: day-of-week, turn-of-month, September/November seasonal.** | Demand cycles, flow timing | Gold daily | Days; tens a year | Tiny edge | LOW: mixed, small, September untestable in 7 years; run only as a one-off control |
| H23 | **ML meta-labelling:** gradient-boosted model predicts whether an H3/H4/H6 signal is profitable, from time of day, vol state, cross-asset state; purged, embargoed CV. | Filters low-quality signals | Gold, EURUSD, US500 | Same as parent signal | Cuts bad trades | LOW-MEDIUM: gains are marginal and every fit adds trials; only after parent signals pass |
| H24 | **Direct ML direction model on 1m features.** | Pattern recognition | Gold, EURUSD, US500 1m | Minutes; hundreds a day | No | LOW, expected fail: no credible OOS gold evidence; costs dominate |
| H25 | **Fair-value-gap fill trade** (enter on retrace into a 3-bar imbalance, target the gap midpoint). | "Unfilled institutional orders" | Gold 1m | Minutes to hours | Needs fill rate well above random-walk base rate | LOW, expected fail if popular: gaps are revisited often by chance; no evidence |
| H26 | **Order-block retest** (last opposite candle before impulse, enter on return). | Same | Gold 1m | Minutes to hours | n/a | LOW, expected fail if popular: no mechanical definition, hindsight marking |
| H27 | **Market-structure break entry** (CHoCH/BOS reversals) and **liquidity-sweep reversal** (fade a brief breach of an extreme). | Stop run then reversal | Gold 1m | Minutes to hours | n/a | LOW, expected fail if popular: the continuation version (H6) has the supporting mechanism; the reversal version is its opposite, so at most one can be right on a given level |
| H28 | **Naive Asian-range / London-open breakout and fixed-time ORB** (stop entries at the range edge). | Range expansion at London or NY open | Gold 1m | 1-4 hours; 1 a day | Costs on stop entries | LOW, expected fail if popular: crowded, stops sit where others' stops sit; equity ORB result relies on a selection filter gold lacks |
| H29 | **RSI/MACD/Bollinger reversal, fractal support/resistance** | Mean reversion at extremes | Gold 1m | Minutes to hours | n/a | LOW, expected fail: Park and Irwin's survey shows the pre-2000s gains faded; snooping |

### Order of play (priority, by prior then information value)

1. H1 and H2 first, as infrastructure, because every later test needs the cost gate and the sizing.
2. Trend: H3, H4, H5 (one family, small grids, cost sweep 1x, 1.5x, 2x).
3. Levels: H6, then H10 and H11 using Osler's arbitrary-level benchmark, with placebo levels defined before looking.
4. Sessions: H7, then H9; build DST-aware clocks first.
5. Add calendar and yields data only when H13, H14, H19 are to be run; do not fit them from memory of those releases.
6. H23 only after at least one parent signal passes; H24-H29 as controls and to put a number on the popular ideas.

### Integrity notes for the next sessions

- Placebo and arbitrary-level controls are mandatory for H6, H10, H11, H25-H28.
- Each hypothesis needs a pre-stated horizon and level definition; changing definitions after seeing discovery results
  spends trials (ledger rule 2).
- Where a source above is marked [S] or UNVERIFIED, the claim is a pointer, not a result.
- No result in this document should be used to choose parameters; it only sets the search space.
