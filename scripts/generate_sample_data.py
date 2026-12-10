"""Generate data/sample/online_retail_sample.csv, a small synthetic Online Retail II extract.

The real dataset (1M rows) is too large for CI and is not redistributed here. This file
has the same columns and the same kinds of problems (missing customers, duplicates,
cancelled invoices, returns, zero prices, bulk orders), so every cleaning rule and every
dbt test is exercised in a few seconds.

    python scripts/generate_sample_data.py

The output is deterministic (fixed seed): re-running it produces the same file.
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
OUT = Path(__file__).resolve().parents[1] / "data" / "sample" / "online_retail_sample.csv"
HEADER = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price",
          "Customer ID", "Country"]

PRODUCTS = [
    ("85048", "15CM CHRISTMAS GLASS BALL 20 LIGHTS", 6.95),
    ("79323P", "PINK CHERRY LIGHTS", 6.75),
    ("22041", 'RECORD FRAME 7" SINGLE SIZE', 2.10),
    ("21232", "STRAWBERRY CERAMIC TRINKET BOX", 1.25),
    ("22064", "PINK DOUGHNUT TRINKET POT", 1.65),
    ("21871", "SAVE THE PLANET MUG", 1.25),
    ("21523", "FANCY FONT HOME SWEET HOME DOORMAT", 5.95),
    ("22350", "CAT BOWL", 2.55),
    ("22138", "BAKING SET 9 PIECE RETROSPOT", 4.95),
    ("84879", "ASSORTED COLOUR BIRD ORNAMENT", 1.69),
    ("22423", "REGENCY CAKESTAND 3 TIER", 12.75),
    ("85123A", "WHITE HANGING HEART T-LIGHT HOLDER", 2.55),
    ("47566", "PARTY BUNTING", 4.95),
    ("20725", "LUNCH BAG RED RETROSPOT", 1.65),
    ("22720", "SET OF 3 CAKE TINS PANTRY DESIGN", 4.95),
    ("21212", "PACK OF 72 RETROSPOT CAKE CASES", 0.55),
    ("22197", "SMALL POPCORN HOLDER", 0.85),
    ("23084", "RABBIT NIGHT LIGHT", 2.08),
    ("22086", "PAPER CHAIN KIT 50'S CHRISTMAS", 2.95),
    ("84077", "WORLD WAR 2 GLIDERS ASSTD DESIGNS", 0.29),
    ("22457", "NATURAL SLATE HEART CHALKBOARD", 2.95),
    ("22469", "HEART OF WICKER SMALL", 1.65),
    ("21034", "REX CASH+CARRY JUMBO SHOPPER", 0.95),
    ("22178", "VICTORIAN GLASS HANGING T-LIGHT", 1.25),
    ("21181", "PLEASE ONE PERSON METAL SIGN", 2.10),
    ("22960", "JAM MAKING SET WITH JARS", 4.25),
    ("21754", "HOME BUILDING BLOCK WORD", 5.95),
    ("22411", "JUMBO SHOPPER VINTAGE RED PAISLEY", 1.95),
    ("21080", "SET/20 RED RETROSPOT PAPER NAPKINS", 0.85),
    ("22693", "GROW A FLYTRAP OR SUNFLOWER IN TIN", 1.25),
    ("22549", "PICTURE DOMINOES", 1.45),
    ("22621", "TRADITIONAL KNITTING NANCY", 1.65),
    ("21731", "RED TOADSTOOL LED NIGHT LIGHT", 1.65),
    ("22910", "PAPER CHAIN KIT VINTAGE CHRISTMAS", 2.95),
    ("23203", "JUMBO BAG DOILEY PATTERNS", 2.08),
    ("22666", "RECIPE BOX PANTRY YELLOW DESIGN", 2.95),
    ("21977", "PACK OF 60 PINK PAISLEY CAKE CASES", 0.55),
    ("22383", "LUNCH BAG SUKI DESIGN", 1.65),
    ("22113", "GREY HEART HOT WATER BOTTLE", 3.75),
    ("82482", "WOODEN PICTURE FRAME WHITE FINISH", 2.55),
    ("22835", "HOT WATER BOTTLE I AM SO POORLY", 4.65),
    ("21166", "COOK WITH WINE METAL SIGN", 2.08),
    ("48194", "DOORMAT HEARTS", 7.95),
    ("22379", "RECYCLING BAG RETROSPOT", 2.10),
    ("21094", "SET/6 RED SPOTTY PAPER PLATES", 0.85),
    ("22620", "4 TRADITIONAL SPINNING TOPS", 1.25),
    ("21430", "SET/3 RED GINGHAM ROSE STORAGE BOX", 3.75),
    ("22616", "PACK OF 12 LONDON TISSUES", 0.29),
    ("84946", "ANTIQUE SILVER T-LIGHT GLASS", 1.25),
    ("22180", "RETROSPOT LAMP", 9.95),
    ("POST", "POSTAGE", 18.00),
    ("21108", "FAIRY CAKE FLANNEL ASSORTED COLOUR", 2.55),
    ("22914", "BLUE COAT RACK PARIS FASHION", 4.95),
    ("21485", "RETROSPOT HEART HOT WATER BOTTLE", 4.95),
    ("22748", "POPPY'S PLAYHOUSE KITCHEN", 2.10),
    ("22745", "POPPY'S PLAYHOUSE BEDROOM", 2.10),
    ("23298", "SPOTTY BUNTING", 4.95),
    ("22865", "HAND WARMER OWL DESIGN", 2.10),
    ("21915", "RED HARMONICA IN BOX", 1.25),
    ("22952", "60 CAKE CASES VINTAGE CHRISTMAS", 0.55),
]

COUNTRIES = (["United Kingdom"] * 12 + ["Germany", "France", "EIRE", "Netherlands",
             "Spain", "Belgium", "Switzerland", "Australia"])

START = datetime(2009, 12, 1, 8, 0)
END = datetime(2011, 12, 9, 12, 0)


def random_timestamp(rng: random.Random) -> datetime:
    seconds = int((END - START).total_seconds())
    ts = START + timedelta(seconds=rng.randrange(seconds))
    # Shop hours, whole minutes, like the real data
    return ts.replace(hour=rng.randint(7, 19), minute=rng.randint(0, 59), second=0)


def main() -> None:
    rng = random.Random(SEED)
    customers = [(12346 + i * 37, rng.choice(COUNTRIES)) for i in range(120)]
    # A few heavy buyers so RFM scores spread out
    weights = [rng.paretovariate(1.2) for _ in customers]

    rows: list[list] = []
    invoice_no = 489434
    # Invoice numbers increase with time, as in the real data
    for ts in sorted(random_timestamp(rng) for _ in range(650)):
        invoice_no += rng.randint(1, 9)
        customer_id, country = rng.choices(customers, weights=weights)[0]
        for stock, desc, price in rng.sample(PRODUCTS, rng.randint(1, 8)):
            qty = rng.choice([1, 1, 2, 3, 4, 6, 6, 12, 12, 24, 48])
            rows.append([str(invoice_no), stock, desc, qty, ts, price, customer_id, country])

    # Bulk / corporate orders: very large quantities, or high line values
    for _ in range(12):
        invoice_no += 3
        customer_id, country = rng.choice(customers[:15])
        stock, desc, price = rng.choice(PRODUCTS)
        rows.append([str(invoice_no), stock, desc, rng.choice([240, 480, 1200, 2400]),
                     random_timestamp(rng), price, customer_id, country])

    anomalies: list[list] = []
    # Cancelled invoices (negative quantity, invoice prefixed with C)
    for row in rng.sample(rows, 25):
        anomalies.append(["C" + row[0], row[1], row[2], -row[3], row[4], row[5], row[6], row[7]])
    # Missing customer id (guest checkouts)
    for row in rng.sample(rows, 60):
        anomalies.append([str(invoice_no + rng.randint(10, 999)), *row[1:6], "", row[7]])
    # Missing description, zero price (stock adjustments in the real data)
    for row in rng.sample(rows, 15):
        anomalies.append([row[0], row[1], "", row[3], row[4], 0.0, row[6], row[7]])
    # Zero price with description, and a negative quantity that is not a cancellation
    for row in rng.sample(rows, 10):
        anomalies.append([row[0], row[1], row[2], row[3], row[4], 0.0, row[6], row[7]])
    for row in rng.sample(rows, 5):
        anomalies.append([row[0], row[1], row[2], -row[3], row[4], row[5], row[6], row[7]])
    # Exact duplicates
    anomalies.extend(list(row) for row in rng.sample(rows, 40))

    all_rows = rows + anomalies
    all_rows.sort(key=lambda r: (r[4], r[0]))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(HEADER)
        for invoice, stock, desc, qty, ts, price, customer_id, country in all_rows:
            writer.writerow([invoice, stock, desc, qty, ts.strftime("%Y-%m-%d %H:%M:%S"),
                             f"{price:.2f}", customer_id, country])
    print(f"Wrote {len(all_rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
