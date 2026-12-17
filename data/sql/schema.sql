-- ============================================================
-- HR & IT Helpdesk AI Agent
-- Database schema
-- Database: PostgreSQL
-- ============================================================

BEGIN;

-- ============================================================
-- Table 1: Employees
-- Stores basic employee information.
-- ============================================================

CREATE TABLE IF NOT EXISTS employees (
    employee_id VARCHAR(10) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    department VARCHAR(100) NOT NULL
);


-- ============================================================
-- Table 2: Leave Balances
-- Stores employee leave entitlement and usage
-- for the current leave period.
-- ============================================================

CREATE TABLE IF NOT EXISTS leave_balances (
    employee_id VARCHAR(10) PRIMARY KEY,

    annual_entitled INTEGER NOT NULL,
    annual_used INTEGER NOT NULL DEFAULT 0,

    sick_entitled INTEGER NOT NULL,
    sick_used INTEGER NOT NULL DEFAULT 0,

    CONSTRAINT fk_leave_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_annual_entitled
        CHECK (annual_entitled >= 0),

    CONSTRAINT chk_annual_used
        CHECK (
            annual_used >= 0
            AND annual_used <= annual_entitled
        ),

    CONSTRAINT chk_sick_entitled
        CHECK (sick_entitled >= 0),

    CONSTRAINT chk_sick_used
        CHECK (
            sick_used >= 0
            AND sick_used <= sick_entitled
        )
);

COMMIT;