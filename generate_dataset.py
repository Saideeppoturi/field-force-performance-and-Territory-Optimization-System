"""
Step 1: Synthetic Dataset Generation
=====================================
Generates a realistic Field Force Performance dataset with ~50,000+ rows,
500 sales reps across 7 regions and 6 products over 12 months.
"""

import numpy as np
import pandas as pd
import os
import random
import string

# ── reproducibility ──────────────────────────────────────────────────────────
np.random.seed(42)
random.seed(42)

# ── configuration ────────────────────────────────────────────────────────────
NUM_REPS = 500
MONTHS = pd.date_range("2025-01-01", periods=12, freq="MS").strftime("%Y-%m").tolist()

REGIONS = {
    # region: (base_sales_mean, base_sales_std, base_doctor_count, performance_bias)
    "North":     (52_000, 12_000, 180, 1.00),
    "South":     (45_000, 14_000, 160, 0.90),
    "East":      (48_000, 11_000, 170, 0.95),
    "West":      (55_000, 13_000, 200, 1.05),
    "Central":   (38_000, 15_000, 140, 0.75),   # underperforming
    "Northeast": (42_000, 13_000, 150, 0.80),   # underperforming
    "Southwest": (35_000, 16_000, 130, 0.70),   # underperforming
}

PRODUCTS = {
    # product: sales_target_base
    "CardioMax":   50_000,
    "NeuroShield": 45_000,
    "OncoTreat":   60_000,
    "DermaCure":   40_000,
    "PulmoRelief": 48_000,
    "GastroEase":  42_000,
}

# ── helper: generate realistic names ────────────────────────────────────────
def _generate_names(n: int) -> list[str]:
    """Generate n unique plausible names without external dependencies."""
    first_names = [
        "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
        "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
        "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen", "Daniel",
        "Lisa", "Matthew", "Nancy", "Anthony", "Betty", "Mark", "Margaret",
        "Steven", "Sandra", "Paul", "Ashley", "Andrew", "Dorothy", "Joshua",
        "Kimberly", "Kenneth", "Emily", "Kevin", "Donna", "Brian", "Michelle",
        "George", "Carol", "Timothy", "Amanda", "Ronald", "Melissa", "Edward",
        "Deborah", "Jason", "Stephanie", "Jeffrey", "Rebecca", "Ryan", "Sharon",
        "Jacob", "Laura", "Gary", "Cynthia", "Nicholas", "Kathleen", "Eric",
        "Amy", "Jonathan", "Angela", "Stephen", "Shirley", "Larry", "Anna",
        "Justin", "Brenda", "Scott", "Pamela", "Brandon", "Emma", "Benjamin",
        "Nicole", "Samuel", "Helen", "Raymond", "Samantha", "Gregory", "Katherine",
        "Frank", "Christine", "Alexander", "Debra", "Patrick", "Rachel", "Jack",
        "Carolyn", "Dennis", "Janet", "Jerry", "Catherine", "Tyler", "Maria",
        "Aaron", "Heather", "Jose", "Diane", "Nathan", "Ruth", "Henry", "Julie",
        "Douglas", "Olivia", "Peter", "Joyce", "Zachary", "Virginia", "Kyle",
        "Victoria", "Noah", "Kelly", "Ethan", "Lauren", "Aiden", "Christina",
        "Raj", "Priya", "Amit", "Sunita", "Vikram", "Deepa", "Arjun", "Neha",
        "Wei", "Mei", "Kenji", "Yuki", "Carlos", "Sofia", "Ahmed", "Fatima",
    ]
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
        "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
        "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
        "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark",
        "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King",
        "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores", "Green",
        "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
        "Carter", "Roberts", "Patel", "Kumar", "Singh", "Shah", "Chen",
        "Wang", "Kim", "Park", "Tanaka", "Suzuki", "Fernandez", "Rossi",
    ]
    names = set()
    while len(names) < n:
        names.add(f"{random.choice(first_names)} {random.choice(last_names)}")
    return sorted(names)

# ── assign reps to home regions ──────────────────────────────────────────────
region_names = list(REGIONS.keys())
rep_ids = [f"R{str(i).zfill(4)}" for i in range(1, NUM_REPS + 1)]
rep_names = _generate_names(NUM_REPS)

# Uneven distribution: underperforming regions get fewer reps initially
region_weights = np.array([v[3] for v in REGIONS.values()])
region_weights = region_weights / region_weights.sum()
rep_regions = np.random.choice(region_names, size=NUM_REPS, p=region_weights)

rep_info = pd.DataFrame({
    "rep_id": rep_ids,
    "rep_name": rep_names,
    "home_region": rep_regions,
})

# ── generate monthly transactional rows ──────────────────────────────────────
rows: list[dict] = []

for _, rep in rep_info.iterrows():
    rid, rname, home_region = rep["rep_id"], rep["rep_name"], rep["home_region"]
    base_mean, base_std, base_docs, perf_bias = REGIONS[home_region]

    # Rep-level ability multiplier (some reps are inherently stronger)
    rep_ability = np.clip(np.random.normal(1.0, 0.15), 0.5, 1.5)

    for month in MONTHS:
        for product, target_base in PRODUCTS.items():
            # Sales target with ±10 % noise
            sales_target = int(target_base * np.random.uniform(0.90, 1.10))

            # Monthly sales: region base scaled by rep ability, seasonality, noise
            month_idx = int(month.split("-")[1])
            seasonality = 1.0 + 0.08 * np.sin(2 * np.pi * (month_idx - 3) / 12)
            monthly_sales = int(
                base_mean
                * (sales_target / 50_000)   # scale by product difficulty
                * rep_ability
                * perf_bias
                * seasonality
                * np.random.lognormal(0, 0.18)
            )
            monthly_sales = max(monthly_sales, 0)

            # Doctor count: region base + noise
            doctor_count = max(
                int(base_docs * np.random.uniform(0.80, 1.20) * (sales_target / 50_000)),
                10,
            )

            rows.append({
                "rep_id": rid,
                "rep_name": rname,
                "region": home_region,
                "product": product,
                "month": month,
                "monthly_sales": monthly_sales,
                "sales_target": sales_target,
                "doctor_count": doctor_count,
                "current_assignment_flag": 1,  # currently assigned to home region
            })

df = pd.DataFrame(rows)

# ── inject some unassigned candidate rows (flag = 0) ─────────────────────────
# For each rep, add 2 random "candidate" region rows per month to enable re-assignment
candidate_rows: list[dict] = []
for _, rep in rep_info.iterrows():
    rid, rname, home_region = rep["rep_id"], rep["rep_name"], rep["home_region"]
    other_regions = [r for r in region_names if r != home_region]

    for month in random.sample(MONTHS, k=min(5, len(MONTHS))):
        cand_region = random.choice(other_regions)
        base_mean, base_std, base_docs, perf_bias = REGIONS[cand_region]
        for product, target_base in PRODUCTS.items():
            sales_target = int(target_base * np.random.uniform(0.90, 1.10))
            monthly_sales = int(base_mean * perf_bias * np.random.lognormal(0, 0.20))
            doctor_count = max(int(base_docs * np.random.uniform(0.80, 1.20)), 10)

            candidate_rows.append({
                "rep_id": rid,
                "rep_name": rname,
                "region": cand_region,
                "product": product,
                "month": month,
                "monthly_sales": monthly_sales,
                "sales_target": sales_target,
                "doctor_count": doctor_count,
                "current_assignment_flag": 0,
            })

df_candidates = pd.DataFrame(candidate_rows)
df = pd.concat([df, df_candidates], ignore_index=True)

# ── compute territory_demand_score ───────────────────────────────────────────
doc_norm = (df["doctor_count"] - df["doctor_count"].min()) / (
    df["doctor_count"].max() - df["doctor_count"].min()
)
target_norm = (df["sales_target"] - df["sales_target"].min()) / (
    df["sales_target"].max() - df["sales_target"].min()
)
df["territory_demand_score"] = (0.6 * doc_norm + 0.4 * target_norm).round(4)

# ── inject ~2 % missing values for realism ───────────────────────────────────
for col in ["monthly_sales", "doctor_count"]:
    mask = np.random.rand(len(df)) < 0.02
    df.loc[mask, col] = np.nan

# ── shuffle & save ───────────────────────────────────────────────────────────
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

os.makedirs("data", exist_ok=True)
output_path = "data/field_force_data.csv"
df.to_csv(output_path, index=False)

print(f"✅ Dataset saved to {output_path}")
print(f"   Total rows        : {len(df):,}")
print(f"   Unique reps       : {df['rep_id'].nunique()}")
print(f"   Unique regions    : {df['region'].nunique()}")
print(f"   Unique products   : {df['product'].nunique()}")
print(f"   Months covered    : {df['month'].nunique()}")
print(f"   Assigned rows (1) : {(df['current_assignment_flag'] == 1).sum():,}")
print(f"   Candidate rows (0): {(df['current_assignment_flag'] == 0).sum():,}")
print(f"   Missing values    : {df.isnull().sum().sum():,}")
print(f"\nSample:\n{df.head(10).to_string()}")
