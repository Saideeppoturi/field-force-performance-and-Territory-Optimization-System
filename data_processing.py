"""
Step 3: Data Processing & Feature Engineering
==============================================
Loads the raw dataset, cleans it, engineers features, normalizes metrics,
and outputs a processed CSV ready for optimization.
"""

import pandas as pd
import numpy as np
import os
import warnings

warnings.filterwarnings("ignore")

# ── Load ─────────────────────────────────────────────────────────────────────
INPUT_PATH = "data/field_force_data.csv"
OUTPUT_PATH = "data/processed_data.csv"

print("=" * 70)
print("STEP 3: DATA PROCESSING & FEATURE ENGINEERING")
print("=" * 70)

df = pd.read_csv(INPUT_PATH)
print(f"\n📥 Loaded {len(df):,} rows from {INPUT_PATH}")
print(f"   Columns: {list(df.columns)}")

# ── 1. Handle missing values ────────────────────────────────────────────────
print("\n── 1. Handling Missing Values ──")
missing_before = df.isnull().sum()
print(f"   Missing before cleaning:\n{missing_before[missing_before > 0].to_string()}")

# Impute monthly_sales with region-product median
df["monthly_sales"] = df.groupby(["region", "product"])["monthly_sales"].transform(
    lambda x: x.fillna(x.median())
)

# Impute doctor_count with region median
df["doctor_count"] = df.groupby("region")["doctor_count"].transform(
    lambda x: x.fillna(x.median())
)

# Ensure integer types after imputation
df["monthly_sales"] = df["monthly_sales"].astype(int)
df["doctor_count"] = df["doctor_count"].astype(int)

missing_after = df.isnull().sum().sum()
print(f"   Missing after cleaning: {missing_after}")

# ── 2. Clip outliers (1st & 99th percentile) ────────────────────────────────
print("\n── 2. Clipping Outliers ──")
for col in ["monthly_sales", "doctor_count"]:
    p1, p99 = df[col].quantile(0.01), df[col].quantile(0.99)
    clipped = ((df[col] < p1) | (df[col] > p99)).sum()
    df[col] = df[col].clip(lower=int(p1), upper=int(p99))
    print(f"   {col}: clipped {clipped} values to [{int(p1)}, {int(p99)}]")

# ── 3. Feature Engineering ──────────────────────────────────────────────────
print("\n── 3. Feature Engineering ──")

# 3a. performance_score = monthly_sales / sales_target
df["performance_score"] = (df["monthly_sales"] / df["sales_target"]).round(4)
print(f"   performance_score: mean={df['performance_score'].mean():.3f}, "
      f"std={df['performance_score'].std():.3f}")

# 3b. workload_index = doctor_count / median(doctor_count)
median_docs = df["doctor_count"].median()
df["workload_index"] = (df["doctor_count"] / median_docs).round(4)
print(f"   workload_index: median_doctor_count={median_docs}, "
      f"mean_index={df['workload_index'].mean():.3f}")

# 3c. coverage_gap = max(0, 1 - performance_score)
df["coverage_gap"] = (1 - df["performance_score"]).clip(lower=0).round(4)
print(f"   coverage_gap: mean={df['coverage_gap'].mean():.3f}, "
      f"pct_with_gap={((df['coverage_gap'] > 0).mean() * 100):.1f}%")

# ── 4. Normalize metrics (min-max) ──────────────────────────────────────────
print("\n── 4. Normalizing Metrics ──")
normalize_cols = ["monthly_sales", "sales_target", "doctor_count",
                  "performance_score", "workload_index", "territory_demand_score"]

for col in normalize_cols:
    col_min, col_max = df[col].min(), df[col].max()
    df[f"{col}_norm"] = ((df[col] - col_min) / (col_max - col_min)).round(4)
    print(f"   {col}_norm: range [{col_min:.2f}, {col_max:.2f}] → [0, 1]")

# ── 5. Compute rep-level aggregates (for optimization input) ────────────────
print("\n── 5. Computing Rep-Level Aggregates ──")

assigned = df[df["current_assignment_flag"] == 1].copy()
rep_agg = assigned.groupby(["rep_id", "rep_name", "region"]).agg(
    total_sales=("monthly_sales", "sum"),
    total_target=("sales_target", "sum"),
    avg_performance=("performance_score", "mean"),
    avg_workload=("workload_index", "mean"),
    avg_coverage_gap=("coverage_gap", "mean"),
    avg_doctor_count=("doctor_count", "mean"),
    avg_demand_score=("territory_demand_score", "mean"),
    record_count=("monthly_sales", "count"),
).reset_index()

rep_agg["achievement_pct"] = (
    rep_agg["total_sales"] / rep_agg["total_target"] * 100
).round(2)

rep_agg.to_csv("data/rep_aggregates.csv", index=False)
print(f"   Saved rep-level aggregates: {len(rep_agg)} reps → data/rep_aggregates.csv")

# ── 6. Region-level summary ────────────────────────────────────────────────
region_summary = rep_agg.groupby("region").agg(
    rep_count=("rep_id", "count"),
    avg_achievement=("achievement_pct", "mean"),
    total_sales=("total_sales", "sum"),
    avg_workload=("avg_workload", "mean"),
    avg_coverage_gap=("avg_coverage_gap", "mean"),
    avg_demand_score=("avg_demand_score", "mean"),
    total_doctor_count=("avg_doctor_count", "sum"),
).reset_index().round(2)

region_summary.to_csv("data/region_summary.csv", index=False)
print(f"   Saved region summary → data/region_summary.csv")

print(f"\n── Region Summary ──")
print(region_summary.to_string(index=False))

# ── Save processed data ─────────────────────────────────────────────────────
df.to_csv(OUTPUT_PATH, index=False)
print(f"\n✅ Processed data saved to {OUTPUT_PATH}")
print(f"   Total rows: {len(df):,}")
print(f"   Total columns: {len(df.columns)}")
print(f"   New columns: performance_score, workload_index, coverage_gap + 6 _norm cols")
