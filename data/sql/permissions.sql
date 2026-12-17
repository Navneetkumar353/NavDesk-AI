-- ============================================================
-- HR & IT Helpdesk AI Agent
-- Restricted application database permissions
-- ============================================================

-- Read application credentials from environment variables.
\getenv app_user APP_DB_USER
\getenv app_password APP_DB_PASSWORD

BEGIN;

-- Create the application role during initial database setup.
CREATE ROLE :"app_user"
    LOGIN
    PASSWORD :'app_password'
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION;

-- Allow access to the public schema.
GRANT USAGE ON SCHEMA public TO :"app_user";

-- Allow access only to required employee columns.
GRANT SELECT (
    employee_id,
    department
)
ON TABLE employees
TO :"app_user";

-- Allow read-only access to leave balances.
GRANT SELECT
ON TABLE leave_balances
TO :"app_user";

COMMIT;