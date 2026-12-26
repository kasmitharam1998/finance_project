import pandas as pd
import numpy as np

# 1. Disable row truncation globally in your script
pd.set_option('display.max_rows', None)


def classify_rows(row):
    break_dict = {"MISSING_ON_THEIR_SIDE":"NOT_BOOKED_BY_COUNTERPARTY",
                  "EXTRA_ON_THEIR_SIDE":"NOT_BOOKED_BY_US",
                  "SIDE_BREAK":"WRONG_DIRECTION",
                  "TICKER_BREAK":"WRONG_SECURITY",
                  "an_extra_or_missing_zero":"EXTRA_OR_MISSING_ZERO",
                  "off_by_one_lot_of_100_shares":"OFF_BY_ONE_LOT",
                  "UNKNOWN":"UNKNOWN",
                  "off_by_bday":"OFF_BY_ONE_DAY",
                  "SWAPPED":"TRANSPOSED_DIGITS",
                  "SMALL_PRICE_DIFF":"SMALL_PRICE_DIFF"}
    causes = []
    break_types = str(row["break_type"]).split("; ")
    for i in break_types:
        if i in break_dict:
            causes.append(break_dict[i])
        elif i == "QUANTITY_BREAK":
            ours = row["quantity_ours"]
            theirs = row["quantity_theirs"]

            # 1. Specifically detect the "extra zero" (10x) error
            is_10x_qty_theirs = np.isclose(
                ours,
                theirs * 10,
                rtol=0,
                atol=1e-4,
                equal_nan=False  # Ensures NaN rows (missing/extra) return False instead of True
            )

            is_10x_qty_ours = np.isclose(
                theirs,
                ours * 10,
                rtol=0,
                atol=1e-4,
                equal_nan=False  # Ensures NaN rows (missing/extra) return False instead of True
            )

            if is_10x_qty_theirs or is_10x_qty_ours:
                causes.append(break_dict["an_extra_or_missing_zero"])
            elif abs(ours - theirs) == 100:
                causes.append(break_dict["off_by_one_lot_of_100_shares"])
            else:
                causes.append("UNKNOWN")

        elif i == "DATE_BREAK":
            ours = pd.to_datetime(row["settlement_date_ours"])
            theirs = pd.to_datetime(row["settlement_date_theirs"])

            if (ours +pd.offsets.BDay(1) == theirs) or (theirs +pd.offsets.BDay(1) == ours) :
                causes.append(break_dict["off_by_bday"])
            else:
                causes.append("UNKNOWN")

        elif i == "PRICE_BREAK":
            ours = (row["price_ours"])
            theirs = (row["price_theirs"])
            ours_str = f"{row['price_ours']:.2f}"
            theirs_str = f"{row['price_theirs']:.2f}"

            swapped_ours = ours_str[:-2] + ours_str[-1] + ours_str[-2] if len(ours_str) >= 2 else ours_str
            swapped_theirs = theirs_str[:-2] + theirs_str[-1] + theirs_str[-2] if len(theirs_str) >= 2 else theirs_str

            if (ours_str == swapped_theirs) or (swapped_ours == theirs_str):
                causes.append(break_dict["SWAPPED"])
            elif abs(ours - theirs) <= 0.10:
                causes.append(break_dict["SMALL_PRICE_DIFF"])
            else:
                causes.append("UNKNOWN")
        else:
            causes.append("UNKNOWN")
    return  "; ".join(causes)

merged_df = pd.read_csv("merged.csv")

#only breaks will be filterd here
failed_trades_df = merged_df[merged_df["break_type"] != "MATCHED"].copy()
failed_trades_df['likely_cause'] = failed_trades_df.apply(classify_rows, axis=1)

failed_trades_df.to_csv('breaks_with_causes.csv', index=False)