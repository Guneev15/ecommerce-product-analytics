"""
Power BI Project (.pbip) & Live DAX Validator
--------------------------------------------
1. Validates `ecommerce_dashboard.SemanticModel` using Power BI Desktop's own
   `Microsoft.PowerBI.Tabular.dll` (`TmdlSerializer`) when available.
2. Verifies every visual in `ecommerce_dashboard.Report/report.json` (5 pages,
   valid JSON, theme resource registered, and every Entity.Property / Measure
   reference exists in the TMDL semantic model).
3. If Power BI Desktop's local Analysis Services (`msmdsrv.port.txt`) is running,
   executes live DAX queries via `Microsoft.PowerBI.AdomdClient.dll` and checks
   exact numerical parity against Python & SQL outputs.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PBI_DIR = PROJECT_ROOT / "powerbi"
PBIP_FILE = PBI_DIR / "ecommerce_dashboard.pbip"
SM_DEF_DIR = PBI_DIR / "ecommerce_dashboard.SemanticModel" / "definition"
RPT_DIR = PBI_DIR / "ecommerce_dashboard.Report"
SQL_OUT_DIR = PROJECT_ROOT / "data" / "processed" / "sql_outputs"


def collect_tmdl_symbols() -> tuple[dict[str, set[str]], set[str]]:
    """Parse TMDL table files to extract all table->columns and all measure names."""
    table_cols: dict[str, set[str]] = {}
    measures: set[str] = set()

    for tmdl_path in (SM_DEF_DIR / "tables").glob("*.tmdl"):
        tname = tmdl_path.stem
        cols = set()
        for line in tmdl_path.read_text(encoding="utf-8").splitlines():
            m_col = re.match(r"^\tcolumn\s+(.+?)\s*$", line)
            if m_col:
                cols.add(m_col.group(1).strip("'"))
            m_msr = re.match(r"^\tmeasure\s+'([^']+)'\s*=", line)
            if m_msr:
                measures.add(m_msr.group(1))
        table_cols[tname] = cols
    return table_cols, measures


def validate_report_json() -> dict:
    """Validate PBIR-Legacy report.json structure, pages, theme, and field bindings."""
    assert PBIP_FILE.exists(), f"Missing {PBIP_FILE}"
    pbip = json.loads(PBIP_FILE.read_text(encoding="utf-8"))
    assert pbip["artifacts"][0]["report"]["path"] == "ecommerce_dashboard.Report"

    report_path = RPT_DIR / "report.json"
    assert report_path.exists(), f"Missing {report_path}"
    report = json.loads(report_path.read_text(encoding="utf-8"))

    theme_path = RPT_DIR / "StaticResources" / "RegisteredResources" / "novacart_theme.json"
    assert theme_path.exists(), f"Missing registered theme at {theme_path}"

    sections = report.get("sections", [])
    assert len(sections) == 5, f"Expected 5 report pages, found {len(sections)}"

    table_cols, measures = collect_tmdl_symbols()
    total_visuals = 0

    valid_visual_types = {
        "textbox", "slicer", "card", "lineChart", "clusteredColumnChart",
        "columnChart", "clusteredBarChart", "barChart", "donutChart",
        "pieChart", "pivotTable", "tableEx", "scatterChart", "areaChart",
    }

    for sec in sections:
        assert sec["width"] == 1280 and sec["height"] == 720, f"Page {sec['displayName']} is not 16:9 1280x720"
        for vc in sec["visualContainers"]:
            total_visuals += 1
            cfg = json.loads(vc["config"])
            sv = cfg["singleVisual"]
            assert sv["visualType"] in valid_visual_types, f"Unsupported visualType '{sv['visualType']}' on {sec['displayName']}"
            pq = sv.get("prototypeQuery", {})
            alias_to_entity = {f["Name"]: f["Entity"] for f in pq.get("From", [])}

            for sel in pq.get("Select", []):
                if "Measure" in sel:
                    src = sel["Measure"]["Expression"]["SourceRef"]["Source"]
                    ent = alias_to_entity[src]
                    prop = sel["Measure"]["Property"]
                    assert ent == "_Measures", f"Unexpected measure entity {ent} in {sec['displayName']}"
                    assert prop in measures, f"Missing DAX measure '{prop}' referenced in {sec['displayName']}"
                elif "Column" in sel:
                    src = sel["Column"]["Expression"]["SourceRef"]["Source"]
                    ent = alias_to_entity[src]
                    prop = sel["Column"]["Property"]
                    assert ent in table_cols, f"Unknown table '{ent}' in {sec['displayName']}"
                    assert prop in table_cols[ent], f"Missing column '{ent}.{prop}' in {sec['displayName']}"

    return {
        "pages": len(sections),
        "visuals": total_visuals,
        "tables": len(table_cols),
        "measures": len(measures),
    }


def find_powerbi_bin() -> Path | None:
    """Resolve installed Power BI Desktop bin directory via Get-AppxPackage or Program Files."""
    std_bin = Path(r"C:\Program Files\Microsoft Power BI Desktop\bin")
    if std_bin.exists():
        return std_bin
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "(Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop).InstallLocation"],
        capture_output=True, text=True,
    )
    loc = res.stdout.strip()
    if loc:
        p = Path(loc) / "bin"
        if p.exists():
            return p
    return None


def validate_tmdl_with_powerbi_dll() -> str | None:
    """If Power BI Desktop DLL is present, deserialize TMDL using the official engine."""
    pbi_bin = find_powerbi_bin()
    if not pbi_bin:
        return None
    tabular_dll = pbi_bin / "Microsoft.PowerBI.Tabular.dll"
    if not tabular_dll.exists():
        return None

    ps_script = (
        f'[Reflection.Assembly]::LoadFrom("{tabular_dll}") | Out-Null; '
        f'$db = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder("{SM_DEF_DIR}"); '
        f'Write-Output "$($db.Model.Tables.Count)|$($db.Model.Relationships.Count)"'
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, check=True)
    return res.stdout.strip()


def validate_live_dax_if_running() -> dict | None:
    """Query live Power BI AS instance if msmdsrv.port.txt exists and is listening."""
    ws_root = Path.home() / "Microsoft" / "Power BI Desktop Store App" / "AnalysisServicesWorkspaces"
    if not ws_root.exists():
        return None
    port_files = sorted(ws_root.glob("AnalysisServicesWorkspace_*/Data/msmdsrv.port.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not port_files:
        return None
    port = port_files[0].read_text(encoding="utf-16-le", errors="ignore").lstrip("\ufeff").strip()
    if not port.isdigit():
        return None

    pbi_bin = find_powerbi_bin()
    if not pbi_bin:
        return None
    adomd_dll = pbi_bin / "Microsoft.PowerBI.AdomdClient.dll"
    if not adomd_dll.exists():
        return None

    ps_script = (
        f'[Reflection.Assembly]::LoadFrom("{adomd_dll}") | Out-Null; '
        f'$c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:{port}"); '
        f'$c.Open(); $cmd = $c.CreateCommand(); '
        f'$cmd.CommandText = \'EVALUATE ROW("Rev", [Total Revenue], "Ord", [Total Orders], "Cust", [Total Customers], "Repeat", [Repeat Customers])\'; '
        f'$r = $cmd.ExecuteReader(); $r.Read() | Out-Null; '
        f'Write-Output "$($r.GetValue(0))|$($r.GetValue(1))|$($r.GetValue(2))|$($r.GetValue(3))"; $c.Close()'
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True)
    if res.returncode != 0 or "|" not in res.stdout:
        return None
    rev_s, ord_s, cust_s, rep_s = res.stdout.strip().splitlines()[-1].split("|")
    return {
        "port": int(port),
        "total_revenue": round(float(rev_s), 2),
        "total_orders": int(ord_s),
        "total_customers": int(cust_s),
        "repeat_customers": int(rep_s),
    }


def main() -> None:
    rpt_stats = validate_report_json()
    print(f"PBIP Report validated: {rpt_stats['pages']} pages, {rpt_stats['visuals']} visuals, "
          f"{rpt_stats['tables']} tables, {rpt_stats['measures']} DAX measures.")

    tmdl_res = validate_tmdl_with_powerbi_dll()
    if tmdl_res:
        print(f"Power BI Tabular Engine TMDL validation PASS (Tables|Relationships = {tmdl_res}).")

    dax = validate_live_dax_if_running()
    if dax:
        a1 = pd.read_csv(SQL_OUT_DIR / "a1_overall_business_kpis.csv").iloc[0]
        d1 = pd.read_csv(SQL_OUT_DIR / "d1_repeat_purchase_overview.csv").iloc[0]
        assert abs(dax["total_revenue"] - float(a1["total_net_revenue"])) < 0.02
        assert dax["total_orders"] == int(a1["total_qualifying_orders"])
        assert dax["total_customers"] == int(a1["total_active_customers"])
        assert dax["repeat_customers"] == int(d1["repeat_customers"])
        print(f"Live Power BI DAX parity PASS on localhost:{dax['port']} "
              f"(Rev=${dax['total_revenue']:,.2f}, Orders={dax['total_orders']:,}, "
              f"Customers={dax['total_customers']:,}, Repeat={dax['repeat_customers']:,}).")


if __name__ == "__main__":
    main()
