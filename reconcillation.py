import numpy as np
import pandas as pd

COLUMNS = ["trade_id", "ticker", "buy_sell", "price", "quantity", "settlement_date"]
PRICE_TOLERANCE = 0.005  # differences up to half a cent count as rounding, not a break

# ---------------------------------------------------------
# 1. LOAD BOTH FILES AND LINE THEM UP SIDE BY SIDE
# ---------------------------------------------------------
our_file = pd.read_csv("trades.csv")[COLUMNS]
counterparty_file = pd.read_csv("counterparty_trades.csv")[COLUMNS]

merged = pd.merge(
    our_file,
    counterparty_file,
    on="trade_id",
    how="outer",
    indicator=True,
    suffixes=("_ours", "_theirs"),
)

in_both = merged["_merge"] == "both"

# ---------------------------------------------------------
# 2. FIELD CHECKS (only for trades that exist in both files)
# ---------------------------------------------------------
# A missing or extra trade has NaN on one side, and NaN always compares as
# "different", so every check is limited to rows found in both files.
checks = {
    "TICKER_BREAK": merged["ticker_ours"] != merged["ticker_theirs"],
    "SIDE_BREAK": merged["buy_sell_ours"] != merged["buy_sell_theirs"],
    "PRICE_BREAK": (merged["price_ours"] - merged["price_theirs"]).abs() > PRICE_TOLERANCE,
    "QUANTITY_BREAK": merged["quantity_ours"] != merged["quantity_theirs"],
    "DATE_BREAK": pd.to_datetime(merged["settlement_date_ours"])
    != pd.to_datetime(merged["settlement_date_theirs"]),
}

for break_name, mask in checks.items():
    merged[break_name] = mask & in_both

# ---------------------------------------------------------
# 3. LIST EVERY BREAK ON EACH TRADE (not just the first one)
# ---------------------------------------------------------
def list_breaks(row):
    if row["_merge"] == "left_only":
        return "MISSING_ON_THEIR_SIDE"
    if row["_merge"] == "right_only":
        return "EXTRA_ON_THEIR_SIDE"
    found = [break_name for break_name in checks if row[break_name]]
    return "; ".join(found) if found else "MATCHED"


merged["break_type"] = merged.apply(list_breaks, axis=1)
merged["break_count"] = np.where(
    merged["break_type"] == "MATCHED", 0, merged["break_type"].str.count(";") + 1
)

recon_df = merged.drop(columns=["_merge"])
recon_df.to_csv("merged.csv", index=False)

# ---------------------------------------------------------
# 4. SCORE AGAINST THE ANSWER KEY (used only here, never for detection)
# ---------------------------------------------------------
# The answer key uses older labels, so map them to the new break names.
KEY_LABELS = {
    "Price typo": "PRICE_BREAK",
    "Quantity error": "QUANTITY_BREAK",
    "Date error": "DATE_BREAK",
    "Missing on their side": "MISSING_ON_THEIR_SIDE",
    "Extra on their side": "EXTRA_ON_THEIR_SIDE",
}

answer_key_df = pd.read_csv("reconciliation_answer_key.csv")
answer_key_df["expected"] = answer_key_df["break_type"].map(KEY_LABELS)

detected_breaks = recon_df.loc[recon_df["break_type"] != "MATCHED", ["trade_id", "break_type"]]
detected_breaks = detected_breaks.rename(columns={"break_type": "detected"})

score = pd.merge(answer_key_df[["trade_id", "expected"]], detected_breaks, on="trade_id", how="outer")


def was_caught(row):
    # A trade can have several breaks; it counts as caught if the expected one is among them
    if pd.isna(row["expected"]) or pd.isna(row["detected"]):
        return False
    return row["expected"] in row["detected"].split("; ")


score["caught"] = score.apply(was_caught, axis=1)

missed = score[score["expected"].notna() & ~score["caught"]]
false_alarms = score[score["expected"].isna()]

status = "PASS" if missed.empty and false_alarms.empty else "FAIL"

print(f"{status}: caught {score['caught'].sum()} of {len(answer_key_df)} injected breaks")
print(f"Missed: {len(missed)} | Breaks not in the answer key: {len(false_alarms)}")
if not missed.empty:
    print("\nMissed breaks:\n", missed)
if not false_alarms.empty:
    print("\nBreaks not in the answer key:\n", false_alarms)

# ---------------------------------------------------------
# 5. EXPORT TO MULTI-TAB EXCEL WORKBOOK
# ---------------------------------------------------------
test_summary_df = pd.DataFrame({
    "Metric": [
        "Test Status",
        "Injected Breaks (Answer Key)",
        "Caught",
        "Missed",
        "Breaks Not In Answer Key",
        "Trades With More Than One Break",
    ],
    "Result": [
        status,
        len(answer_key_df),
        int(score["caught"].sum()),
        len(missed),
        len(false_alarms),
        int((recon_df["break_count"] > 1).sum()),
    ],
})

breaks_only_df = recon_df[recon_df["break_type"] != "MATCHED"]
problems_df = pd.concat([missed, false_alarms])

with pd.ExcelWriter("reconciliation_report.xlsx", engine="openpyxl") as writer:
    test_summary_df.to_excel(writer, sheet_name="Test_Report", index=False)
    if not problems_df.empty:
        problems_df.to_excel(writer, sheet_name="Test_Report", index=False, startrow=len(test_summary_df) + 3)
    breaks_only_df.to_excel(writer, sheet_name="Breaks_Only", index=False)
    recon_df.to_excel(writer, sheet_name="All_Trades", index=False)

print(f"Saved reconciliation_report.xlsx (Test Status: {status})")