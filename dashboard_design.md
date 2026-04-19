# Power BI Dashboard Design — Field Force Performance & Territory Optimization

---

## Page 1: Executive Summary

### KPI Cards (Top Row)

| KPI | DAX Measure | Example Value |
|-----|-------------|---------------|
| **Total Sales** | `SUM(processed_data[monthly_sales])` | ₹1.46 B |
| **Avg Achievement %** | `AVERAGE(rep_aggregates[achievement_pct])` | 82.1% |
| **Coverage Improvement** | *(from evaluation_results)* | +28.1% workload balance |
| **Reps Reassigned** | *(from optimized_assignments)* | 29 (5.8%) |

### Visuals

1. **Clustered Bar — Region Performance**
   - Axis: `region` | Values: `avg_achievement` (before) & `avg_achievement_after`
   - Color: conditional — green ≥ 90%, yellow 70–90%, red < 70%

2. **Map — Territory Coverage (if geo data added)**
   - Bubble size = rep count | Color saturation = achievement %

3. **Line Chart — Monthly Sales Trend**
   - Axis: `month` | Legend: `region` | Values: `SUM(monthly_sales)`

---

## Page 2: Rep Allocation — Before vs. After

### Visuals

1. **Grouped Bar Chart**
   - Axis: `region`
   - Values: `Reps Before` (from `rep_aggregates`) vs. `Reps After` (from `optimized_assignments`)

2. **Scatter Plot — Rep Performance vs. Workload**
   - X: `avg_workload` | Y: `avg_performance`
   - Color: `optimized_region` | Size: `total_sales`

3. **Table — Reassigned Reps**
   - Columns: `rep_id`, `rep_name`, `original_region`, `optimized_region`, `avg_performance`, `total_sales`
   - Filter: `reassigned = 1`

4. **Donut Chart — Reassignment %**
   - Values: `reassigned` (1 vs. 0)

---

## Page 3: Coverage Gaps & Workload Analysis

### Visuals

1. **Stacked Bar — Workload Distribution by Region**
   - Axis: `region` | Values: `total_doctor_count` before vs. after

2. **Heatmap / Matrix — Product × Region Sales**
   - Rows: `product` | Columns: `region` | Values: `SUM(monthly_sales)`
   - Conditional formatting: gradient green-to-red

3. **Funnel — Top 10 / Bottom 10 Reps**
   - Sorted by `total_sales` descending

---

## Slicers (Filters) — Placed on Every Page

| Slicer | Column |
|--------|--------|
| **Region** | `region` (dropdown / button) |
| **Product** | `product` (dropdown / button) |
| **Month** | `month` (slider / dropdown) |
| **Assignment** | `current_assignment_flag` (toggle) |

---

## How to Import Data into Power BI

### Step-by-Step

1. Open **Power BI Desktop**
2. Click **Home → Get Data → Text/CSV**
3. Import these files one at a time:

| File | Purpose |
|------|---------|
| `data/processed_data.csv` | Main transactional data with features |
| `data/rep_aggregates.csv` | Rep-level summaries |
| `data/region_summary.csv` | Region-level summaries |
| `data/optimized_assignments.csv` | Optimized rep-to-region mapping |
| `data/evaluation_results.csv` | Before vs. after metrics |

4. In **Model View**, create relationships:
   - `processed_data[rep_id]` → `rep_aggregates[rep_id]`
   - `processed_data[region]` → `region_summary[region]`
   - `rep_aggregates[rep_id]` → `optimized_assignments[rep_id]`

5. Create **DAX Measures**:

```dax
Achievement % =
DIVIDE(SUM(processed_data[monthly_sales]), SUM(processed_data[sales_target])) * 100

Coverage Gap =
1 - DIVIDE(SUM(processed_data[monthly_sales]), SUM(processed_data[sales_target]))

Workload Index =
DIVIDE(AVERAGE(processed_data[doctor_count]), MEDIAN(processed_data[doctor_count]))
```

6. Build visuals as described above using drag-and-drop
7. Apply **theme**: Dark theme recommended (View → Themes → select)
8. **Publish**: File → Publish → Select workspace
