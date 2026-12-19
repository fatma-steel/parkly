"""Billing tariff and payment status functions."""

from alembic import op

revision = "0004_functions"
down_revision = "0003_procedures"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE FUNCTION billing.fn_active_tariff(p_type text, p_at_time timestamptz)
        RETURNS text AS $$
        SELECT id FROM billing.tariffs WHERE type = upper(p_type) AND valid_from <= p_at_time AND valid_to > p_at_time
        ORDER BY valid_from DESC LIMIT 1;
        $$ LANGUAGE sql STABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION billing.fn_payment_status(p_payment_id text)
        RETURNS text AS $$ SELECT status FROM billing.payments WHERE id = p_payment_id; $$ LANGUAGE sql STABLE""")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS billing.fn_payment_status(text)")
    op.execute("DROP FUNCTION IF EXISTS billing.fn_active_tariff(text,timestamptz)")
