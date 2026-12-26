import numpy as np
import pandas as pd

# Setup reproducible seed
rng = np.random.default_rng(42)

# Work on a copy representing "their side"
their_df = pd.read_csv("trades.csv")

# Sample 10% and split into 5 buckets
sample_df = their_df.sample(frac=0.1, random_state=42)
price_rows, qty_rows, date_rows, missing_rows, extra_rows = [
    sample_df.iloc[idx].copy() for idx in np.array_split(range(len(sample_df)), 5)
]

# List to collect answer key records
audit_records = []

# ---------------------------------------------------------
# 1. PRICE TYPO: Swap last two digits OR add a few cents
# ---------------------------------------------------------
def corrupt_price(val):
    s = f"{val:.2f}"
    # 50% chance to swap last two decimal digits (if they differ), else add +/- 0.01 to 0.09
    if rng.random() < 0.5 and s[-1] != s[-2]:
        return float(s[:-2] + s[-1] + s[-2])
    cents = rng.choice([-0.09, -0.05, -0.02, 0.02, 0.05, 0.09])
    return round(val + cents, 2)

orig_prices = price_rows['price'].copy()
price_rows['price'] = price_rows['price'].apply(corrupt_price)

audit_records.append(pd.DataFrame({
    'trade_id': price_rows['trade_id'],
    'break_type': 'Price typo',
    'original_value': orig_prices.astype(str),
    'broken_value': price_rows['price'].astype(str)
}))

# ---------------------------------------------------------
# 2. QUANTITY ERROR: Multiply by 10 OR add/subtract 100
# ---------------------------------------------------------
orig_qtys = qty_rows['quantity'].copy()
qty_choice = rng.choice(['10x', 'plus_100', 'minus_100'], size=len(qty_rows))

qty_rows['quantity'] = np.select(
    [qty_choice == '10x', qty_choice == 'plus_100', qty_choice == 'minus_100'],
    [orig_qtys * 10, orig_qtys + 100, np.maximum(1, orig_qtys - 100)], # avoids <= 0
    default=orig_qtys
)

audit_records.append(pd.DataFrame({
    'trade_id': qty_rows['trade_id'],
    'break_type': 'Quantity error',
    'original_value': orig_qtys.astype(str),
    'broken_value': qty_rows['quantity'].astype(str)
}))

# ---------------------------------------------------------
# 3. DATE ERROR: Push settlement date forward 1 business day
# ---------------------------------------------------------
orig_dates = pd.to_datetime(date_rows['settlement_date'])
# pd.offsets.BDay(1) automatically skips weekends (Fri -> Mon)
new_dates = orig_dates + pd.offsets.BDay(1)
date_rows['settlement_date'] = new_dates.dt.strftime('%Y-%m-%d') # keep format consistent

audit_records.append(pd.DataFrame({
    'trade_id': date_rows['trade_id'],
    'break_type': 'Date error',
    'original_value': orig_dates.dt.strftime('%Y-%m-%d'),
    'broken_value': date_rows['settlement_date']
}))

# ---------------------------------------------------------
# 4. MISSING ON THEIR SIDE: Drop rows from their copy
# ---------------------------------------------------------
audit_records.append(pd.DataFrame({
    'trade_id': missing_rows['trade_id'],
    'break_type': 'Missing on their side',
    'original_value': 'Present',
    'broken_value': 'Dropped'
}))

# ---------------------------------------------------------
# 5. EXTRA ON THEIR SIDE: Add new rows with new trade IDs
# ---------------------------------------------------------
# Generate distinct new trade IDs (adjust prefix/format to match your IDs)
new_ids = [f"TRD_EXTRA_{i+1:04d}" for i in range(len(extra_rows))]
extra_rows['trade_id'] = new_ids

audit_records.append(pd.DataFrame({
    'trade_id': extra_rows['trade_id'],
    'break_type': 'Extra on their side',
    'original_value': 'Not in your file',
    'broken_value': 'Added'
}))

# ---------------------------------------------------------
# APPLY ALL CHANGES TO THEIR_DF & BUILD ANSWER KEY
# ---------------------------------------------------------
their_df.update(price_rows)
their_df.update(qty_rows)
their_df.update(date_rows)
their_df = their_df.drop(index=missing_rows.index)
their_df = pd.concat([their_df, extra_rows], ignore_index=True)

# Combine all logs into one clean Answer Key DataFrame
answer_key_df = pd.concat(audit_records, ignore_index=True)

# Optional: Save both files
their_df.to_csv('counterparty_trades.csv', index=False)
answer_key_df.to_csv('reconciliation_answer_key.csv', index=False)
