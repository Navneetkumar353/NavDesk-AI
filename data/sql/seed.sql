-- ============================================================
-- HR & IT Helpdesk AI Agent
-- Synthetic database seed data
-- Company: Nexora Technologies
-- ============================================================

-- All employee records are fictional.
-- This script initializes the employee demonstration dataset.

BEGIN;

-- ============================================================
-- 1. Employee records
-- ============================================================

INSERT INTO employees (
    employee_id,
    name,
    email,
    department
)
VALUES
    ('E101', 'Aarav Sharma', 'aarav@example.com', 'Engineering'),
    ('E102', 'Priya Mehta', 'priya@example.com', 'Data Science'),
    ('E103', 'Rahul Verma', 'rahul@example.com', 'Finance'),
    ('E104', 'Ananya Rao', 'ananya@example.com', 'HR'),
    ('E105', 'Karan Patel', 'karan@example.com', 'IT'),
    ('E106', 'Sneha Reddy', 'sneha@example.com', 'Marketing'),
    ('E107', 'Arjun Nair', 'arjun@example.com', 'Operations'),
    ('E108', 'Kavya Singh', 'kavya@example.com', 'Engineering'),
    ('E109', 'Rohan Gupta', 'rohan@example.com', 'Sales'),
    ('E110', 'Meera Joshi', 'meera@example.com', 'Customer Support')
ON CONFLICT (employee_id) DO NOTHING;


-- ============================================================
-- 2. Employee leave balances
-- ============================================================

-- Standard annual leave entitlement: 20 days
-- Standard sick leave entitlement: 10 days

INSERT INTO leave_balances (
    employee_id,
    annual_entitled,
    annual_used,
    sick_entitled,
    sick_used
)
VALUES
    ('E101', 20, 5,  10, 2),
    ('E102', 20, 12, 10, 4),
    ('E103', 20, 8,  10, 1),
    ('E104', 20, 3,  10, 0),
    ('E105', 20, 15, 10, 6),
    ('E106', 20, 0,  10, 0),
    ('E107', 20, 20, 10, 10),
    ('E108', 20, 19, 10, 9),
    ('E109', 20, 10, 10, 5),
    ('E110', 20, 7,  10, 3)
ON CONFLICT (employee_id) DO NOTHING;

COMMIT;