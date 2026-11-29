# Auto-generated Insights (from the sample dataset)

> These numbers come from the SAMPLE data. If real company data is used, re-run the pipeline and use the new values.

## Plant KPIs
- OEE **75.5%** (Availability 91.9%, Performance 86.5%, Quality 94.9%)
- Target attainment **95.9%**

## Insights
1. **CNC Milling 1** has the lowest OEE (69.9%) against CNC Lathe 2 at 77.9%. Availability is its weakest component (85.6%).
2. **Breakdown** causes 45.9% of all downtime minutes (46,243 min); the top two reasons (Breakdown, Tool Change) cause 60.5%.
3. **CNC Milling 1** has the highest breakdown downtime (17,518 min), which is the main contributor to its low availability.
4. **Dimension Error** is the most frequent defect type (26.4% of rejected units); the top two defects account for 50.2%.
5. **Shift 3** has the highest defect rate (6.60%) against 4.43% in Shift 1. Highest machine-shift defect rate: **Press 1 / Shift 3** (7.84%).
6. Downtime and defect rate show a correlation of r = 0.72 (p < 0.001). This is an association only, not proof of cause.
7. **4 materials are at or below reorder level**: Bearing 6204, Alloy Steel Billet, Steel Rod 20mm, Packing Carton.
8. **Kovai Metals** has the lowest on-time delivery (3.5%, average delay 3.3 days).

## Draft recommendations (to be reviewed with the mentor)
| Area | Recommendation | KPI improved |
|---|---|---|
| Downtime | Preventive maintenance plan for CNC Milling 1 focused on breakdown causes | Availability, OEE |
| Quality | Add an in-process inspection check for Dimension Error on the worst machine-shift combination | FPY, defect rate |
| Quality | Review operator practice and tool condition on Shift 3 | Defect rate |
| Inventory | Raise reorder levels / place orders for: Bearing 6204, Alloy Steel Billet, Steel Rod 20mm, Packing Carton | Stock-out risk |
| Supplier | Agree delivery targets with Kovai Metals and track weekly | On-time delivery % |

## What-if estimate
If 'Breakdown' downtime is reduced by 25% (11,561 min), plant availability rises from 91.9% to about 92.8% and OEE from 75.5% to about 76.2% (assumption-based estimate).
