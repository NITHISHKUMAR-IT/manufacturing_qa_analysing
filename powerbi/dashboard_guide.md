# Dashboard Build Guide (4 pages)

Theme: white background, blue (#2E75B6) for normal values, red (#C00000) only for problems. Same slicers on every page.

## Page 1 – Executive Summary
- KPI cards: OEE %, Total Output, Target Attainment %, Downtime %, Quality (FPY) %
- Line chart: OEE % or Total Output by dim_date[month]
- Slicers: Date, Machine, Shift
- Conditional formatting on cards: red when OEE % < 0.75 or Target Attainment % < 0.95

## Page 2 – Production & Machine Performance
- Clustered bar: Total Output and Total Target by machine_name
- Bar chart: OEE % by machine_name (sorted ascending)
- Downtime Pareto: Downtime Minutes by reason (sorted descending) + cumulative % line (use Python figure 04 as reference)
- Clustered column: OEE % by Shift
- Turn on cross-filtering between visuals (Format > Edit interactions)

## Page 3 – Quality & Defects
- Cards: Quality (FPY) %, Defect Rate %, Rejected Units
- Line chart: Defect Rate % by month
- Pareto: Rejected Units by defect_type
- Matrix: rows = machine_name, columns = shift, values = Defect Rate %, with background colour scale (white to red)
- Tooltip page: Inspected Units, Rejected Units, Good Units

## Page 4 – Inventory & Supplier
- Table: material_name, stock_qty, reorder_level, Coverage Days, Reorder Risk (red font when "Reorder now")
- Bar: On-Time % by supplier_name
- Bar: Avg Delay Days by supplier_name
- Slicers: supplier_name, material_name

## Navigation
Insert > Buttons > Navigator > Page navigator. Add bookmarks for "All machines" and "Worst machine".

## Publish / share
Save as `Manufacturing_Analytics.pbix`. Take screenshots of all 4 pages for the report (Figures 21.2, 22.2, 23.2, 24.2).
