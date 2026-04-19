"""
Bonus: Streamlit Interactive Dashboard
=======================================
Run with: streamlit run streamlit_app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Field Force Optimization Dashboard",
    page_icon="📊",
    layout="wide",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px; border-radius: 12px; color: white; text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .metric-card h2 { margin: 0; font-size: 2rem; }
    .metric-card p { margin: 5px 0 0; font-size: 0.9rem; opacity: 0.85; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        background-color: #1e1e2e; border-radius: 8px; color: white; padding: 8px 20px;
    }
</style>
""", unsafe_allow_html=True)

# ── Load data ────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    proc = pd.read_csv("data/processed_data.csv")
    rep_agg = pd.read_csv("data/rep_aggregates.csv")
    region_sum = pd.read_csv("data/region_summary.csv")
    opt = pd.read_csv("data/optimized_assignments.csv")
    eval_res = pd.read_csv("data/evaluation_results.csv")
    return proc, rep_agg, region_sum, opt, eval_res

proc, rep_agg, region_sum, opt_df, eval_df = load_data()

# ── Sidebar filters ─────────────────────────────────────────────────────────
st.sidebar.title("🔍 Filters")
regions = st.sidebar.multiselect(
    "Region", options=sorted(proc["region"].unique()), default=sorted(proc["region"].unique())
)
products = st.sidebar.multiselect(
    "Product", options=sorted(proc["product"].unique()), default=sorted(proc["product"].unique())
)

# Filter main data
filtered = proc[
    (proc["region"].isin(regions))
    & (proc["product"].isin(products))
    & (proc["current_assignment_flag"] == 1)
]

# ── Title ────────────────────────────────────────────────────────────────────
st.title("📊 Field Force Performance & Territory Optimization")
st.caption("End-to-end analytics system — synthetic data → optimization → insights")

# ── KPI Row ──────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
total_sales = filtered["monthly_sales"].sum()
avg_achievement = (
    filtered["monthly_sales"].sum() / filtered["sales_target"].sum() * 100
    if filtered["sales_target"].sum() > 0 else 0
)
workload_red = eval_df[eval_df["metric"] == "Workload Variance Reduction %"]["value"].values
workload_red_val = workload_red[0] if len(workload_red) > 0 else 0
reassigned = opt_df["reassigned"].sum()

col1.metric("💰 Total Sales", f"${total_sales / 1e6:.1f}M")
col2.metric("🎯 Avg Achievement", f"{avg_achievement:.1f}%")
col3.metric("⚖️ Workload Var. Reduction", f"{workload_red_val:.1f}%")
col4.metric("🔄 Reps Reassigned", f"{reassigned}")

# ── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Regional Performance",
    "🔄 Before vs. After",
    "👥 Rep Analysis",
    "📋 Evaluation Summary",
])

# ── Tab 1: Regional Performance ──────────────────────────────────────────────
with tab1:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Achievement % by Region")
        reg_perf = filtered.groupby("region").agg(
            total_sales=("monthly_sales", "sum"),
            total_target=("sales_target", "sum"),
        ).reset_index()
        reg_perf["achievement"] = (reg_perf["total_sales"] / reg_perf["total_target"] * 100).round(1)
        fig = px.bar(
            reg_perf.sort_values("achievement"),
            x="achievement", y="region", orientation="h",
            color="achievement",
            color_continuous_scale=["#ef4444", "#f59e0b", "#22c55e"],
            labels={"achievement": "Achievement %", "region": ""},
        )
        fig.update_layout(height=350, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Monthly Sales Trend")
        monthly = filtered.groupby(["month", "region"])["monthly_sales"].sum().reset_index()
        fig = px.line(
            monthly, x="month", y="monthly_sales", color="region",
            labels={"monthly_sales": "Sales ($)", "month": "Month"},
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Product × Region Heatmap")
    pivot = filtered.pivot_table(
        values="monthly_sales", index="product", columns="region", aggfunc="sum"
    ).fillna(0)
    fig = px.imshow(
        pivot, text_auto=".0f", aspect="auto",
        color_continuous_scale="Viridis",
        labels={"color": "Sales ($)"},
    )
    fig.update_layout(height=350)
    st.plotly_chart(fig, use_container_width=True)

# ── Tab 2: Before vs. After ─────────────────────────────────────────────────
with tab2:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Rep Count by Region")
        before = rep_agg["region"].value_counts().reset_index()
        before.columns = ["region", "count"]
        before["type"] = "Before"
        after = opt_df["optimized_region"].value_counts().reset_index()
        after.columns = ["region", "count"]
        after["type"] = "After"
        comp = pd.concat([before, after])
        fig = px.bar(
            comp, x="region", y="count", color="type", barmode="group",
            color_discrete_map={"Before": "#6366f1", "After": "#22c55e"},
            labels={"count": "# Reps", "region": ""},
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Workload Distribution")
        wl_before = rep_agg.groupby("region")["avg_doctor_count"].sum().reset_index()
        wl_before.columns = ["region", "workload"]
        wl_before["type"] = "Before"
        wl_after = opt_df.groupby("optimized_region")["avg_doctor_count"].sum().reset_index()
        wl_after.columns = ["region", "workload"]
        wl_after["type"] = "After"
        wl = pd.concat([wl_before, wl_after])
        fig = px.bar(
            wl, x="region", y="workload", color="type", barmode="group",
            color_discrete_map={"Before": "#f59e0b", "After": "#06b6d4"},
            labels={"workload": "Total Doctor Count", "region": ""},
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Reassigned Reps Detail")
    reassigned_reps = opt_df[opt_df["reassigned"] == 1][
        ["rep_id", "rep_name", "original_region", "optimized_region",
         "avg_performance", "achievement_pct", "total_sales"]
    ].sort_values("total_sales", ascending=False)
    st.dataframe(reassigned_reps, use_container_width=True, height=300)

# ── Tab 3: Rep Analysis ─────────────────────────────────────────────────────
with tab3:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Performance vs. Workload")
        fig = px.scatter(
            rep_agg, x="avg_workload", y="avg_performance",
            color="region", size="total_sales",
            hover_data=["rep_id", "rep_name", "achievement_pct"],
            labels={"avg_workload": "Workload Index", "avg_performance": "Perf Score"},
        )
        fig.add_hline(y=1.0, line_dash="dash", line_color="gray", annotation_text="Target")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Achievement Distribution")
        fig = px.histogram(
            rep_agg, x="achievement_pct", color="region",
            nbins=30, barmode="stack",
            labels={"achievement_pct": "Achievement %"},
        )
        fig.add_vline(x=100, line_dash="dash", line_color="red", annotation_text="100%")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("🏆 Top 10 Reps")
        top10 = rep_agg.nlargest(10, "total_sales")[
            ["rep_id", "rep_name", "region", "total_sales", "achievement_pct"]
        ]
        st.dataframe(top10, use_container_width=True)

    with c2:
        st.subheader("⚠️ Bottom 10 Reps")
        bottom10 = rep_agg.nsmallest(10, "total_sales")[
            ["rep_id", "rep_name", "region", "total_sales", "achievement_pct"]
        ]
        st.dataframe(bottom10, use_container_width=True)

# ── Tab 4: Evaluation Summary ───────────────────────────────────────────────
with tab4:
    st.subheader("📊 Optimization Evaluation Results")

    c1, c2 = st.columns(2)
    with c1:
        st.dataframe(eval_df, use_container_width=True, height=400)

    with c2:
        st.subheader("Key Improvements")
        improvement_metrics = eval_df[eval_df["metric"].str.contains("Reduction|Improvement", case=False)]
        for _, row in improvement_metrics.iterrows():
            val = row["value"]
            icon = "✅" if val > 0 else "⚠️"
            st.markdown(f"{icon} **{row['metric']}**: `{val}`")

    st.divider()
    st.subheader("💡 Recommendations for Future Improvements")
    st.markdown("""
    1. **Real-Time Data Integration** — Connect to CRM (Salesforce/Veeva) for live rep performance feeds
    2. **ML-Based Forecasting** — Use time-series models (Prophet, ARIMA) to predict territory demand
    3. **Dynamic Re-Optimization** — Schedule quarterly re-optimization runs with updated data
    4. **Attrition Risk Model** — Predict rep churn to proactively adjust territory assignments
    5. **Route Optimization** — Add TSP/VRP solver for daily visit planning within territories
    6. **A/B Testing** — Compare optimized vs. control territories to measure real-world impact
    7. **Automated Reporting** — CI/CD pipeline to auto-generate and email dashboards
    """)
