-- ===========================================================================
-- Field Force Performance & Territory Optimization System
-- Schema Definition
-- ===========================================================================

CREATE TABLE IF NOT EXISTS field_force_performance (
    row_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    rep_id                  VARCHAR(10)   NOT NULL,
    rep_name                VARCHAR(100)  NOT NULL,
    region                  VARCHAR(50)   NOT NULL,
    product                 VARCHAR(50)   NOT NULL,
    month                   VARCHAR(7)    NOT NULL,   -- 'YYYY-MM'
    monthly_sales           DECIMAL(12,2),
    sales_target            DECIMAL(12,2) NOT NULL,
    doctor_count            INTEGER,
    current_assignment_flag  TINYINT       NOT NULL DEFAULT 1,
    territory_demand_score  DECIMAL(6,4)
);

-- Indexes for analytical query performance
CREATE INDEX idx_rep        ON field_force_performance(rep_id);
CREATE INDEX idx_region     ON field_force_performance(region);
CREATE INDEX idx_product    ON field_force_performance(product);
CREATE INDEX idx_month      ON field_force_performance(month);
CREATE INDEX idx_assignment ON field_force_performance(current_assignment_flag);
