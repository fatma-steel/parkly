"""Auth query functions."""

from alembic import op

revision = "0004_functions"
down_revision = "0003_procedures"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE FUNCTION auth.fn_user_has_role(p_user_id text, p_role_code text)
        RETURNS boolean AS $$
        SELECT EXISTS (SELECT 1 FROM auth.user_roles ur JOIN auth.roles r ON r.id = ur.role_id
                       WHERE ur.user_id = p_user_id AND r.code = upper(p_role_code));
        $$ LANGUAGE sql STABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION auth.fn_refresh_token_valid(p_token_hash text)
        RETURNS boolean AS $$
        SELECT EXISTS (SELECT 1 FROM auth.refresh_tokens
                       WHERE token_hash = p_token_hash AND NOT revoked AND expires_at > now());
        $$ LANGUAGE sql STABLE""")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS auth.fn_refresh_token_valid(text)")
    op.execute("DROP FUNCTION IF EXISTS auth.fn_user_has_role(text,text)")
