# Settlement Lab

A learning project that simulates equity trade settlement and adds AI on top, one step at a time. The end goal is a **Settlement Ops Copilot**: an AI agent that spots, explains and helps resolve failed trades.

All data is synthetic. Real settlement data is private, so the project generates its own realistic trades.

## Progress

| Week | Built | Status |
| --- | --- | --- |
| 1 | Synthetic trade generator | Done |
| 2 | Trade lifecycle simulator, settlement fails, LLM fail summaries | Done |
| 3 | Reconciliation tool | Next |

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

## What I learned

**Feed the LLM clean facts, not raw data.** The first version sent each trade as a raw JSON row. Of 54 summaries, about 10 had factual errors (wrong seller, BUY called a "sale", swapped dates, invented numbers) and about 20 said the failed trade "was settled".

The fix was on the Python side:
- send only the fields that matter, as plain sentences
- format dates cleanly (`18 Mar 2026` instead of `2026-03-18 00:00:00`)
- translate fail codes into plain English before the prompt
- work out who was the buyer and seller in Python and state it as a fact
- say explicitly that the trade did not settle

Result: **errors dropped from ~30 to 2 out of 54.** The rule I'm keeping for the rest of the project: Python does the logic, the LLM does the wording.

**Other lessons**
- A `while` loop condition describes what you *don't* want; the loop throws it away until it gets what you do want.
- `random.seed()` doesn't seed `numpy`. Both need seeding for reproducible results.
- Trade sizes aren't uniform. A log-normal distribution gives the realistic shape of many small trades and a few huge ones, which a future anomaly detector needs.

## How to run

Requirements: Python 3.10+, `pandas`, `numpy`, `ollama`, and Ollama installed locally.

```bash
pip install pandas numpy ollama
ollama pull llama3.2:3b

python finance_data_generator.py   # creates trades.csv
python trade_summarizer.py         # creates failed_trades_with_summaries.csv
```

## Roadmap

- **Weeks 3–4:** reconciliation tool and Streamlit dashboard
- **Weeks 5–8:** ML fail predictor (XGBoost), anomaly detection, SHAP explanations
- **Weeks 9–12:** SWIFT/ISO 20022 message parsing, RAG over settlement rules, break-resolution email drafter
- **Weeks 13–16:** multi-agent settlement copilot with human approval
