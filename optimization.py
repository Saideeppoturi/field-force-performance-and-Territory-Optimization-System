"""
Step 4: Territory Optimization Model (Linear Programming)
==========================================================
Uses PuLP to optimally reassign sales reps to regions, maximizing
total weighted coverage while balancing workload.
"""

import pandas as pd
import numpy as np
from pulp import (
    LpProblem, LpMaximize, LpVariable, lpSum, LpStatus, value, PULP_CBC_CMD,
)
import time

print("=" * 70)
print("STEP 4: TERRITORY OPTIMIZATION MODEL")
print("=" * 70)

# ── Load data ────────────────────────────────────────────────────────────────
rep_agg = pd.read_csv("data/rep_aggregates.csv")
region_summary = pd.read_csv("data/region_summary.csv")

REPS = rep_agg["rep_id"].unique().tolist()
REGIONS = region_summary["region"].unique().tolist()

print(f"\n📊 Optimization inputs:")
print(f"   Reps:    {len(REPS)}")
print(f"   Regions: {len(REGIONS)}")

# ── Build rep-level performance & workload lookup ────────────────────────────
# Normalize rep performance score to [0, 1]
perf = rep_agg.set_index("rep_id")["avg_performance"]
perf_norm = ((perf - perf.min()) / (perf.max() - perf.min())).to_dict()

# Average workload (doctor_count) per rep
workload = rep_agg.set_index("rep_id")["avg_doctor_count"].to_dict()

# Region demand score
demand = region_summary.set_index("region")["avg_demand_score"].to_dict()

# Region total doctor count (proxy for expected per-rep workload)
region_docs = region_summary.set_index("region")["total_doctor_count"].to_dict()

# Current assignment
current_region = rep_agg.set_index("rep_id")["region"].to_dict()

# ── Configure bounds ─────────────────────────────────────────────────────────
total_reps = len(REPS)
num_regions = len(REGIONS)
avg_reps_per_region = total_reps / num_regions

# Min/max reps per region (allow ±30% of average)
MIN_REPS = max(int(avg_reps_per_region * 0.50), 10)
MAX_REPS = int(avg_reps_per_region * 1.50)

print(f"\n⚙️  Constraints:")
print(f"   Reps per region: [{MIN_REPS}, {MAX_REPS}]")
print(f"   Avg reps/region: {avg_reps_per_region:.1f}")

# ── Build LP model ───────────────────────────────────────────────────────────
print("\n🔧 Building model …")
t0 = time.time()

model = LpProblem("Territory_Optimization", LpMaximize)

# Decision variables: x[rep][region] = 1 if rep is assigned to region
x = {
    (r, g): LpVariable(f"x_{r}_{g}", cat="Binary")
    for r in REPS
    for g in REGIONS
}

# ── Objective: maximize total weighted coverage ──────────────────────────────
# Score = rep_performance_norm * region_demand_score
# Bonus for keeping a rep in their current region (transition cost penalty)
STABILITY_BONUS = 0.05  # small bonus for keeping current assignment

model += lpSum(
    x[r, g] * (
        perf_norm.get(r, 0.5) * demand.get(g, 0.5)
        + (STABILITY_BONUS if current_region.get(r) == g else 0)
    )
    for r in REPS
    for g in REGIONS
), "Total_Weighted_Coverage"

# ── Constraint 1: each rep assigned to exactly one region ────────────────────
for r in REPS:
    model += lpSum(x[r, g] for g in REGIONS) == 1, f"One_Region_{r}"

# ── Constraint 2: min/max reps per region ────────────────────────────────────
for g in REGIONS:
    model += lpSum(x[r, g] for r in REPS) >= MIN_REPS, f"Min_Reps_{g}"
    model += lpSum(x[r, g] for r in REPS) <= MAX_REPS, f"Max_Reps_{g}"

# ── Constraint 3: workload balance ──────────────────────────────────────────
# Total doctor_count assigned to each region should be within ±25% of mean
total_docs = sum(workload.values())
avg_docs_per_region = total_docs / num_regions
BALANCE_TOLERANCE = 0.25

for g in REGIONS:
    region_workload = lpSum(x[r, g] * workload.get(r, 0) for r in REPS)
    model += (
        region_workload >= avg_docs_per_region * (1 - BALANCE_TOLERANCE),
        f"MinWorkload_{g}",
    )
    model += (
        region_workload <= avg_docs_per_region * (1 + BALANCE_TOLERANCE),
        f"MaxWorkload_{g}",
    )

build_time = time.time() - t0
print(f"   Model built in {build_time:.2f}s")
print(f"   Variables : {len(x):,}")
print(f"   Constraints: {len(model.constraints):,}")

# ── Solve ────────────────────────────────────────────────────────────────────
print("\n🚀 Solving …")
t0 = time.time()
solver = PULP_CBC_CMD(msg=0, timeLimit=120)
model.solve(solver)
solve_time = time.time() - t0

status = LpStatus[model.status]
print(f"   Status     : {status}")
print(f"   Solve time : {solve_time:.2f}s")
print(f"   Obj. value : {value(model.objective):.4f}")

if status != "Optimal":
    print("⚠️  Solver did not find an optimal solution. Check constraints.")
    exit(1)

# ── Extract assignments ──────────────────────────────────────────────────────
print("\n📋 Extracting optimized assignments …")

assignments = []
for r in REPS:
    for g in REGIONS:
        if value(x[r, g]) > 0.5:
            assignments.append({
                "rep_id": r,
                "optimized_region": g,
                "original_region": current_region.get(r, ""),
                "reassigned": int(current_region.get(r) != g),
            })
            break

opt_df = pd.DataFrame(assignments)

# Merge back rep-level metrics
opt_df = opt_df.merge(
    rep_agg[["rep_id", "rep_name", "avg_performance", "avg_workload",
             "avg_doctor_count", "achievement_pct", "total_sales"]],
    on="rep_id",
    how="left",
)

opt_df.to_csv("data/optimized_assignments.csv", index=False)
print(f"   Saved → data/optimized_assignments.csv ({len(opt_df)} reps)")

# ── Summary stats ────────────────────────────────────────────────────────────
reassigned_count = opt_df["reassigned"].sum()
reassigned_pct = reassigned_count / len(opt_df) * 100

print(f"\n── Optimization Summary ──")
print(f"   Total reps        : {len(opt_df)}")
print(f"   Reassigned reps   : {reassigned_count} ({reassigned_pct:.1f}%)")
print(f"   Kept in place     : {len(opt_df) - reassigned_count}")

# Region distribution comparison
print(f"\n── Region Distribution (Before vs. After) ──")
before = rep_agg["region"].value_counts().sort_index()
after = opt_df["optimized_region"].value_counts().sort_index()
comparison = pd.DataFrame({"Before": before, "After": after}).fillna(0).astype(int)
comparison["Change"] = comparison["After"] - comparison["Before"]
print(comparison.to_string())

# Workload per region
print(f"\n── Workload Distribution (After) ──")
workload_after = opt_df.groupby("optimized_region")["avg_doctor_count"].sum().round(0)
print(workload_after.to_string())
print(f"   Workload std-dev: {workload_after.std():.1f}")

print(f"\n✅ Optimization complete.")
