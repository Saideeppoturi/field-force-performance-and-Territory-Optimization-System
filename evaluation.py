"""
Step 5: Evaluation — Before vs. After Optimization Comparison
==============================================================
Computes coverage improvement, workload variance reduction,
and performance gain metrics.
"""

import pandas as pd
import numpy as np

print("=" * 70)
print("STEP 5: EVALUATION — BEFORE vs. AFTER OPTIMIZATION")
print("=" * 70)

# ── Load data ────────────────────────────────────────────────────────────────
rep_agg = pd.read_csv("data/rep_aggregates.csv")
opt_df = pd.read_csv("data/optimized_assignments.csv")
region_summary = pd.read_csv("data/region_summary.csv")

# ── 1. Coverage Score ────────────────────────────────────────────────────────
# Coverage = sum of (rep_performance × region_demand) for each assignment
demand = region_summary.set_index("region")["avg_demand_score"].to_dict()

# Before: original assignment
rep_agg["coverage_before"] = rep_agg["avg_performance"] * rep_agg["region"].map(demand)
coverage_before = rep_agg["coverage_before"].sum()

# After: optimized assignment
opt_df["coverage_after"] = opt_df["avg_performance"] * opt_df["optimized_region"].map(demand)
coverage_after = opt_df["coverage_after"].sum()

coverage_improvement = (coverage_after - coverage_before) / coverage_before * 100

print(f"\n📊 1. COVERAGE SCORE")
print(f"   Before optimization : {coverage_before:.2f}")
print(f"   After optimization  : {coverage_after:.2f}")
print(f"   Improvement         : +{coverage_improvement:.2f}%")

# ── 2. Workload Variance ────────────────────────────────────────────────────
# Workload = total doctor_count per region
workload_before = rep_agg.groupby("region")["avg_doctor_count"].sum()
workload_after = opt_df.groupby("optimized_region")["avg_doctor_count"].sum()

var_before = workload_before.std()
var_after = workload_after.std()
var_reduction = (var_before - var_after) / var_before * 100

print(f"\n📊 2. WORKLOAD BALANCE (std-dev of regional doctor load)")
print(f"   Before optimization : {var_before:.2f}")
print(f"   After optimization  : {var_after:.2f}")
print(f"   Variance reduction  : {var_reduction:.2f}%")

# ── 3. Performance Distribution ──────────────────────────────────────────────
# Average performance by region
perf_before = rep_agg.groupby("region")["avg_performance"].mean()
perf_after = opt_df.groupby("optimized_region")["avg_performance"].mean()

# Worst-region performance lift
worst_before = perf_before.min()
worst_after = perf_after.min()
worst_region_before = perf_before.idxmin()
worst_region_after = perf_after.idxmin()

# Performance spread (max − min gap)
spread_before = perf_before.max() - perf_before.min()
spread_after = perf_after.max() - perf_after.min()
spread_reduction = (spread_before - spread_after) / spread_before * 100

print(f"\n📊 3. PERFORMANCE DISTRIBUTION")
print(f"   Worst region before : {worst_region_before} ({worst_before:.3f})")
print(f"   Worst region after  : {worst_region_after} ({worst_after:.3f})")
print(f"   Perf-spread before  : {spread_before:.3f}")
print(f"   Perf-spread after   : {spread_after:.3f}")
print(f"   Spread reduction    : {spread_reduction:.2f}%")

# ── 4. Rep-count balance ────────────────────────────────────────────────────
count_before = rep_agg["region"].value_counts()
count_after = opt_df["optimized_region"].value_counts()

cv_before = count_before.std() / count_before.mean() * 100  # coefficient of variation
cv_after = count_after.std() / count_after.mean() * 100

print(f"\n📊 4. REP-COUNT BALANCE (coefficient of variation)")
print(f"   Before : {cv_before:.2f}%")
print(f"   After  : {cv_after:.2f}%")
print(f"   CV reduction: {cv_before - cv_after:.2f} pp")

# ── 5. Region-level detailed comparison ──────────────────────────────────────
print(f"\n── Detailed Region Comparison ──")
comp = pd.DataFrame({
    "Reps_Before": count_before,
    "Reps_After": count_after,
    "Workload_Before": workload_before.round(0),
    "Workload_After": workload_after.round(0),
    "AvgPerf_Before": perf_before.round(3),
    "AvgPerf_After": perf_after.round(3),
}).fillna(0)

comp["Rep_Change"] = (comp["Reps_After"] - comp["Reps_Before"]).astype(int)
comp["Workload_Change"] = (comp["Workload_After"] - comp["Workload_Before"]).round(0)
comp["Perf_Change"] = (comp["AvgPerf_After"] - comp["AvgPerf_Before"]).round(3)

print(comp.to_string())

# ── Save evaluation results ──────────────────────────────────────────────────
results = {
    "metric": [
        "Coverage Score (Before)", "Coverage Score (After)", "Coverage Improvement %",
        "Workload Std-Dev (Before)", "Workload Std-Dev (After)", "Workload Variance Reduction %",
        "Performance Spread (Before)", "Performance Spread (After)", "Spread Reduction %",
        "Rep-Count CV (Before)", "Rep-Count CV (After)",
        "Reps Reassigned", "Reps Reassigned %",
    ],
    "value": [
        round(coverage_before, 2), round(coverage_after, 2), round(coverage_improvement, 2),
        round(var_before, 2), round(var_after, 2), round(var_reduction, 2),
        round(spread_before, 3), round(spread_after, 3), round(spread_reduction, 2),
        round(cv_before, 2), round(cv_after, 2),
        int(opt_df["reassigned"].sum()), round(opt_df["reassigned"].mean() * 100, 1),
    ],
}
eval_df = pd.DataFrame(results)
eval_df.to_csv("data/evaluation_results.csv", index=False)
print(f"\n✅ Evaluation results saved to data/evaluation_results.csv")
