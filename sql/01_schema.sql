-- MySQL 8.0 schema for the Manufacturing Production & Quality Analytics project
-- Run once:  CREATE DATABASE manufacturing_db;  USE manufacturing_db;  then execute this file.
-- (src/load_to_db.py also executes this file automatically when MFG_DB_URL points to MySQL.)

DROP VIEW IF EXISTS vw_production_enriched;
DROP VIEW IF EXISTS vw_machine_oee;
DROP TABLE IF EXISTS supplier_deliveries;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS fact_quality;
DROP TABLE IF EXISTS fact_downtime;
DROP TABLE IF EXISTS fact_production;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_suppliers;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS dim_machines;

CREATE TABLE dim_machines (
    machine_id   VARCHAR(5)  PRIMARY KEY,
    machine_name VARCHAR(50) NOT NULL,
    machine_type VARCHAR(30)
);

CREATE TABLE dim_products (
    product_id      VARCHAR(5)  PRIMARY KEY,
    product_name    VARCHAR(50) NOT NULL,
    ideal_cycle_sec INT         NOT NULL
);

CREATE TABLE dim_suppliers (
    supplier_id   VARCHAR(5)  PRIMARY KEY,
    supplier_name VARCHAR(60) NOT NULL
);

CREATE TABLE dim_date (
    date       DATE PRIMARY KEY,
    year       INT,
    month_no   INT,
    month      VARCHAR(7),
    month_name VARCHAR(10),
    week       VARCHAR(8),
    weekday    VARCHAR(10)
);

CREATE TABLE fact_production (
    production_id    VARCHAR(10) PRIMARY KEY,
    date             DATE        NOT NULL,
    month            VARCHAR(7),
    week             VARCHAR(8),
    shift            VARCHAR(10) NOT NULL,
    machine_id       VARCHAR(5)  NOT NULL,
    product_id       VARCHAR(5)  NOT NULL,
    planned_minutes  INT,
    downtime_minutes INT,
    run_minutes      INT,
    ideal_cycle_sec  INT,
    target_qty       INT,
    actual_qty       INT,
    FOREIGN KEY (machine_id) REFERENCES dim_machines(machine_id),
    FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    INDEX idx_prod_date (date),
    INDEX idx_prod_machine (machine_id)
);

CREATE TABLE fact_downtime (
    downtime_id      VARCHAR(10) PRIMARY KEY,
    date             DATE        NOT NULL,
    month            VARCHAR(7),
    week             VARCHAR(8),
    shift            VARCHAR(10),
    machine_id       VARCHAR(5)  NOT NULL,
    start_time       DATETIME,
    end_time         DATETIME,
    reason           VARCHAR(40),
    downtime_minutes INT,
    FOREIGN KEY (machine_id) REFERENCES dim_machines(machine_id),
    INDEX idx_dt_machine (machine_id)
);

CREATE TABLE fact_quality (
    batch_id      VARCHAR(10) PRIMARY KEY,
    date          DATE        NOT NULL,
    month         VARCHAR(7),
    week          VARCHAR(8),
    shift         VARCHAR(10),
    machine_id    VARCHAR(5)  NOT NULL,
    product_id    VARCHAR(5)  NOT NULL,
    inspected_qty INT,
    rejected_qty  INT,
    good_qty      INT,
    defect_type   VARCHAR(30),
    FOREIGN KEY (machine_id) REFERENCES dim_machines(machine_id),
    FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    INDEX idx_q_machine (machine_id)
);

CREATE TABLE inventory (
    material_id           VARCHAR(6)  PRIMARY KEY,
    material_name         VARCHAR(60) NOT NULL,
    supplier_id           VARCHAR(5),
    stock_qty             INT,
    reorder_level         INT,
    avg_daily_consumption DOUBLE,
    last_movement_date    DATE,
    FOREIGN KEY (supplier_id) REFERENCES dim_suppliers(supplier_id)
);

CREATE TABLE supplier_deliveries (
    po_number     VARCHAR(10) PRIMARY KEY,
    supplier_id   VARCHAR(5),
    material_id   VARCHAR(6),
    po_date       DATE,
    promised_date DATE,
    delivery_date DATE,
    qty_ordered   INT,
    qty_accepted  INT,
    delay_days    INT,
    on_time       TINYINT,
    FOREIGN KEY (supplier_id) REFERENCES dim_suppliers(supplier_id),
    FOREIGN KEY (material_id) REFERENCES inventory(material_id)
);
