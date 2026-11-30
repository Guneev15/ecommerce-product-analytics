"""
Power BI Project (.pbip) Builder (Phase 7 Completion)
-----------------------------------------------------
Generates a complete Power BI Desktop Project (`powerbi/ecommerce_dashboard.pbip`)
with:
  1. TMDL Semantic Model (`ecommerce_dashboard.SemanticModel/`)
     - 7 Star Schema CSV tables (`dim_date`, `dim_customers`, `dim_products`,
       `fact_orders`, `fact_order_items`, `fact_returns`, `fact_cohort_retention`)
     - `_Measures` table with all 27 canonical DAX measures
     - Star Schema 1:* relationships & date-table marking
  2. PBIR-Legacy Report (`ecommerce_dashboard.Report/`)
     - Custom `novacart_theme.json` registered in StaticResources
     - 5 16:9 pages (1280x720) with slicers, KPI cards, charts, matrix & tables
"""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PBI_DIR = PROJECT_ROOT / "powerbi"
STAR_DIR = PBI_DIR.parent / "data" / "processed" / "powerbi_star_schema"

PBIP_FILE = PBI_DIR / "ecommerce_dashboard.pbip"
SM_DIR = PBI_DIR / "ecommerce_dashboard.SemanticModel"
RPT_DIR = PBI_DIR / "ecommerce_dashboard.Report"


def det_uuid(seed_str: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"novacart.ecommerce.{seed_str}"))


def build_table_tmdl(
    table_name: str,
    csv_filename: str,
    columns: list[tuple[str, str, str | None]],
    is_date_table: bool = False,
) -> str:
    """
    Build a TMDL table file with typed columns and an M Csv.Document partition.
    columns item: (col_name, tmdl_type, format_or_extra)
      tmdl_type in {'string', 'int64', 'double', 'dateTime'}
    """
    m_type_map = {
        "string": "type text",
        "int64": "Int64.Type",
        "double": "type number",
        "dateTime": "type date",
    }
    csv_path = str((STAR_DIR / csv_filename).resolve()).replace("\\", "\\\\")
    # Build M TransformColumnTypes list
    m_cols = ", ".join(f'{{"{c}", {m_type_map[t]}}}' for c, t, _ in columns)

    lines = [f"table {table_name}"]
    if is_date_table:
        lines.append("\tdataCategory: Time")
    lines.append(f"\tlineageTag: {det_uuid('tbl.' + table_name)}")
    lines.append("")

    for col_name, col_type, extra in columns:
        lines.append(f"\tcolumn {col_name}")
        lines.append(f"\t\tdataType: {col_type}")
        if is_date_table and col_name == "date":
            lines.append("\t\tisKey")
            lines.append("\t\tformatString: Short Date")
        elif col_type == "dateTime":
            lines.append("\t\tformatString: Short Date")
        elif col_type == "int64":
            lines.append("\t\tformatString: 0")
            lines.append("\t\tsummarizeBy: none" if col_name.endswith(("_num", "_year", "year")) else "\t\tsummarizeBy: sum")
        elif col_type == "double":
            if "pct" in col_name or "discount" in col_name:
                lines.append("\t\tformatString: 0.00")
            else:
                lines.append("\t\tformatString: #,0.00")
            lines.append("\t\tsummarizeBy: sum")
        else:
            lines.append("\t\tsummarizeBy: none")

        if extra:
            for ex_line in extra.split(";"):
                lines.append(f"\t\t{ex_line.strip()}")

        lines.append(f"\t\tlineageTag: {det_uuid(f'col.{table_name}.{col_name}')}")
        lines.append(f"\t\tsourceColumn: {col_name}")
        lines.append("")

    lines.append(f"\tpartition {table_name} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    lines.append("\t\t\tlet")
    lines.append(
        f'\t\t\t\tSource = Csv.Document(File.Contents("{csv_path}"), '
        f'[Delimiter=",", Columns={len(columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),'
    )
    lines.append('\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),')
    lines.append(f'\t\t\t\t#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{m_cols}}})')
    lines.append("\t\t\tin")
    lines.append('\t\t\t\t#"Changed Type"')
    lines.append("")
    return "\n".join(lines)


def build_measures_tmdl() -> str:
    measures = [
        ("Total Revenue", "CALCULATE(SUM(fact_order_items[net_sales]), fact_orders[order_status] = \"Completed\")", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Gross Completed Sales", "CALCULATE(SUM(fact_order_items[total_sales]), fact_orders[order_status] = \"Completed\")", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Total Orders", "CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = \"Completed\")", "#,0"),
        ("Total Customers", "CALCULATE(DISTINCTCOUNT(fact_orders[customer_id]), fact_orders[order_status] = \"Completed\")", "#,0"),
        ("Total Units Ordered", "CALCULATE(SUM(fact_order_items[quantity]), fact_orders[order_status] = \"Completed\")", "#,0"),
        ("Total Units Returned", "SUM(fact_returns[return_quantity])", "#,0"),
        ("Net Units Sold", "[Total Units Ordered] - [Total Units Returned]", "#,0"),
        ("Average Order Value", "DIVIDE([Total Revenue], [Total Orders], 0)", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Revenue per Customer", "DIVIDE([Total Revenue], [Total Customers], 0)", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Average Purchase Frequency", "DIVIDE([Total Orders], [Total Customers], 0)", "0.00"),
        ("Average CLV (Historical)", "AVERAGEX(FILTER(VALUES(dim_customers[customer_id]), CALCULATE([Total Orders]) >= 1), CALCULATE([Total Revenue]))", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Repeat Customers", "CALCULATE(DISTINCTCOUNT(dim_customers[customer_id]), dim_customers[is_repeat_customer] = 1, FILTER(VALUES(dim_customers[customer_id]), CALCULATE([Total Orders]) >= 1))", "#,0"),
        ("First-Time Only Customers", "[Total Customers] - [Repeat Customers]", "#,0"),
        ("Repeat Purchase Rate", "DIVIDE([Repeat Customers], [Total Customers], 0)", "0.00%"),
        ("Repeat Customer Revenue", "CALCULATE([Total Revenue], dim_customers[is_repeat_customer] = 1)", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Repeat Revenue Share %", "DIVIDE([Repeat Customer Revenue], [Total Revenue], 0)", "0.00%"),
        ("New Customer Orders", "CALCULATE([Total Orders], fact_orders[customer_order_type] = \"New Customer\")", "#,0"),
        ("Returning Customer Orders", "CALCULATE([Total Orders], fact_orders[customer_order_type] = \"Returning Customer\")", "#,0"),
        ("New Customer Revenue", "CALCULATE([Total Revenue], fact_orders[customer_order_type] = \"New Customer\")", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Returning Customer Revenue", "CALCULATE([Total Revenue], fact_orders[customer_order_type] = \"Returning Customer\")", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Returning Revenue Share %", "DIVIDE([Returning Customer Revenue], [Total Revenue], 0)", "0.00%"),
        ("Revenue Prior Month", "CALCULATE([Total Revenue], DATEADD(dim_date[date], -1, MONTH))", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("MoM Revenue Growth %", "DIVIDE([Total Revenue] - [Revenue Prior Month], [Revenue Prior Month], BLANK())", "0.00%"),
        ("Revenue Prior Year", "CALCULATE([Total Revenue], SAMEPERIODLASTYEAR(dim_date[date]))", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("YoY Revenue Growth %", "DIVIDE([Total Revenue] - [Revenue Prior Year], [Revenue Prior Year], BLANK())", "0.00%"),
        ("Return Revenue Lost", "SUM(fact_returns[return_amount])", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Return Rate (Unit %)", "DIVIDE([Total Units Returned], [Total Units Ordered], 0)", "0.00%"),
        ("Cancelled Orders", "CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = \"Cancelled\")", "#,0"),
        ("All Orders (Incl Cancelled)", "DISTINCTCOUNT(fact_orders[order_id])", "#,0"),
        ("Cancellation Rate %", "DIVIDE([Cancelled Orders], [All Orders (Incl Cancelled)], 0)", "0.00%"),
        ("Cohort Retention %", "DIVIDE(SUM(fact_cohort_retention[active_customers]), SUM(fact_cohort_retention[cohort_size]), BLANK())", "0.00%"),
        ("Avg Days Between Purchases", "AVERAGE(dim_customers[avg_days_between_orders])", "0.0"),
        ("At Risk Revenue", "CALCULATE([Total Revenue], dim_customers[rfm_segment] = \"At Risk\")", "\\$#,0.00;(\\$#,0.00);\\$0.00"),
        ("Champions Revenue Share %", "DIVIDE(CALCULATE([Total Revenue], dim_customers[rfm_segment] = \"Champions\"), [Total Revenue], 0)", "0.00%"),
    ]

    lines = [
        "table _Measures",
        f"\tlineageTag: {det_uuid('tbl._Measures')}",
        "",
    ]
    for name, expr, fmt in measures:
        lines.append(f"\tmeasure '{name}' = {expr}")
        lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tlineageTag: {det_uuid('msr.' + name)}")
        lines.append("")

    lines.extend([
        "\tcolumn Value",
        "\t\tdataType: int64",
        "\t\tisHidden",
        "\t\tsummarizeBy: none",
        f"\t\tlineageTag: {det_uuid('col._Measures.Value')}",
        "\t\tsourceColumn: [Value]",
        "",
        "\tpartition _Measures = calculated",
        "\t\tmode: import",
        "\t\tsource = { 0 }",
        "",
    ])
    return "\n".join(lines)


def build_semantic_model() -> None:
    if SM_DIR.exists():
        shutil.rmtree(SM_DIR)
    def_dir = SM_DIR / "definition"
    tbl_dir = def_dir / "tables"
    cult_dir = def_dir / "cultures"
    tbl_dir.mkdir(parents=True, exist_ok=True)
    cult_dir.mkdir(parents=True, exist_ok=True)

    (SM_DIR / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": "ecommerce_dashboard"},
        "config": {"version": "2.0", "logicalId": det_uuid("platform.sm")},
    }, indent=2), encoding="utf-8")

    (SM_DIR / "definition.pbism").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {"qnaEnabled": True},
    }, indent=2), encoding="utf-8")

    (def_dir / "database.tmdl").write_text(
        "database\n\tcompatibilityLevel: 1567\n",
        encoding="utf-8",
    )

    table_names = [
        "dim_date", "dim_customers", "dim_products",
        "fact_orders", "fact_order_items", "fact_returns",
        "fact_cohort_retention", "_Measures",
    ]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
    ] + [f"ref table {t}" for t in table_names] + ["", "ref cultureInfo en-US", ""]
    (def_dir / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")

    (cult_dir / "en-US.tmdl").write_text("cultureInfo en-US\n", encoding="utf-8")

    rels = [
        ("dim_date_orders", "fact_orders", "order_date", "dim_date", "date"),
        ("dim_customers_orders", "fact_orders", "customer_id", "dim_customers", "customer_id"),
        ("fact_orders_items", "fact_order_items", "order_id", "fact_orders", "order_id"),
        ("dim_products_items", "fact_order_items", "product_id", "dim_products", "product_id"),
        ("fact_items_returns", "fact_returns", "order_item_id", "fact_order_items", "order_item_id"),
    ]
    rel_lines = []
    for rname, ft, fc, tt, tc in rels:
        rel_lines.extend([
            f"relationship {det_uuid('rel.' + rname)}",
            f"\tfromColumn: {ft}.{fc}",
            f"\ttoColumn: {tt}.{tc}",
            "",
        ])
    (def_dir / "relationships.tmdl").write_text("\n".join(rel_lines), encoding="utf-8")

    # Individual Table TMDLs
    (tbl_dir / "dim_date.tmdl").write_text(build_table_tmdl(
        "dim_date", "dim_date.csv",
        [
            ("date_key", "string", None),
            ("date", "dateTime", None),
            ("year", "int64", None),
            ("quarter_num", "int64", None),
            ("year_quarter", "string", None),
            ("month_num", "int64", None),
            ("month_name", "string", "sortByColumn: month_num"),
            ("month_full_name", "string", "sortByColumn: month_num"),
            ("year_month", "string", None),
            ("week_of_year", "int64", None),
            ("day_of_week_num", "int64", None),
            ("day_of_week_name", "string", "sortByColumn: day_of_week_num"),
            ("is_weekend", "int64", None),
        ],
        is_date_table=True,
    ), encoding="utf-8")

    (tbl_dir / "dim_customers.tmdl").write_text(build_table_tmdl(
        "dim_customers", "dim_customers.csv",
        [
            ("customer_id", "string", None),
            ("customer_name", "string", None),
            ("location", "string", None),
            ("registration_date", "dateTime", None),
            ("customer_segment", "string", None),
            ("first_purchase_date", "dateTime", None),
            ("last_purchase_date", "dateTime", None),
            ("recency_days", "int64", None),
            ("frequency", "int64", None),
            ("monetary", "double", None),
            ("r_score", "int64", None),
            ("f_score", "int64", None),
            ("m_score", "int64", None),
            ("rfm_cell", "string", None),
            ("rfm_segment", "string", None),
            ("avg_days_between_orders", "double", None),
            ("is_repeat_customer", "int64", None),
            ("cohort_month", "string", None),
        ],
    ), encoding="utf-8")

    (tbl_dir / "dim_products.tmdl").write_text(build_table_tmdl(
        "dim_products", "dim_products.csv",
        [
            ("product_id", "string", None),
            ("product_name", "string", None),
            ("category", "string", None),
            ("subcategory", "string", None),
            ("brand", "string", None),
            ("unit_price", "double", None),
        ],
    ), encoding="utf-8")

    (tbl_dir / "fact_orders.tmdl").write_text(build_table_tmdl(
        "fact_orders", "fact_orders.csv",
        [
            ("order_id", "string", None),
            ("customer_id", "string", None),
            ("order_date", "dateTime", None),
            ("order_status", "string", None),
            ("payment_method", "string", None),
            ("shipping_cost", "double", None),
            ("shipping_date", "dateTime", None),
            ("delivery_status", "string", None),
            ("customer_order_type", "string", None),
        ],
    ), encoding="utf-8")

    (tbl_dir / "fact_order_items.tmdl").write_text(build_table_tmdl(
        "fact_order_items", "fact_order_items.csv",
        [
            ("order_item_id", "string", None),
            ("order_id", "string", None),
            ("product_id", "string", None),
            ("quantity", "int64", None),
            ("unit_price", "double", None),
            ("discount", "double", None),
            ("total_sales", "double", None),
            ("net_sales", "double", None),
            ("order_date", "dateTime", None),
            ("customer_id", "string", None),
            ("order_status", "string", None),
        ],
    ), encoding="utf-8")

    (tbl_dir / "fact_returns.tmdl").write_text(build_table_tmdl(
        "fact_returns", "fact_returns.csv",
        [
            ("return_id", "string", None),
            ("order_id", "string", None),
            ("order_item_id", "string", None),
            ("product_id", "string", None),
            ("return_quantity", "int64", None),
            ("return_amount", "double", None),
            ("return_status", "string", None),
            ("return_date", "dateTime", None),
            ("return_reason", "string", None),
        ],
    ), encoding="utf-8")

    (tbl_dir / "fact_cohort_retention.tmdl").write_text(build_table_tmdl(
        "fact_cohort_retention", "fact_cohort_retention.csv",
        [
            ("cohort_month", "string", None),
            ("cohort_size", "int64", None),
            ("max_observable_months", "int64", None),
            ("month_number", "int64", None),
            ("active_customers", "int64", None),
            ("retention_rate_pct", "double", None),
        ],
    ), encoding="utf-8")

    (tbl_dir / "_Measures.tmdl").write_text(build_measures_tmdl(), encoding="utf-8")


# --- Report Builder Helpers (PBIR-Legacy report.json) ---

def col_ref(table: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def msr_ref(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def make_vc(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    visual_type: str,
    title: str,
    projections: dict,
    entities: list[str],
    selects: list[dict],
    order_by: list[dict] | None = None,
    objects: dict | None = None,
    filters: list[dict] | None = None,
) -> dict:
    from_list = [{"Name": e[:3] + str(idx), "Entity": e, "Type": 0} for idx, e in enumerate(entities)]
    alias_map = {e: e[:3] + str(idx) for idx, e in enumerate(entities)}

    def bind_source(node):
        if isinstance(node, dict):
            if "SourceRef" in node and "Entity" in node["SourceRef"]:
                ent = node["SourceRef"]["Entity"]
                return {"SourceRef": {"Source": alias_map[ent]}}
            return {k: bind_source(v) for k, v in node.items()}
        if isinstance(node, list):
            return [bind_source(v) for v in node]
        return node

    proto = {
        "Version": 2,
        "From": from_list,
        "Select": bind_source(selects),
    }
    if order_by:
        proto["OrderBy"] = bind_source(order_by)

    vc_objects = dict(objects or {})
    if title and visual_type != "textbox":
        vc_objects["title"] = [{
            "properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
            }
        }]

    single_visual = {
        "visualType": visual_type,
        "projections": projections,
        "prototypeQuery": proto,
        "drillFilterOtherVisuals": True,
        "objects": vc_objects if visual_type != "slicer" else vc_objects,
        "vcObjects": {
            "title": [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                }
            }]
        } if title else {},
    }

    cfg = {
        "name": det_uuid("vc." + name),
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": single_visual,
    }
    vc = {
        "config": json.dumps(cfg),
        "filters": json.dumps(filters or []),
        "height": h,
        "width": w,
        "x": x,
        "y": y,
        "z": z,
    }
    return vc


def make_textbox(name: str, x: float, y: float, w: float, h: float, z: int, heading: str, sub: str = "") -> dict:
    paragraphs = [{
        "textRuns": [{"value": heading, "textStyle": {"fontWeight": "bold", "fontSize": "14pt", "color": "#FFFFFF"}}]
    }]
    if sub:
        paragraphs.append({
            "textRuns": [{"value": sub, "textStyle": {"fontSize": "9pt", "color": "#CBD5E1"}}]
        })
    cfg = {
        "name": det_uuid("tb." + name),
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [{"properties": {"paragraphs": paragraphs}}]
            },
            "vcObjects": {
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#14213D'"}}}}}, "transparency": {"expr": {"Literal": {"Value": "0D"}}}}}]
            },
        },
    }
    return {"config": json.dumps(cfg), "filters": "[]", "height": h, "width": w, "x": x, "y": y, "z": z}


def kpi_card(name: str, x: float, y: float, w: float, h: float, z: int, measure_name: str, title: str) -> dict:
    qref = f"_Measures.{measure_name}"
    return make_vc(
        name, x, y, w, h, z, "card", title,
        projections={"Values": [{"queryRef": qref}]},
        entities=["_Measures"],
        selects=[{**msr_ref(measure_name), "Name": qref}],
        objects={
            "labels": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "24D"}}}}}],
            "categoryLabels": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
        },
    )


def slicer_vc(name: str, x: float, y: float, w: float, h: float, z: int, table: str, col: str, title: str, mode: str = "Dropdown") -> dict:
    qref = f"{table}.{col}"
    return make_vc(
        name, x, y, w, h, z, "slicer", title,
        projections={"Values": [{"queryRef": qref, "active": True}]},
        entities=[table],
        selects=[{**col_ref(table, col), "Name": qref}],
        objects={"data": [{"properties": {"mode": {"expr": {"Literal": {"Value": f"'{mode}'"}}}}}]},
    )


def xy_chart(
    name: str, x: float, y: float, w: float, h: float, z: int,
    vtype: str, title: str,
    cat_tbl: str, cat_col: str,
    y_measures: list[str],
    top_n: int | None = None,
    sort_desc_first: bool = True,
) -> dict:
    cat_qref = f"{cat_tbl}.{cat_col}"
    entities = [cat_tbl, "_Measures"]
    selects = [{**col_ref(cat_tbl, cat_col), "Name": cat_qref}]
    y_proj = []
    for m in y_measures:
        mq = f"_Measures.{m}"
        selects.append({**msr_ref(m), "Name": mq})
        y_proj.append({"queryRef": mq})

    order_expr = msr_ref(y_measures[0]) if sort_desc_first else col_ref(cat_tbl, cat_col)
    order_dir = 2 if sort_desc_first else 1

    filters = []
    if top_n:
        filters.append({
            "name": det_uuid("flt." + name),
            "expression": col_ref(cat_tbl, cat_col),
            "type": "TopN",
            "filter": {
                "Version": 2,
                "From": [
                    {"Name": "t", "Entity": cat_tbl, "Type": 0},
                    {"Name": "m", "Entity": "_Measures", "Type": 0},
                ],
                "Where": [{
                    "Condition": {
                        "Top": {
                            "Count": top_n,
                            "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": y_measures[0]}}}],
                            "Expression": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": cat_col}},
                        }
                    }
                }],
            },
        })

    return make_vc(
        name, x, y, w, h, z, vtype, title,
        projections={"Category": [{"queryRef": cat_qref, "active": True}], "Y": y_proj},
        entities=entities,
        selects=selects,
        order_by=[{"Direction": order_dir, "Expression": order_expr}],
        filters=filters,
    )


def build_report() -> None:
    if RPT_DIR.exists():
        shutil.rmtree(RPT_DIR)
    reg_dir = RPT_DIR / "StaticResources" / "RegisteredResources"
    reg_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PBI_DIR / "novacart_theme.json", reg_dir / "novacart_theme.json")

    (RPT_DIR / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": "ecommerce_dashboard"},
        "config": {"version": "2.0", "logicalId": det_uuid("platform.rpt")},
    }, indent=2), encoding="utf-8")

    (RPT_DIR / "definition.pbir").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
        "version": "1.0",
        "datasetReference": {"byPath": {"path": "../ecommerce_dashboard.SemanticModel"}, "byConnection": None},
    }, indent=2), encoding="utf-8")

    # PAGE 1: Executive Overview (1280 x 720)
    p1_vcs = [
        make_textbox("p1_hdr", 16, 12, 740, 56, 1, "NOVACART RETAIL  |  EXECUTIVE OVERVIEW", "Topline Revenue, Order Volume, Category Mix & New vs. Returning Dynamics (2024–2025)"),
        slicer_vc("p1_s_yr", 772, 12, 150, 56, 2, "dim_date", "year", "Year"),
        slicer_vc("p1_s_cat", 932, 12, 170, 56, 3, "dim_products", "category", "Category"),
        slicer_vc("p1_s_seg", 1112, 12, 152, 56, 4, "dim_customers", "customer_segment", "Segment"),

        kpi_card("p1_k1", 16, 78, 200, 96, 5, "Total Revenue", "Total Net Revenue"),
        kpi_card("p1_k2", 226, 78, 200, 96, 6, "Total Orders", "Qualifying Orders"),
        kpi_card("p1_k3", 436, 78, 200, 96, 7, "Total Customers", "Active Customers"),
        kpi_card("p1_k4", 646, 78, 200, 96, 8, "Average Order Value", "Average Order Value"),
        kpi_card("p1_k5", 856, 78, 200, 96, 9, "Repeat Purchase Rate", "Repeat Purchase Rate"),
        kpi_card("p1_k6", 1066, 78, 198, 96, 10, "Average CLV (Historical)", "Avg Historical CLV"),

        xy_chart("p1_c1", 16, 184, 410, 256, 11, "lineChart", "Monthly Net Revenue Trend", "dim_date", "year_month", ["Total Revenue"], sort_desc_first=False),
        xy_chart("p1_c2", 436, 184, 410, 256, 12, "clusteredColumnChart", "Monthly Qualifying Orders", "dim_date", "year_month", ["Total Orders"], sort_desc_first=False),
        xy_chart("p1_c3", 856, 184, 408, 256, 13, "donutChart", "Revenue Share by Category", "dim_products", "category", ["Total Revenue"]),

        xy_chart("p1_c4", 16, 450, 410, 256, 14, "clusteredBarChart", "Net Revenue by Category", "dim_products", "category", ["Total Revenue"]),
        xy_chart("p1_c5", 436, 450, 410, 256, 15, "columnChart", "New vs. Returning Customer Revenue", "dim_date", "year_month", ["Returning Customer Revenue", "New Customer Revenue"], sort_desc_first=False),
        xy_chart("p1_c6", 856, 450, 408, 256, 16, "clusteredBarChart", "Top 10 Products by Net Revenue", "dim_products", "product_name", ["Total Revenue"], top_n=10),
    ]

    # PAGE 2: Customer Intelligence
    p2_vcs = [
        make_textbox("p2_hdr", 16, 12, 900, 56, 1, "NOVACART RETAIL  |  CUSTOMER INTELLIGENCE", "Customer Lifetime Value Concentration, Order Frequency & Segment Economics"),
        slicer_vc("p2_s_seg", 928, 12, 165, 56, 2, "dim_customers", "customer_segment", "Account Segment"),
        slicer_vc("p2_s_rfm", 1102, 12, 162, 56, 3, "dim_customers", "rfm_segment", "RFM Segment"),

        kpi_card("p2_k1", 16, 78, 240, 96, 4, "Total Customers", "Active Customers"),
        kpi_card("p2_k2", 268, 78, 240, 96, 5, "Average CLV (Historical)", "Avg Historical CLV"),
        kpi_card("p2_k3", 520, 78, 240, 96, 6, "Repeat Purchase Rate", "Repeat Purchase Rate"),
        kpi_card("p2_k4", 772, 78, 240, 96, 7, "Average Purchase Frequency", "Avg Orders / Customer"),
        kpi_card("p2_k5", 1024, 78, 240, 96, 8, "Repeat Revenue Share %", "Repeat Rev Share %"),

        xy_chart("p2_c1", 16, 184, 410, 256, 9, "clusteredColumnChart", "Net Revenue by Account Segment", "dim_customers", "customer_segment", ["Total Revenue"]),
        xy_chart("p2_c2", 436, 184, 410, 256, 10, "clusteredBarChart", "Average CLV by Account Segment", "dim_customers", "customer_segment", ["Average CLV (Historical)"]),
        xy_chart("p2_c3", 856, 184, 408, 256, 11, "donutChart", "Repeat vs. One-Time Customer Revenue", "dim_customers", "is_repeat_customer", ["Total Revenue"]),

        xy_chart("p2_c4", 16, 450, 610, 256, 12, "clusteredBarChart", "Top 10 Customers by Historical CLV", "dim_customers", "customer_name", ["Total Revenue"], top_n=10),
        xy_chart("p2_c5", 638, 450, 626, 256, 13, "clusteredColumnChart", "Active Customers & Orders by Location", "dim_customers", "location", ["Total Customers", "Total Orders"]),
    ]

    # PAGE 3: Retention & Cohort Analysis
    cohort_matrix = make_vc(
        "p3_mtx", 16, 184, 740, 522, 6, "pivotTable", "Monthly Cohort Retention Heatmap (%)",
        projections={
            "Rows": [{"queryRef": "fact_cohort_retention.cohort_month", "active": True}],
            "Columns": [{"queryRef": "fact_cohort_retention.month_number", "active": True}],
            "Values": [{"queryRef": "_Measures.Cohort Retention %"}],
        },
        entities=["fact_cohort_retention", "_Measures"],
        selects=[
            {**col_ref("fact_cohort_retention", "cohort_month"), "Name": "fact_cohort_retention.cohort_month"},
            {**col_ref("fact_cohort_retention", "month_number"), "Name": "fact_cohort_retention.month_number"},
            {**msr_ref("Cohort Retention %"), "Name": "_Measures.Cohort Retention %"},
        ],
        order_by=[{"Direction": 1, "Expression": col_ref("fact_cohort_retention", "cohort_month")}],
    )
    p3_vcs = [
        make_textbox("p3_hdr", 16, 12, 1076, 56, 1, "NOVACART RETAIL  |  RETENTION & COHORT ANALYSIS", "Monthly Cohort Retention Matrix, Returning Revenue Share & Reorder Intervals"),
        slicer_vc("p3_s_yr", 1104, 12, 160, 56, 2, "dim_date", "year", "Year"),

        kpi_card("p3_k1", 16, 78, 300, 96, 3, "Repeat Purchase Rate", "Repeat Purchase Rate"),
        kpi_card("p3_k2", 328, 78, 300, 96, 4, "Returning Revenue Share %", "Returning Rev Share %"),
        kpi_card("p3_k3", 640, 78, 300, 96, 5, "Returning Customer Revenue", "Returning Customer Revenue"),
        kpi_card("p3_k4", 952, 78, 312, 96, 6, "Avg Days Between Purchases", "Avg Days Between Orders"),

        cohort_matrix,
        xy_chart("p3_c1", 768, 184, 496, 256, 7, "lineChart", "Returning Revenue Share % by Month", "dim_date", "year_month", ["Returning Revenue Share %"], sort_desc_first=False),
        xy_chart("p3_c2", 768, 450, 496, 256, 8, "clusteredBarChart", "Avg Days Between Orders by Segment", "dim_customers", "customer_segment", ["Avg Days Between Purchases"]),
    ]

    # PAGE 4: Product & Category Performance
    cat_table = make_vc(
        "p4_tbl", 16, 184, 620, 256, 7, "tableEx", "Category Revenue, AOV & Return Scorecard",
        projections={"Values": [
            {"queryRef": "dim_products.category"},
            {"queryRef": "_Measures.Total Revenue"},
            {"queryRef": "_Measures.Total Orders"},
            {"queryRef": "_Measures.Average Order Value"},
            {"queryRef": "_Measures.Return Rate (Unit %)"},
            {"queryRef": "_Measures.Return Revenue Lost"},
        ]},
        entities=["dim_products", "_Measures"],
        selects=[
            {**col_ref("dim_products", "category"), "Name": "dim_products.category"},
            {**msr_ref("Total Revenue"), "Name": "_Measures.Total Revenue"},
            {**msr_ref("Total Orders"), "Name": "_Measures.Total Orders"},
            {**msr_ref("Average Order Value"), "Name": "_Measures.Average Order Value"},
            {**msr_ref("Return Rate (Unit %)"), "Name": "_Measures.Return Rate (Unit %)"},
            {**msr_ref("Return Revenue Lost"), "Name": "_Measures.Return Revenue Lost"},
        ],
        order_by=[{"Direction": 2, "Expression": msr_ref("Total Revenue")}],
    )
    p4_vcs = [
        make_textbox("p4_hdr", 16, 12, 900, 56, 1, "NOVACART RETAIL  |  PRODUCT & CATEGORY PERFORMANCE", "Category Revenue Mix, Subcategory Leaders, Top SKUs & Return Rate Leakage"),
        slicer_vc("p4_s_cat", 928, 12, 165, 56, 2, "dim_products", "category", "Category"),
        slicer_vc("p4_s_yr", 1102, 12, 162, 56, 3, "dim_date", "year", "Year"),

        kpi_card("p4_k1", 16, 78, 240, 96, 4, "Gross Completed Sales", "Gross Completed Sales"),
        kpi_card("p4_k2", 268, 78, 240, 96, 5, "Net Units Sold", "Net Units Sold"),
        kpi_card("p4_k3", 520, 78, 240, 96, 6, "Return Rate (Unit %)", "Unit Return Rate %"),
        kpi_card("p4_k4", 772, 78, 240, 96, 7, "Return Revenue Lost", "Return Revenue Lost"),
        kpi_card("p4_k5", 1024, 78, 240, 96, 8, "Cancellation Rate %", "Order Cancellation Rate %"),

        cat_table,
        xy_chart("p4_c1", 648, 184, 616, 256, 9, "clusteredBarChart", "Top 10 Subcategories by Net Revenue", "dim_products", "subcategory", ["Total Revenue"], top_n=10),
        xy_chart("p4_c2", 16, 450, 410, 256, 10, "clusteredBarChart", "Top 10 Products by Net Revenue", "dim_products", "product_name", ["Total Revenue"], top_n=10),
        xy_chart("p4_c3", 436, 450, 410, 256, 11, "clusteredBarChart", "Top 10 Products by Net Units Sold", "dim_products", "product_name", ["Net Units Sold"], top_n=10),
        xy_chart("p4_c4", 856, 450, 408, 256, 12, "clusteredBarChart", "Unit Return Rate % by Category", "dim_products", "category", ["Return Rate (Unit %)"]),
    ]

    # PAGE 5: Customer Segmentation & RFM
    rfm_table = make_vc(
        "p5_tbl", 648, 184, 616, 256, 7, "tableEx", "RFM Segment Scorecard",
        projections={"Values": [
            {"queryRef": "dim_customers.rfm_segment"},
            {"queryRef": "_Measures.Total Customers"},
            {"queryRef": "_Measures.Total Revenue"},
            {"queryRef": "_Measures.Average CLV (Historical)"},
            {"queryRef": "_Measures.Average Purchase Frequency"},
        ]},
        entities=["dim_customers", "_Measures"],
        selects=[
            {**col_ref("dim_customers", "rfm_segment"), "Name": "dim_customers.rfm_segment"},
            {**msr_ref("Total Customers"), "Name": "_Measures.Total Customers"},
            {**msr_ref("Total Revenue"), "Name": "_Measures.Total Revenue"},
            {**msr_ref("Average CLV (Historical)"), "Name": "_Measures.Average CLV (Historical)"},
            {**msr_ref("Average Purchase Frequency"), "Name": "_Measures.Average Purchase Frequency"},
        ],
        order_by=[{"Direction": 2, "Expression": msr_ref("Total Revenue")}],
    )
    at_risk_table = make_vc(
        "p5_risk_tbl", 648, 450, 616, 256, 8, "tableEx", "Top 25 High-Value Win-Back Targets",
        projections={"Values": [
            {"queryRef": "dim_customers.customer_name"},
            {"queryRef": "dim_customers.rfm_segment"},
            {"queryRef": "dim_customers.customer_segment"},
            {"queryRef": "_Measures.Total Orders"},
            {"queryRef": "_Measures.Total Revenue"},
        ]},
        entities=["dim_customers", "_Measures"],
        selects=[
            {**col_ref("dim_customers", "customer_name"), "Name": "dim_customers.customer_name"},
            {**col_ref("dim_customers", "rfm_segment"), "Name": "dim_customers.rfm_segment"},
            {**col_ref("dim_customers", "customer_segment"), "Name": "dim_customers.customer_segment"},
            {**msr_ref("Total Orders"), "Name": "_Measures.Total Orders"},
            {**msr_ref("Total Revenue"), "Name": "_Measures.Total Revenue"},
        ],
        order_by=[{"Direction": 2, "Expression": msr_ref("Total Revenue")}],
        filters=[{
            "name": det_uuid("flt.p5_risk"),
            "expression": col_ref("dim_customers", "customer_name"),
            "type": "TopN",
            "filter": {
                "Version": 2,
                "From": [
                    {"Name": "t", "Entity": "dim_customers", "Type": 0},
                    {"Name": "m", "Entity": "_Measures", "Type": 0},
                ],
                "Where": [{"Condition": {"Top": {
                    "Count": 25,
                    "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": "Total Revenue"}}}],
                    "Expression": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": "customer_name"}},
                }}}],
            },
        }],
    )
    p5_vcs = [
        make_textbox("p5_hdr", 16, 12, 900, 56, 1, "NOVACART RETAIL  |  CUSTOMER SEGMENTATION & RFM", "Behavioral Quintile Segmentation, Churn Risk Exposure & Priority Win-Back List"),
        slicer_vc("p5_s_rfm", 928, 12, 165, 56, 2, "dim_customers", "rfm_segment", "RFM Segment"),
        slicer_vc("p5_s_seg", 1102, 12, 162, 56, 3, "dim_customers", "customer_segment", "Account Tier"),

        kpi_card("p5_k1", 16, 78, 300, 96, 4, "At Risk Revenue", "At Risk Segment Revenue"),
        kpi_card("p5_k2", 328, 78, 300, 96, 5, "Champions Revenue Share %", "Champions Revenue Share %"),
        kpi_card("p5_k3", 640, 78, 300, 96, 6, "Total Customers", "Filtered Customers"),
        kpi_card("p5_k4", 952, 78, 312, 96, 7, "Average CLV (Historical)", "Filtered Avg CLV"),

        xy_chart("p5_c1", 16, 184, 620, 256, 8, "clusteredBarChart", "Net Revenue by RFM Segment", "dim_customers", "rfm_segment", ["Total Revenue"]),
        rfm_table,
        xy_chart("p5_c2", 16, 450, 620, 256, 9, "clusteredColumnChart", "Customer Count by RFM Segment", "dim_customers", "rfm_segment", ["Total Customers"]),
        at_risk_table,
    ]

    sections = [
        {"id": 0, "name": "ReportSection01", "displayName": "Executive Overview", "ordinal": 0, "width": 1280, "height": 720, "displayOption": 1, "filters": "[]", "config": "{}", "visualContainers": p1_vcs},
        {"id": 1, "name": "ReportSection02", "displayName": "Customer Intelligence", "ordinal": 1, "width": 1280, "height": 720, "displayOption": 1, "filters": "[]", "config": "{}", "visualContainers": p2_vcs},
        {"id": 2, "name": "ReportSection03", "displayName": "Retention & Cohorts", "ordinal": 2, "width": 1280, "height": 720, "displayOption": 1, "filters": "[]", "config": "{}", "visualContainers": p3_vcs},
        {"id": 3, "name": "ReportSection04", "displayName": "Product & Category", "ordinal": 3, "width": 1280, "height": 720, "displayOption": 1, "filters": "[]", "config": "{}", "visualContainers": p4_vcs},
        {"id": 4, "name": "ReportSection05", "displayName": "RFM Segmentation", "ordinal": 4, "width": 1280, "height": 720, "displayOption": 1, "filters": "[]", "config": "{}", "visualContainers": p5_vcs},
    ]

    report_json = {
        "config": json.dumps({
            "version": "5.59",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "version": "5.59", "type": 2},
                "customTheme": {"name": "novacart_theme.json", "version": "5.59", "type": 1},
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "settings": {"useNewFilterPaneExperience": True, "allowChangeFilterTypes": True},
        }),
        "layoutOptimization": 0,
        "resourcePackages": [
            {
                "resourcePackage": {
                    "disabled": False,
                    "items": [{"name": "novacart_theme.json", "path": "novacart_theme.json", "type": 202}],
                    "name": "RegisteredResources",
                    "type": 1,
                }
            }
        ],
        "sections": sections,
    }
    (RPT_DIR / "report.json").write_text(json.dumps(report_json, indent=2), encoding="utf-8")


def main() -> None:
    PBIP_FILE.write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "ecommerce_dashboard.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }, indent=2), encoding="utf-8")
    build_semantic_model()
    build_report()
    print(f"Power BI Project built: {PBIP_FILE}")


if __name__ == "__main__":
    main()
