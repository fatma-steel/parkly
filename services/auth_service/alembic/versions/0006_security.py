from alembic import op

revision = "0006_security"
down_revision = "0005_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE FUNCTION auth.fn_mask_email(p_email text)
        RETURNS text AS $$
        SELECT CASE WHEN p_email IS NULL OR position('@' IN p_email) = 0 THEN p_email
               ELSE left(p_email, 1) || repeat('*', greatest(length(split_part(p_email, '@', 1)) - 1, 3))
                    || '@' || split_part(p_email, '@', 2) END;
        $$ LANGUAGE sql IMMUTABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION auth.fn_mask_phone(p_phone text)
        RETURNS text AS $$
        SELECT CASE WHEN p_phone IS NULL THEN NULL
               ELSE repeat('*', greatest(length(p_phone) - 4, 0)) || right(p_phone, 4) END;
        $$ LANGUAGE sql IMMUTABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION auth.fn_mask_name(p_name text)
        RETURNS text AS $$
        SELECT string_agg(left(part, 1) || repeat('*', greatest(length(part) - 1, 0)), ' ')
        FROM unnest(string_to_array(p_name, ' ')) AS part;
        $$ LANGUAGE sql IMMUTABLE""")
    op.execute("""CREATE OR REPLACE VIEW auth.vw_users_masked AS
        SELECT id, auth.fn_mask_email(email) AS email, auth.fn_mask_phone(phone) AS phone,
               auth.fn_mask_name(full_name) AS full_name, is_active, created_at
        FROM auth.users""")

    op.execute("""DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'parkly_admin') THEN CREATE ROLE parkly_admin NOLOGIN; END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'parkly_operator') THEN CREATE ROLE parkly_operator NOLOGIN; END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'parkly_analyst') THEN CREATE ROLE parkly_analyst NOLOGIN; END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'admin_user') THEN CREATE ROLE admin_user LOGIN PASSWORD 'Admin123!' IN ROLE parkly_admin; END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'operator_user') THEN CREATE ROLE operator_user LOGIN PASSWORD 'Operator123!' IN ROLE parkly_operator; END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'analyst_user') THEN CREATE ROLE analyst_user LOGIN PASSWORD 'Analyst123!' IN ROLE parkly_analyst; END IF;
        END $$""")

    op.execute("REVOKE ALL ON ALL TABLES IN SCHEMA auth FROM PUBLIC")
    op.execute("GRANT USAGE ON SCHEMA auth TO parkly_admin, parkly_operator, parkly_analyst")

    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA auth TO parkly_admin")
    op.execute("GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth TO parkly_admin")
    op.execute("GRANT EXECUTE ON ALL PROCEDURES IN SCHEMA auth TO parkly_admin")

    op.execute("GRANT SELECT (id, full_name, is_active, created_at) ON auth.users TO parkly_operator")
    op.execute("GRANT SELECT ON auth.roles, auth.user_roles TO parkly_operator")
    op.execute("GRANT SELECT ON auth.vw_users_masked, auth.vw_role_assignments TO parkly_operator")

    op.execute("GRANT SELECT ON auth.vw_users_masked, auth.vw_user_role_summary TO parkly_analyst")


def downgrade() -> None:
    op.execute("REVOKE ALL ON ALL TABLES IN SCHEMA auth FROM parkly_admin, parkly_operator, parkly_analyst")
    op.execute("REVOKE ALL ON SCHEMA auth FROM parkly_admin, parkly_operator, parkly_analyst")
    op.execute("REVOKE ALL ON ALL FUNCTIONS IN SCHEMA auth FROM parkly_admin")
    op.execute("REVOKE ALL ON ALL PROCEDURES IN SCHEMA auth FROM parkly_admin")
    op.execute("DROP ROLE IF EXISTS admin_user")
    op.execute("DROP ROLE IF EXISTS operator_user")
    op.execute("DROP ROLE IF EXISTS analyst_user")
    op.execute("DROP ROLE IF EXISTS parkly_admin")
    op.execute("DROP ROLE IF EXISTS parkly_operator")
    op.execute("DROP ROLE IF EXISTS parkly_analyst")
    op.execute("DROP VIEW IF EXISTS auth.vw_users_masked")
    op.execute("DROP FUNCTION IF EXISTS auth.fn_mask_name(text)")
    op.execute("DROP FUNCTION IF EXISTS auth.fn_mask_phone(text)")
    op.execute("DROP FUNCTION IF EXISTS auth.fn_mask_email(text)")
