"""Billing tables and payment/tariff constraints."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS billing")
    op.create_table(
        "tariffs",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("price_per_minute", sa.Numeric(12, 4), nullable=False, server_default="0"),
        sa.Column("price_per_kwh", sa.Numeric(12, 4), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="TRY"),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("code", name="uq_billing_tariffs_code"),
        sa.CheckConstraint("type IN ('PARKING','CHARGING')", name="ck_billing_tariffs_type"),
        sa.CheckConstraint("price_per_minute >= 0", name="ck_billing_tariffs_minute_nonnegative"),
        sa.CheckConstraint("price_per_kwh >= 0", name="ck_billing_tariffs_kwh_nonnegative"),
        sa.CheckConstraint("valid_to > valid_from", name="ck_billing_tariffs_validity"), schema="billing")
    op.create_table(
        "payments",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("session_type", sa.String(20), nullable=False),
        sa.Column("session_id", sa.String(36), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="TRY"),
        sa.Column("status", sa.String(30), nullable=False, server_default="PAID"),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("session_type", "session_id", name="uq_billing_payments_session"),
        sa.CheckConstraint("amount >= 0", name="ck_billing_payments_amount"),
        sa.CheckConstraint("session_type IN ('PARKING','CHARGING')", name="ck_billing_payments_session_type"),
        sa.CheckConstraint("status IN ('PENDING','PAID','FAILED','REFUNDED','CANCELLED')", name="ck_billing_payments_status"), schema="billing")
    op.create_table(
        "invoices",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("payment_id", sa.String(36), nullable=False),
        sa.Column("number", sa.String(60), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["payment_id"], ["billing.payments.id"], ondelete="CASCADE", name="fk_billing_invoices_payment"),
        sa.UniqueConstraint("number", name="uq_billing_invoices_number"),
        sa.UniqueConstraint("payment_id", name="uq_billing_invoices_payment"), schema="billing")


def downgrade() -> None:
    op.drop_table("invoices", schema="billing")
    op.drop_table("payments", schema="billing")
    op.drop_table("tariffs", schema="billing")
