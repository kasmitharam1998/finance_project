# Settlement Lab

A learning project that simulates equity trade settlement and adds AI on top, one step at a time. The end goal is a **Settlement Ops Copilot**: an AI agent that spots, explains and helps resolve failed trades.

All data is synthetic. Real settlement data is private, so the project generates its own realistic trades.

## Progress

| Week | Built | Status |
| --- | --- | --- |
| 1 | Synthetic trade generator | Done |
| 2 | Trade lifecycle simulator, settlement fails, LLM fail summaries | Done |
| 3 | Counterparty file generator, reconciliation tool, break cause classifier | Done |
| 4 | Streamlit dashboard | Next |

## What it does

### 1. Trade generator (`finance_data_generator.py`)

Generates realistic equity trades across 50 US and Singapore (SGX) stocks and 22 counterparties.

| Field | How it's generated |
| --- | --- |
| `trade_id` | Sequential, e.g. `T000001` |
| `ticker`, `currency` | Picked from a fixed catalog of 50 stocks (USD and SGD) |
| `buy_sell` | BUY or SELL, from our firm's side |
| `price` | Base price per stock, ±5% random movement |
| `quantity` | Log-normal distribution (median ~1,000 shares, long tail to 100k+), rounded to lots of 100 |
| `trade_date` | Random weekday between 1 Jan and 12 Dec 2026 |
| `settlement_date` | T+1 business day (Friday trades settle Monday) |
| `counterparty` | Major global banks, APAC banks and market makers |
| `trade_value` | price × quantity |

Random seeds (`random` and `numpy`) are fixed, so every run produces identical data.

### 2. Lifecycle simulator

Assigns each trade a status based on a chosen "today", which works like a time machine:

| Situation | Status |
| --- | --- |
| Traded today | `EXECUTED` |
| Traded, waiting for settlement date | `CONFIRMED` |
| Settlement date is today | `PENDING_SETTLEMENT` |
| Settlement date has passed | `SETTLED` |
| Due to settle, but didn't (~5% of due trades) | `FAILED` |

Each failed trade gets a weighted fail reason:

| Reason | Weight |
| --- | --- |
| `INSUFFICIENT_SECURITIES` | 35% |
| `WRONG_SSI` | 20% |
| `UNMATCHED_TRADE` | 15% |
| `LATE_CONFIRMATION` | 12% |
| `INSUFFICIENT_CASH` | 10% |
| `FX_NOT_SETTLED` | 8% |

Sample run (1,000 trades, today = 12 Dec 2026): 939 settled, 54 failed, 7 confirmed.

### 3. LLM fail summaries (`trade_summarizer.py`)

A local LLM writes a plain-English summary of each failed trade, for example:

> Trade T000043: SELL 1200 shares of D05.SI, traded on 18 Mar 2026, due to settle on 19 Mar 2026, failed due to insufficient shares to deliver. The trade failed because our firm (seller) did not have enough shares to fulfill the sale to Jane Street (buyer).

- Model: `llama3.2:3b` via [Ollama](https://ollama.com), running locally and free
- `temperature = 0` for consistent output
- Output: `failed_trades_with_summaries.csv`

### 4. Counterparty file generator (`counterparty_file_generator.py`)

Every trade is recorded twice: once by our firm and once by the counterparty. This script builds the counterparty's copy of our trades and deliberately breaks 10% of it (100 trades, 20 per type):

| Break | Example |
| --- | --- |
| Price | 145.78 → 145.87 (swapped digits) or a few cents off |
| Quantity | 1,500 → 15,000 (extra zero) or off by one lot of 100 |
| Settlement date | pushed one business day later |
| Missing on their side | trade dropped from their file |
| Extra on their side | a trade we never booked |

Every injected break is logged in `reconciliation_answer_key.csv`, which is used only to score the recon tool, never to detect breaks.

### 5. Reconciliation tool (`reconciliation.py`)

Matches our file against the counterparty's on `trade_id` and compares every trade field by field.

- Checks ticker, buy/sell side, price, quantity and settlement date
- Price tolerance of $0.005, so rounding differences don't count as breaks
- Reports **every** break on a trade (e.g. `PRICE_BREAK; DATE_BREAK`), not just the first
- Field checks run only on trades found in both files, so missing or extra trades can't trigger false breaks
- Scores itself against the answer key and exports `reconciliation_report.xlsx` with three tabs: test report, breaks only, all trades

**Result: 100 of 100 injected breaks caught, 0 false alarms.** Extra tests: a $0.001 price difference stays matched, a trade with two breaks reports both, and a BUY/SELL mismatch is caught.

### 6. Break cause classifier (`break_classifier.py`)

Rule-based guesses at *why* each break happened, the first thing an ops analyst checks:

| Break | Rule | Likely cause |
| --- | --- | --- |
| Quantity | 10× or ÷10 | `EXTRA_OR_MISSING_ZERO` |
| Quantity | differs by exactly 100 | `OFF_BY_ONE_LOT` |
| Price | last two digits swapped | `TRANSPOSED_DIGITS` |
| Price | differs by $0.10 or less | `SMALL_PRICE_DIFF` |
| Date | one business day apart | `OFF_BY_ONE_DAY` |
| Side / ticker | always | `WRONG_DIRECTION` / `WRONG_SECURITY` |
| Missing / extra | always | `NOT_BOOKED_BY_COUNTERPARTY` / `NOT_BOOKED_BY_US` |

**Result: 99 of 100 breaks explained.** The one `UNKNOWN` (quantity 100 → 1) really doesn't fit any rule, which is the honest answer. Output: `breaks_with_causes.csv`. These rules are the baseline a future ML model has to beat.

## What I learned

**Feed the LLM clean facts, not raw data.** The first version sent each trade as a raw JSON row. Of 54 summaries, about 10 had factual errors (wrong seller, BUY called a "sale", swapped dates, invented numbers) and about 20 said the failed trade "was settled".

The fix was on the Python side:
- send only the fields that matter, as plain sentences
- format dates cleanly (`18 Mar 2026` instead of `2026-03-18 00:00:00`)
- translate fail codes into plain English before the prompt
- work out who was the buyer and seller in Python and state it as a fact
- say explicitly that the trade did not settle

Result: **errors dropped from ~30 to 2 out of 54.** The rule I'm keeping for the rest of the project: Python does the logic, the LLM does the wording.

**Test against an answer key, and keep it separate.** Injecting known breaks made it possible to measure the recon tool exactly (caught, missed, false alarms). The key is only read at the scoring step, so a passing test can't be faked.

**Report every break, not just the first.** The first version used `np.select`, which stops at the first match, so a trade with a wrong price *and* a wrong date showed only the price. In ops, that means someone fixes half the problem and the trade still fails.

**Rule order matters.** A swapped-digit price (523.01 → 523.10) is also a small difference, so the swap check runs first. Two quantity bugs only appeared when the counts were checked against expectations: a 10× check that only worked in one direction, and results saved as Python lists instead of text.

**Other lessons**
- A `while` loop condition describes what you *don't* want; the loop throws it away until it gets what you do want.
- `random.seed()` doesn't seed `numpy`. Both need seeding for reproducible results.
- Trade sizes aren't uniform. A log-normal distribution gives the realistic shape of many small trades and a few huge ones, which a future anomaly detector needs.
- `pd.offsets.BDay(1)` moves a date by business days, so a Friday becomes a Monday. Plain `+1 day` would create Saturday dates that are obviously invalid.
- Compare decimals with `np.isclose`, not `==`, because floating-point values can be off by tiny amounts.
- `DataFrame.update()` matches rows by index, not by any ID column, so the indexes must line up.

## How to run

Requirements: Python 3.10+, `pandas`, `numpy`, `ollama`, and Ollama installed locally.

```bash
pip install pandas numpy ollama
ollama pull llama3.2:3b

python finance_data_generator.py      # creates trades.csv
python trade_summarizer.py            # creates failed_trades_with_summaries.csv
python counterparty_file_generator.py # creates counterparty_trades.csv + answer key
python reconciliation.py              # creates merged.csv + reconciliation_report.xlsx
python break_classifier.py            # creates breaks_with_causes.csv
```

`reconciliation.py` also needs `openpyxl` for the Excel report (`pip install openpyxl`).

## Roadmap

- **Week 4:** Streamlit dashboard with KPIs, charts, filters and an AI daily ops summary
- **Weeks 5–8:** ML fail predictor (XGBoost), anomaly detection, SHAP explanations
- **Weeks 9–12:** SWIFT/ISO 20022 message parsing, RAG over settlement rules, break-resolution email drafter
- **Weeks 13–16:** multi-agent settlement copilot with human approval
