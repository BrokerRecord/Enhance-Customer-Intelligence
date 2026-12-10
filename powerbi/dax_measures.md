# DAX measures for every card

Create them in one table: **Home → Enter data → name it `_Measures` → Load**, then select `_Measures` and click **New measure** for each block below.

## Base measures (used everywhere)

```dax
Revenue = SUM ( fct_sales[line_amount] )
```
```dax
Orders = DISTINCTCOUNT ( fct_sales[invoice_number] )
```
```dax
Customers = DISTINCTCOUNT ( fct_sales[customer_key] )
```
```dax
Average Order Value = DIVIDE ( [Revenue], [Orders] )
```
```dax
Units Sold = SUM ( fct_sales[quantity] )
```

## Page 1 · Vue d'ensemble

| Card | Measure | Format |
|---|---|---|
| Revenue | `[Revenue]` | Currency £, 2 decimals (or "Display units: Millions") |
| Orders | `[Orders]` | Whole number |
| Customers | `[Customers]` | Whole number |
| Avg order value | `[Average Order Value]` | Currency £, 2 decimals |

Multi-row card, domestic vs international:

```dax
UK Revenue % =
DIVIDE (
    CALCULATE ( [Revenue], dim_country[is_domestic] = TRUE () ),
    [Revenue]
)
```
```dax
International Revenue % =
DIVIDE (
    CALCULATE ( [Revenue], dim_country[is_domestic] = FALSE () ),
    [Revenue]
)
```
Format: Percentage, 1 decimal.

## Page 2 · Segmentation RFM

```dax
Champions Customers =
CALCULATE (
    COUNTROWS ( dim_customer ),
    dim_customer[customer_segment] = "Champions"
)
```
```dax
Champions Revenue Share =
DIVIDE (
    CALCULATE ( [Revenue], dim_customer[customer_segment] = "Champions" ),
    CALCULATE ( [Revenue], ALL ( dim_customer[customer_segment] ) )
)
```
```dax
At Risk Customers =
CALCULATE (
    COUNTROWS ( dim_customer ),
    dim_customer[customer_segment] = "At Risk"
)
```
```dax
Avg Recency Days = AVERAGE ( dim_customer[recency_days] )
```
Formats: whole number, percentage 1 decimal, whole number, decimal 0–1 digits.

## Page 3 · Produits

```dax
Products Sold = DISTINCTCOUNT ( fct_sales[product_key] )
```
```dax
Units Sold = SUM ( fct_sales[quantity] )      -- already created above
```
```dax
Avg Unit Price = DIVIDE ( [Revenue], [Units Sold] )
```
(Weighted by quantity. `AVERAGE(fct_sales[unit_price])` would give a cheap item sold once the same weight as a best-seller.)

Revenue per order card: reuse `[Average Order Value]`.

## Page 4 · Géographie

```dax
Countries = DISTINCTCOUNT ( fct_sales[country_key] )
```
```dax
International Revenue % =      -- already created on page 1
DIVIDE ( CALCULATE ( [Revenue], dim_country[is_domestic] = FALSE () ), [Revenue] )
```
```dax
Top Country Outside UK =
VAR Abroad =
    CALCULATETABLE ( VALUES ( dim_country[country] ), dim_country[is_domestic] = FALSE () )
VAR Best =
    TOPN ( 1, Abroad, [Revenue], DESC )
RETURN
    MAXX ( Best, dim_country[country] )
```
```dax
Customers Outside UK =
CALCULATE ( [Customers], dim_country[is_domestic] = FALSE () )
```

## Page 5 · Saisonnalité

```dax
Peak Month =
VAR Best =
    TOPN ( 1, VALUES ( dim_date[month_name] ), [Revenue], DESC )
RETURN
    MAXX ( Best, dim_date[month_name] )
```

Month-over-month growth, then the card for the last *full* month
(the data stops on 9 Dec 2011, so December 2011 is skipped):

```dax
Revenue PM =
CALCULATE ( [Revenue], DATEADD ( dim_date[full_date], -1, MONTH ) )
```
```dax
MoM Growth % = DIVIDE ( [Revenue] - [Revenue PM], [Revenue PM] )
```
```dax
Last Full Month Growth % =
VAR LastSale  = CALCULATE ( MAX ( fct_sales[invoiced_at] ), ALL ( dim_date ) )
VAR MonthEnd  = EOMONTH ( LastSale, -1 )
VAR MonthStart = EOMONTH ( LastSale, -2 ) + 1
RETURN
    CALCULATE (
        [MoM Growth %],
        DATESBETWEEN ( dim_date[full_date], MonthStart, MonthEnd )
    )
```
```dax
Q4 Revenue Share =
DIVIDE (
    CALCULATE ( [Revenue], dim_date[quarter] = 4 ),
    CALCULATE ( [Revenue], ALL ( dim_date[quarter] ) )
)
```
```dax
Busiest Hour =
VAR Best =
    TOPN ( 1, VALUES ( fct_sales[invoice_hour] ), [Orders], DESC )
VAR H = MAXX ( Best, fct_sales[invoice_hour] )
RETURN
    FORMAT ( H, "00" ) & ":00"
```

## Bonus (for the Seasonality line chart)

```dax
Revenue LY =
CALCULATE ( [Revenue], SAMEPERIODLASTYEAR ( dim_date[full_date] ) )
```

## Checks

- `[Revenue]` on a blank page = **£17,374,804.27** (same as `raw.load_audit`).
- `[Champions Customers]` = **1,811**.
- `[Champions Revenue Share]` should be close to **75.7%**. A small gap from
  `mart_segment_kpis[revenue_pct]` is possible, because the mart uses each
  customer's `total_spent` while this measure sums `fct_sales` lines.
- The time measures need `dim_date` marked as date table on `full_date`
  (Table tools → Mark as date table).
