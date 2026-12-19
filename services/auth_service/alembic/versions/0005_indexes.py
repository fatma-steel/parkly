"""Auth lookup and lifecycle indexes."""

from alembic import op

revision = "0005_indexes"
down_revision = "0004_functions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_auth_users_created_at ON auth.users (created_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_auth_user_roles_role_user ON auth.user_roles (role_id, user_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_auth_refresh_tokens_user_created ON auth.refresh_tokens (user_id, expires_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_auth_refresh_tokens_active ON auth.refresh_tokens (user_id, revoked, expires_at)")


def downgrade() -> None:
    for name in ("ix_auth_refresh_tokens_active", "ix_auth_refresh_tokens_user_created", "ix_auth_user_roles_role_user", "ix_auth_users_created_at"):
        op.execute(f"DROP INDEX IF EXISTS auth.{name}")
