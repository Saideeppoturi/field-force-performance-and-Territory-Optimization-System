-- ===========================================================================
-- Field Force Performance & Territory Optimization System
-- Analytical Queries
-- ===========================================================================
-- All queries assume the table `field_force_performance` has been loaded
-- with data from `data/field_force_data.csv`.
-- Only currently-assigned rows (current_assignment_flag = 1) are analysed
-- unless stated otherwise.
-- ===========================================================================


-- ═══════════════════════════════════════════════════════════════════════════
-- 1. AGGREGATE SALES BY REP AND REGION
-- ═══════════════════════════════════════════════════════════════════════════
-- Summary: total and average monthly sales per rep within their assigned
--          region, across all products and months.

SELECT
    rep_id,
    rep_name,
    region,
    COUNT(*)                        AS record_count,
    SUM(monthly_sales)              AS total_sales,
    ROUND(AVG(monthly_sales), 2)    AS avg_monthly_sales,
    SUM(sales_target)               AS total_target
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY rep_id, rep_name, region
ORDER BY region, total_sales DESC;


-- ═══════════════════════════════════════════════════════════════════════════
-- 2a. ACHIEVEMENT % PER REP
-- ═══════════════════════════════════════════════════════════════════════════
-- Achievement = (total actual sales / total target) × 100

SELECT
    rep_id,
    rep_name,
    region,
    SUM(monthly_sales)                                    AS total_sales,
    SUM(sales_target)                                     AS total_target,
    ROUND(SUM(monthly_sales) * 100.0 / SUM(sales_target), 2) AS achievement_pct
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY rep_id, rep_name, region
ORDER BY achievement_pct DESC;


-- ═══════════════════════════════════════════════════════════════════════════
-- 2b. AVERAGE SALES PER REGION
-- ═══════════════════════════════════════════════════════════════════════════

SELECT
    region,
    COUNT(DISTINCT rep_id)              AS rep_count,
    ROUND(AVG(monthly_sales), 2)       AS avg_monthly_sales,
    ROUND(SUM(monthly_sales), 2)       AS total_sales,
    ROUND(SUM(sales_target), 2)        AS total_target,
    ROUND(SUM(monthly_sales) * 100.0
          / SUM(sales_target), 2)       AS region_achievement_pct
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY region
ORDER BY region_achievement_pct ASC;


-- ═══════════════════════════════════════════════════════════════════════════
-- 3a. UNDERPERFORMING TERRITORIES (achievement < 80 %)
-- ═══════════════════════════════════════════════════════════════════════════

SELECT
    region,
    COUNT(DISTINCT rep_id)                                 AS rep_count,
    ROUND(SUM(monthly_sales) * 100.0 / SUM(sales_target), 2) AS achievement_pct,
    ROUND(AVG(monthly_sales), 2)                           AS avg_sales,
    ROUND(AVG(doctor_count), 2)                            AS avg_doctor_count
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY region
HAVING achievement_pct < 80
ORDER BY achievement_pct ASC;


-- ═══════════════════════════════════════════════════════════════════════════
-- 3b. OVERLOADED REPS (doctor_count above 90th percentile)
-- ═══════════════════════════════════════════════════════════════════════════
-- Step 1: compute the 90th-percentile threshold across all assigned rows.
-- Step 2: find reps whose average doctor_count exceeds that threshold.

WITH p90 AS (
    SELECT doctor_count AS threshold
    FROM field_force_performance
    WHERE current_assignment_flag = 1
      AND doctor_count IS NOT NULL
    ORDER BY doctor_count
    LIMIT 1
    OFFSET (
        SELECT CAST(COUNT(*) * 0.9 AS INTEGER)
        FROM field_force_performance
        WHERE current_assignment_flag = 1
          AND doctor_count IS NOT NULL
    )
)
SELECT
    f.rep_id,
    f.rep_name,
    f.region,
    ROUND(AVG(f.doctor_count), 0)  AS avg_doctor_count,
    p90.threshold                  AS p90_threshold
FROM field_force_performance f
CROSS JOIN p90
WHERE f.current_assignment_flag = 1
  AND f.doctor_count IS NOT NULL
GROUP BY f.rep_id, f.rep_name, f.region
HAVING avg_doctor_count > p90.threshold
ORDER BY avg_doctor_count DESC;


-- ═══════════════════════════════════════════════════════════════════════════
-- 4a. TOP 10 PERFORMERS (by total sales)
-- ═══════════════════════════════════════════════════════════════════════════

SELECT
    rep_id,
    rep_name,
    region,
    SUM(monthly_sales) AS total_sales,
    ROUND(SUM(monthly_sales) * 100.0 / SUM(sales_target), 2) AS achievement_pct
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY rep_id, rep_name, region
ORDER BY total_sales DESC
LIMIT 10;


-- ═══════════════════════════════════════════════════════════════════════════
-- 4b. BOTTOM 10 PERFORMERS (by total sales)
-- ═══════════════════════════════════════════════════════════════════════════

SELECT
    rep_id,
    rep_name,
    region,
    SUM(monthly_sales) AS total_sales,
    ROUND(SUM(monthly_sales) * 100.0 / SUM(sales_target), 2) AS achievement_pct
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY rep_id, rep_name, region
ORDER BY total_sales ASC
LIMIT 10;


-- ═══════════════════════════════════════════════════════════════════════════
-- BONUS: MONTHLY SALES TREND BY REGION
-- ═══════════════════════════════════════════════════════════════════════════

SELECT
    region,
    month,
    COUNT(DISTINCT rep_id)          AS active_reps,
    ROUND(SUM(monthly_sales), 2)   AS total_sales,
    ROUND(AVG(monthly_sales), 2)   AS avg_sales
FROM field_force_performance
WHERE current_assignment_flag = 1
  AND monthly_sales IS NOT NULL
GROUP BY region, month
ORDER BY region, month;
