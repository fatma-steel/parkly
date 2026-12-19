"""Auth procedures used by administrative workflows."""

from alembic import op

revision = "0003_procedures"
down_revision = "0002_views"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE PROCEDURE auth.sp_assign_default_driver(p_user_id text)
        LANGUAGE plpgsql AS $$
        DECLARE v_role_id text;
        BEGIN
            SELECT id INTO v_role_id FROM auth.roles WHERE code = 'DRIVER';
            IF v_role_id IS NULL THEN RAISE EXCEPTION 'DRIVER role not found'; END IF;
            INSERT INTO auth.user_roles(user_id, role_id) VALUES (p_user_id, v_role_id)
            ON CONFLICT (user_id, role_id) DO NOTHING;
        END; $$""")
    op.execute("""CREATE OR REPLACE PROCEDURE auth.sp_revoke_refresh_token(p_token_id text)
        LANGUAGE plpgsql AS $$
        BEGIN
            UPDATE auth.refresh_tokens SET revoked = true WHERE id = p_token_id;
        END; $$""")


def downgrade() -> None:
    op.execute("DROP PROCEDURE IF EXISTS auth.sp_revoke_refresh_token(text)")
    op.execute("DROP PROCEDURE IF EXISTS auth.sp_assign_default_driver(text)")
