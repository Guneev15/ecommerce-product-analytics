# Power BI DAX Measures Documentation (Phase 7)

All DAX measures below implement the exact canonical definitions documented in [`docs/kpi_framework.md`](../docs/kpi_framework.md) over the Star Schema tables in `data/processed/powerbi_star_schema/`.

---

## 1. Core Revenue & Order Measures (`_Measures`)

```dax
Total Revenue =
CALCULATE(
    SUM(fact_order_items[net_sales]),
    fact_orders[order_status] = "Completed"
)

Gross Completed Sales =
CALCULATE(
    SUM(fact_order_items[total_sales]),
    fact_orders[order_status] = "Completed"
)

Total Orders =
CALCULATE(
    DISTINCTCOUNT(fact_orders[order_id]),
    fact_orders[order_status] = "Completed"
)

Total Customers =
CALCULATE(
    DISTINCTCOUNT(fact_orders[customer_id]),
    fact_orders[order_status] = "Completed"
)

Total Units Ordered =
CALCULATE(
    SUM(fact_order_items[quantity]),
    fact_orders[order_status] = "Completed"
)

Total Units Returned =
SUM(fact_returns[return_quantity])

Net Units Sold =
[Total Units Ordered] - [Total Units Returned]

Average Order Value =
DIVIDE([Total Revenue], [Total Orders], 0)

Revenue per Customer =
DIVIDE([Total Revenue], [Total Customers], 0)

Average Purchase Frequency =
DIVIDE([Total Orders], [Total Customers], 0)
```

---

## 2. Customer Value, Repeat Purchase & New vs. Returning Measures

```dax
Average CLV (Historical) =
AVERAGEX(
    FILTER(
        VALUES(dim_customers[customer_id]),
        CALCULATE([Total Orders]) >= 1
    ),
    CALCULATE([Total Revenue])
)

Repeat Customers =
CALCULATE(
    DISTINCTCOUNT(dim_customers[customer_id]),
    dim_customers[is_repeat_customer] = 1
)

First-Time Only Customers =
[Total Customers] - [Repeat Customers]

Repeat Purchase Rate =
DIVIDE([Repeat Customers], [Total Customers], 0)

Repeat Customer Revenue =
CALCULATE(
    [Total Revenue],
    dim_customers[is_repeat_customer] = 1
)

Repeat Revenue Share % =
DIVIDE([Repeat Customer Revenue], [Total Revenue], 0)

New Customer Orders =
CALCULATE(
    [Total Orders],
    fact_orders[customer_order_type] = "New Customer"
)

Returning Customer Orders =
CALCULATE(
    [Total Orders],
    fact_orders[customer_order_type] = "Returning Customer"
)

New Customer Revenue =
CALCULATE(
    [Total Revenue],
    fact_orders[customer_order_type] = "New Customer"
)

Returning Customer Revenue =
CALCULATE(
    [Total Revenue],
    fact_orders[customer_order_type] = "Returning Customer"
)

Returning Revenue Share % =
DIVIDE([Returning Customer Revenue], [Total Revenue], 0)
```

---

## 3. Time Intelligence & Growth Measures

```dax
Revenue Prior Month =
CALCULATE(
    [Total Revenue],
    DATEADD(dim_date[date], -1, MONTH)
)

MoM Revenue Growth % =
DIVIDE([Total Revenue] - [Revenue Prior Month], [Revenue Prior Month], BLANK())

Revenue Prior Year =
CALCULATE(
    [Total Revenue],
    SAMEPERIODLASTYEAR(dim_date[date])
)

YoY Revenue Growth % =
DIVIDE([Total Revenue] - [Revenue Prior Year], [Revenue Prior Year], BLANK())
```

---

## 4. Returns & Cancellations Measures

```dax
Return Revenue Lost =
SUM(fact_returns[return_amount])

Return Rate (Unit %) =
DIVIDE([Total Units Returned], [Total Units Ordered], 0)

Cancelled Orders =
CALCULATE(
    DISTINCTCOUNT(fact_orders[order_id]),
    fact_orders[order_status] = "Cancelled"
)

All Orders (Incl Cancelled) =
DISTINCTCOUNT(fact_orders[order_id])

Cancellation Rate % =
DIVIDE([Cancelled Orders], [All Orders (Incl Cancelled)], 0)
```

---

## 5. Cohort Retention & RFM Measures

```dax
Cohort Retention % =
DIVIDE(
    SUM(fact_cohort_retention[active_customers]),
    SUM(fact_cohort_retention[cohort_size]),
    BLANK()
)

Avg Days Between Purchases =
AVERAGE(dim_customers[avg_days_between_orders])

At Risk Revenue =
CALCULATE(
    [Total Revenue],
    dim_customers[rfm_segment] = "At Risk"
)

Champions Revenue Share % =
DIVIDE(
    CALCULATE([Total Revenue], dim_customers[rfm_segment] = "Champions"),
    [Total Revenue],
    0
)
```
