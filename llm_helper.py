import ollama
from finance_data_generator import *
import json

def summarazie_trades(random_row):
    summaries = []
    failure_reasons = {
        # Securities side (seller)
        "INSUFFICIENT_SECURITIES": "the seller did not have enough shares to deliver",
        "PENDING_RECEIPT": "the seller was still waiting to receive the shares from another trade",
        "SECURITIES_ON_LOAN": "the shares were lent out and not returned in time",
        "CORPORATE_ACTION": "a corporate action changed the shares, so the trade details no longer matched",

        # Cash side (buyer)
        "INSUFFICIENT_CASH": "the buyer did not have enough cash to pay",
        "FX_NOT_SETTLED": "the buyer's currency conversion had not arrived in time",
        "CREDIT_LIMIT_EXCEEDED": "the buyer was over its credit limit, so the payment was blocked",

        # Instructions and matching
        "WRONG_SSI": "the settlement instructions were wrong or outdated",
        "UNMATCHED_TRADE": "the two sides' trade details did not match",
        "LATE_CONFIRMATION": "the trade was not confirmed in time",
        "MISSING_INSTRUCTION": "one side never sent its settlement instruction",
    }

    # Convert row to a dict of {column_name: value}
    # default=str safely handles pandas Timestamps/dates
    for idx, row in random_row.iterrows():
        # row_text = json.dumps(row.to_dict(), indent=2, default=str)
        reason_code = row['fail_reason']
        fail_reason = failure_reasons[reason_code]
        counterparty = row['counterparty']

        trade_date = pd.to_datetime(row["trade_date"]).strftime("%d %b %Y")
        due_date = pd.to_datetime(row["settlement_date"]).strftime("%d %b %Y")

        if row["buy_sell"] == "SELL":
            roles = f"Our firm was the seller and {counterparty} was the buyer."
        else:
            roles = f"{counterparty} was the seller and our firm was the buyer."


        # take any row from a csv file being read
        response = ollama.chat(
            model="llama3.2:3b",
            messages=[{"role": "system", "content": "You are a financial analyst, who can summarize trades details efficiently"},
                      {
                          "role": "user",
                          "content": f"""Analyze this failed trade record, and summarize in two sentences:
                                        Trade {row['trade_id']}: {row['buy_sell']} {row['quantity']} 
                                            shares of {row['ticker']}, 
                                            traded on {trade_date}, 
                                            due to settle on {due_date}. 
                                            The trade did NOT settle.
                                         Requirements:
                                            - Reply with only the summary. No introduction.
                                            - You MUST explicitly state the trade_id, ticker, quantity, trade_date, and settlement_date.
                                            - Only use the facts given. Do not invent details.
                                            - {roles} The trade failed because {fail_reason}.
                                        """
        }
                      ],
            options={"temperature": 0}
        )

        # Extract the text string from Ollama's response object
        summaries.append(response['message']['content'].strip())

    # Add the collected summaries as a new column to your DataFrame
    random_row['summary'] = summaries

    # random_row is already a DataFrame with the new 'summary' column
    random_row.to_csv('failed_trades_with_summaries.csv', index=False)
    return random_row

trade_data = trade_data_generator(data_size=1000)
trade_data_df = pd.DataFrame(trade_data)

# # status column is added
trade_status_updated_df = update_trade_status(trade_data_df, pd.to_datetime('2026-12-12'))
trade_data_df.to_csv("trades.csv", index=False)
trade_status_updated_df = trade_status_updated_df[trade_status_updated_df["status"] == "FAILED"].copy()
# random_row = trade_status_updated_df.sample(n=1)

response = summarazie_trades(trade_status_updated_df)
print(response)