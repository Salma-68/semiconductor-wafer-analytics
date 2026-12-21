# Power BI build guide (Days 13 and 14) - about 2 to 3 hours

Files: `wafer_dashboard_data.xlsx` (16 tables from the pipeline), `measures.dax`, `wafer_theme.json`, `control_values.txt`.
Power BI Desktop is free (Microsoft Store). Work in this order and save often (File > Save as `wafer_dashboard.pbix`).

## Step 1 - Load the data (10 min)
1. Home > **Get data > Excel workbook** > choose `wafer_dashboard_data.xlsx`.
2. In the Navigator tick **all 16 sheets** > **Load**. (Power BI detects the data types.)
3. Home > **Transform data** > check `dim_date[date]` and `kpi_equipment_daily[date]` are type **Date**; close and apply if you changed anything.
4. File > Options > Current file > Data load: turn **Time intelligence > Auto date/time OFF** (we use our own Calendar).

## Step 2 - Calendar and relationships (15 min)
1. Modeling > **New table**: paste the `Calendar = ...` formula from `measures.dax`. Then Table tools > **Mark as date table** (column Date).
2. Open **Model view** and create these relationships (drag column to column; every one is **one-to-many, single direction**, "one" side first):

| One side (1) | Many side (*) |
|---|---|
| Calendar[Date] | dim_date[date], kpi_equipment_daily[date], fact_equipment_event[event_date], kpi_lot_delivery[completed_date], sensor_hourly[date] |
| dim_date[date_key] | kpi_production_summary[date_key], fact_wafer_production[date_key] |
| dim_equipment[equipment_key] | kpi_production_summary, fact_wafer_production, kpi_equipment_daily, fact_equipment_event, kpi_lot_delivery (all on equipment_key) |
| dim_equipment[equipment] | sensor_hourly[equipment] |
| dim_product[product_key] | kpi_production_summary, fact_wafer_production, kpi_lot_delivery (all on product_key) |
| dim_defect[defect_key] | fact_defect_inspection[defect_key] |
| fact_wafer_production[wafer_id] | fact_defect_inspection[wafer_id] |

No relationships for `dq_row_flow`, `dq_rejected_summary`, `audit_pipeline_run`, `audit_dq_result`, `refresh_info`.
Check: no relationship line is dashed (inactive) and there are no circular warnings. Screenshot the Model view: it is your semantic-model evidence.

## Step 3 - Measures (20 min)
Home > Enter data > create an empty table named `_Measures`. For each line in `measures.dax` use Table tools > **New measure** and paste it
(the `Downtime Bridge` and `Calendar` lines are New table, not New measure). Set formats: % measures = Percentage (1 decimal), hours/minutes = Decimal (1).
**Validate**: drop each measure in a card with no filters and compare with `control_values.txt`. All must match. Screenshot this: it is your "validated measures" evidence.

## Step 4 - Theme (2 min)
View > Themes > **Browse for themes** > `wafer_theme.json`. Page size 16:9 (default).

## Step 5 - The pages (about 90 min)
Put on **every page**: a small card with [Latest Refresh] and [Data Through] (bottom), a page title, and slicers for Calendar[Month], dim_equipment[fab_area] and dim_product[product]
(Sync slicers: View > Sync slicers to show them on all pages).

| Page | Visuals (field wells) |
|---|---|
| **1 Executive Overview** | 6 **cards**: [Final Yield %], [First Pass Yield %], [Throughput (Wafers)], [OEE %], [Total Downtime (h)], [Scrap Rate %]. **Line chart**: X Calendar[Month] (or Week), Y [Final Yield %] and [Yield Target %] (target line). **Card** [Yield vs Target (pp)] and [Target Variance]. **Bar chart**: dim_equipment[fab_area] by [Final Yield %]. Slicers: fab area, product. |
| **2 Yield and Quality** | **Line chart**: X Calendar[Month], Y [Final Yield %], Legend dim_equipment[process_stage]. **Pareto**: Column+line chart, X dim_defect[defect_type] (sort by [Defect Count] descending), columns [Defect Count], line [Cumulative Defect %]. **Heat map**: Matrix rows dim_product[product], columns dim_equipment[process_stage], values [Final Yield %] with Conditional formatting > Background color (red-yellow-green). **Defect severity**: Donut, Legend fact_defect_inspection[severity], Values [Defect Count]. **Cards**: [Defect Rate %], [Defect Density (per cm2)], [Critical + High Share %]. |
| **3 Equipment Performance** | **Bar chart** (top 10): Y dim_equipment[equipment], X [OEE %]. **Waterfall**: Category 'Downtime Bridge'[Step] (sort by Order), Y [Bridge Hours]. **Table**: dim_equipment[equipment], [MTBF (h)], [MTTR (Hours)], [Failures], [Unplanned Downtime (h)]. **Failure-code Pareto**: Column chart, X fact_equipment_event[failure_code], Y SUM(repair_hours) with a filter event_type = Unplanned Failure. **Sensor anomaly trend**: Line chart, X sensor_hourly[date], Y [Control Limit Breaches] (and [Avg Temperature (C)] on the secondary axis), Slicer dim_equipment[equipment]. |
| **4 Production and Delivery** | **Plan vs actual**: Clustered column, X Calendar[Month], Y [Target Qty (pro-rated)] and [Actual Good Units (lots)]. **Throughput by shift**: Column chart, X dim_date[shift], Y [Throughput (Wafers)]. **Cycle-time distribution**: Right-click fact_wafer_production[cycle_minutes] > New group > Bin size 10; Column chart X that bin, Y Count of wafer_id. **Bottleneck stage**: Bar chart, Y dim_equipment[process_stage], X [Avg Cycle Time (min)]. **At-risk lot table**: Table from kpi_lot_delivery: lot_id, customer, priority, due_date, target_qty_prorated, actual_good_units, shortfall_units, slack_days; visual filter **at_risk = 1**; sort by shortfall_units descending. Cards: [On-Time %], [At-Risk Lots], [Lots Under Target]. |
| **5 Data Quality Monitor** | **Cards**: [Rows Read], [Rows Rejected], [Rejected %], [Missing Keys], [Tests Failed], [Tests Warned], [Last Pipeline Status]. **Table**: dq_rejected_summary (source_table, rule_name, rows). **Table**: audit_pipeline_run (task_id, status, started_at, finished_at, source_name) sorted by run_id. **Donut**: audit_dq_result[status] by count (pass / warn / fail). **Cards**: [Latest Refresh], [Data Through]. |
| **6 Wafer / Lot Detail** (drill-through, optional but in the brief) | New page > Page information > **Drill-through** on: kpi_lot_delivery[lot_id] and dim_equipment[equipment]. Table: fact_wafer_production wafer_id, lot_id, units_in, good_units, cycle_minutes. Hide the page (right-click the tab > Hide). Test: right-click a lot in the at-risk table > Drill through. |

Tooltips: hover text is on by default; for the yield line add Tooltips > [Defect Rate %] and [Throughput (Wafers)].

## Step 6 - Refresh settings (5 min)
Data source is the Excel file (or the `powerbi_data` CSV folder produced by the pipeline).
Home > **Refresh** reloads it. After a pipeline run, `export_powerbi_data` rewrites the CSVs, so a refresh picks up the new data.
For the Power BI Service you would publish and use **scheduled refresh** through an on-premises data gateway (describe this in the report as the production design).
Optional MySQL source instead of files: Get data > MySQL database (needs the MySQL Connector/NET driver installed) > schema `wafer_mart`.

## Step 7 - Dashboard acceptance checklist (from your brief)
- [ ] All KPI totals reconcile with the MySQL mart queries and the control sheet (`control_values.txt` / the Day 7-8 report).
- [ ] Filters work consistently across related visuals and drill-through keeps its context (test fab area, product, month on every page).
- [ ] No unexplained blank categories (add a visual filter "is not blank" where needed). Units, titles and the refresh timestamp are visible.
- [ ] Pages are readable at 16:9 desktop size and use the same colours.

## Evidence to keep
Screenshot of each of the 5 pages, the Model view, the measures validated against `control_values.txt`, the drill-through working, and the saved `wafer_dashboard.pbix`.
Also export one page to PDF (File > Export > PDF) for the submission ("dashboard export").

## Shortcut if you run out of time
Pages 1, 2 and 4 carry the most insight value (yield by tool, defect Pareto, at-risk lots). Build those first, then pages 3 and 5.
