"""Billing query and idempotency indexes."""

from alembic import op

revision = "0005_indexes"
down_revision = "0004_functions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_billing_tariffs_type_validity ON billing.tariffs (type, valid_from, valid_to)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_billing_payments_user_paid ON billing.payments (user_id, paid_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_billing_payments_session_lookup ON billing.payments (session_type, session_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_billing_payments_status_paid ON billing.payments (status, paid_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_billing_invoices_payment_issued ON billing.invoices (payment_id, issued_at)")


def downgrade() -> None:
    for name in ("ix_billing_invoices_payment_issued", "ix_billing_payments_status_paid", "ix_billing_payments_session_lookup", "ix_billing_payments_user_paid", "ix_billing_tariffs_type_validity"):
        op.execute(f"DROP INDEX IF EXISTS billing.{name}")
