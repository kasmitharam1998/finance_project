import random
from datetime import datetime,date, timedelta
import math
import pandas as pd
import numpy as np

# to see the same data every run
random.seed(42)
np.random.seed(42)

def trade_data_generator(data_size):

    counterparties = [
        # Major Global Investment Banks (Bulge Bracket)
        "J.P. Morgan",
        "Goldman Sachs",
        "Morgan Stanley",
        "Citigroup",
        "Bank of America",
        "Barclays",
        "UBS",
        "Deutsche Bank",
        "HSBC",
        "BNP Paribas",

        # Major Singapore / APAC Institutional Desks
        "DBS Bank",
        "OCBC Bank",
        "UOB",
        "Standard Chartered",
        "Nomura",
        "Macquarie",

        # Major Market Makers & Electronic Liquidity Providers
        "Citadel Securities",
        "Jane Street",
        "Virtu Financial",
        "Jump Trading",
        "Optiver",
        "Flow Traders"
    ]

    # Format: "TICKER": {"currency": "USD" or "SGD", "base_price": float}
    stock_catalog = {
        # --- US Tech & Growth (15) ---
        "AAPL": {"currency": "USD", "base_price": 230.00},
        "MSFT": {"currency": "USD", "base_price": 430.00},
        "NVDA": {"currency": "USD", "base_price": 140.00},
        "GOOGL": {"currency": "USD", "base_price": 180.00},
        "AMZN": {"currency": "USD", "base_price": 210.00},
        "META": {"currency": "USD", "base_price": 590.00},
        "TSLA": {"currency": "USD", "base_price": 350.00},
        "AVGO": {"currency": "USD", "base_price": 175.00},
        "ORCL": {"currency": "USD", "base_price": 165.00},
        "CRM": {"currency": "USD", "base_price": 320.00},
        "AMD": {"currency": "USD", "base_price": 145.00},
        "NFLX": {"currency": "USD", "base_price": 850.00},
        "ADBE": {"currency": "USD", "base_price": 510.00},
        "INTC": {"currency": "USD", "base_price": 24.00},
        "QCOM": {"currency": "USD", "base_price": 165.00},

        # --- US Financials, Healthcare, Consumer & Industrials (20) ---
        "JPM": {"currency": "USD", "base_price": 240.00},
        "BAC": {"currency": "USD", "base_price": 45.00},
        "GS": {"currency": "USD", "base_price": 580.00},
        "MS": {"currency": "USD", "base_price": 130.00},
        "V": {"currency": "USD", "base_price": 310.00},
        "MA": {"currency": "USD", "base_price": 520.00},
        "BRK.B": {"currency": "USD", "base_price": 460.00},
        "WMT": {"currency": "USD", "base_price": 90.00},
        "COST": {"currency": "USD", "base_price": 940.00},
        "HD": {"currency": "USD", "base_price": 410.00},
        "MCD": {"currency": "USD", "base_price": 295.00},
        "KO": {"currency": "USD", "base_price": 64.00},
        "PEP": {"currency": "USD", "base_price": 165.00},
        "DIS": {"currency": "USD", "base_price": 112.00},
        "NKE": {"currency": "USD", "base_price": 78.00},
        "JNJ": {"currency": "USD", "base_price": 155.00},
        "UNH": {"currency": "USD", "base_price": 585.00},
        "PFE": {"currency": "USD", "base_price": 26.00},
        "XOM": {"currency": "USD", "base_price": 118.00},
        "BA": {"currency": "USD", "base_price": 155.00},

        # --- Singapore SGX Blue Chips / STI Constituents (15) ---
        "D05.SI": {"currency": "SGD", "base_price": 42.50},
        "O39.SI": {"currency": "SGD", "base_price": 16.20},
        "U11.SI": {"currency": "SGD", "base_price": 36.40},
        "Z74.SI": {"currency": "SGD", "base_price": 3.15},
        "C6L.SI": {"currency": "SGD", "base_price": 6.45},
        "BN4.SI": {"currency": "SGD", "base_price": 6.80},
        "U96.SI": {"currency": "SGD", "base_price": 5.30},
        "S63.SI": {"currency": "SGD", "base_price": 4.65},
        "C38U.SI": {"currency": "SGD", "base_price": 2.02},
        "A17U.SI": {"currency": "SGD", "base_price": 2.68},
        "9CI.SI": {"currency": "SGD", "base_price": 2.75},
        "F34.SI": {"currency": "SGD", "base_price": 3.10},
        "G13.SI": {"currency": "SGD", "base_price": 0.78},
        "Y92.SI": {"currency": "SGD", "base_price": 0.54},
        "S58.SI": {"currency": "SGD", "base_price": 3.85},
    }

    mu = math.log(1000)
    sigma = 1.2
    fake_trade_data = []
    start_date = date(2026, 1, 1)
    end_date = date(2026, 12, 12)

    for i in range(data_size):
        temp_dict = {}

        # Pick a random ticker from the 50
        selected_ticker = random.choice(list(stock_catalog.keys()))

        trade_id = f"T{i + 1:06d}"

        buy_sell = random.choice(["BUY", "SELL"])
        quantity = max(100, round(random.lognormvariate(mu, sigma) / 100) * 100)

        base_price = stock_catalog[selected_ticker]["base_price"]

        # Price moves randomly within -5% to +5% of the base price
        pct_change = random.uniform(-0.05, 0.05)
        price = round(base_price * (1 + pct_change), 2)

        days_between = (end_date - start_date).days
        trade_date = start_date + timedelta(days=random.randint(0, days_between))

        #check for weekday
        while trade_date.weekday() in (5,6):
            trade_date = start_date + timedelta(days=random.randint(0, days_between))

        settlement_date = trade_date + timedelta(days=1)
        while settlement_date.weekday() in (5,6):
            settlement_date = settlement_date + timedelta(days=1)

        counterparty = random.choice(counterparties)
        temp_dict["trade_id"] = trade_id
        temp_dict["ticker"] = selected_ticker
        temp_dict["buy_sell"] = buy_sell
        temp_dict["price"] = price
        temp_dict["quantity"] = quantity
        temp_dict["trade_date"] = trade_date
        temp_dict["counterparty"] = counterparty
        temp_dict["currency"] = stock_catalog[selected_ticker]["currency"]
        temp_dict["trade_value"] = round(price * quantity,2)
        temp_dict["settlement_date"] = settlement_date

        fake_trade_data.append(temp_dict)
    return fake_trade_data


def update_trade_status(trade_data_df,date_given):

    trade_data_df['trade_date'] = pd.to_datetime(trade_data_df['trade_date'])
    trade_data_df['settlement_date'] = pd.to_datetime(trade_data_df['settlement_date'])

    # Define your IF and ELIF conditions
    conditions = [
        (trade_data_df['trade_date'] == date_given),  # IF
        (trade_data_df['trade_date'] < date_given) & (trade_data_df['settlement_date'] > date_given),  # ELIF
        trade_data_df['settlement_date'] == date_given,
        trade_data_df['settlement_date'] < date_given
    ]

    # Define the matching outputs
    choices = ['EXECUTED', 'CONFIRMED', 'PENDING_SETTLEMENT','SETTLED']

    # Apply with a final ELSE default
    trade_data_df['status'] = np.select(conditions, choices, default='UNKNOWN')

    # Condition: row is currently 'SETTLED' AND hits the < 5% random probability
    fail_mask = (trade_data_df['status'] == 'SETTLED') & (
            np.random.rand(len(trade_data_df)) < 0.05
    )

    # Update matching rows to 'FAILED', keep existing STATUS for all others
    trade_data_df['status'] = np.where(
        fail_mask, 'FAILED', trade_data_df['status']
    )

    failure_reasons = [
    'INSUFFICIENT_SECURITIES',
    'WRONG_SSI',
    'UNMATCHED_TRADE',
    'LATE_CONFIRMATION',
    'INSUFFICIENT_CASH',
    'FX_NOT_SETTLED']

    weights = [0.35, 0.20, 0.15, 0.12, 0.10, 0.08]

    trade_data_df['fail_reason'] = np.where(
        trade_data_df['status'] == 'FAILED',
        np.random.choice(failure_reasons, size=len(trade_data_df), p=weights),
        None,  # Or '' for non-failed rows
    )

    return trade_data_df



#trade data is created
# pd.set_option("display.max_columns", None)
# trade_data = trade_data_generator(data_size=1000)
# trade_data_df = pd.DataFrame(trade_data)
#
#
# #status column is added
# trade_status_updated_df = update_trade_status(trade_data_df,pd.to_datetime('2026-12-12'))
# trade_status_updated_df.to_csv("trades.csv", index=False)




#for test cases only
#basic weekday and qunaity checks
# print(pd.to_datetime(trade_data_df["trade_date"]).dt.day_name().value_counts())
# print(trade_data_df["quantity"].describe())
#
# trade_data_df.to_csv("trades.csv", index=False)














