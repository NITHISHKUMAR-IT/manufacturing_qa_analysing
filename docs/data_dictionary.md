# Data Dictionary

SAMPLE (synthetic) data was used. Real exports should follow the same columns.

## Raw files (data/raw)
| File | Columns |
|---|---|
| production_log.csv | date, shift, machine_name, product_name, planned_minutes, ideal_cycle_sec, target_qty, actual_qty |
| downtime_register.csv | date, shift, machine_name, start_time, end_time, reason |
| quality_inspection.csv | batch_id, date, shift, machine_name, product_name, inspected_qty, rejected_qty, defect_type |
| inventory_ledger.csv | material_id, material_name, supplier_id, stock_qty, reorder_level, avg_daily_consumption, last_movement_date |
| supplier_deliveries.csv | po_number, supplier_id, material_id, po_date, promised_date, delivery_date, qty_ordered, qty_accepted |
| machines.csv / products.csv / suppliers.csv | master lists |

## Cleaned tables (data/cleaned and MySQL)
| Table | Type | Key | Description |
|---|---|---|---|
| dim_machines | Dimension | machine_id | Machine master |
| dim_products | Dimension | product_id | Product master with ideal cycle time (sec/unit) |
| dim_suppliers | Dimension | supplier_id | Supplier master |
| dim_date | Dimension | date | Calendar with month, week, weekday |
| fact_production | Fact | production_id | One row per machine, shift and day |
| fact_downtime | Fact | downtime_id | One row per stoppage event |
| fact_quality | Fact | batch_id | One inspection batch per production row |
| inventory | Fact | material_id | Stock snapshot with reorder level |
| supplier_deliveries | Fact | po_number | Deliveries with delay_days and on_time flag |

## Key derived fields
- downtime_minutes = end_time − start_time (minutes)
- run_minutes = planned_minutes − downtime_minutes (per machine-shift)
- good_qty = inspected_qty − rejected_qty
- delay_days = delivery_date − promised_date; on_time = 1 when delay_days <= 0

## Data quality problems in the raw sample (and treatment)
| Problem | Treatment |
|---|---|
| Machine / product names written in different ways | Normalised and mapped to IDs |
| Mixed date formats (YYYY-MM-DD and DD/MM/YYYY) | Converted to one date type |
| Duplicate rows | Removed on key fields |
| Missing actual_qty | Filled with machine-product median |
| Negative quantities, extreme outliers | Set to missing (IQR rule) then filled |
| Missing downtime reason / defect type | Set to "Unknown" |
