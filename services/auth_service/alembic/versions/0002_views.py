"""Auth reporting views."""

from alembic import op

revision = "0002_views"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE VIEW auth.vw_user_directory AS
        SELECT id, email, phone, full_name, is_active, created_at FROM auth.users""")
    op.execute("""CREATE OR REPLACE VIEW auth.vw_role_assignments AS
        SELECT ur.user_id, u.email, r.code AS role_code
        FROM auth.user_roles ur JOIN auth.users u ON u.id = ur.user_id
        JOIN auth.roles r ON r.id = ur.role_id""")
    op.execute("""CREATE OR REPLACE VIEW auth.vw_active_users AS
        SELECT id, email, full_name, created_at FROM auth.users WHERE is_active""")
    op.execute("""CREATE OR REPLACE VIEW auth.vw_refresh_token_status AS
        SELECT id, user_id, expires_at, revoked,
               (NOT revoked AND expires_at > now()) AS is_valid
        FROM auth.refresh_tokens""")
    op.execute("""CREATE OR REPLACE VIEW auth.vw_user_role_summary AS
        SELECT u.id AS user_id, u.email, count(ur.role_id)::integer AS role_count,
               coalesce(string_agg(r.code, ',' ORDER BY r.code), '') AS roles
        FROM auth.users u LEFT JOIN auth.user_roles ur ON ur.user_id = u.id
        LEFT JOIN auth.roles r ON r.id = ur.role_id
        GROUP BY u.id, u.email""")


def downgrade() -> None:
    for name in ("vw_user_role_summary", "vw_refresh_token_status", "vw_active_users", "vw_role_assignments", "vw_user_directory"):
        op.execute(f"DROP VIEW IF EXISTS auth.{name}")
