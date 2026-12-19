"""Billing reporting views."""

from alembic import op

revision = "0002_views"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE VIEW billing.vw_daily_revenue AS
        SELECT COALESCE(paid_at, now())::date AS revenue_date, session_type,
               count(*)::integer AS payment_count, round(coalesce(sum(amount), 0)::numeric, 2) AS total_revenue, currency
        FROM billing.payments WHERE status = 'PAID'
        GROUP BY COALESCE(paid_at, now())::date, session_type, currency""")
    op.execute("""CREATE OR REPLACE VIEW billing.vw_revenue_by_type AS
        SELECT session_type, count(*)::integer AS payment_count,
               round(coalesce(sum(amount), 0)::numeric, 2) AS total_revenue, currency
        FROM billing.payments WHERE status = 'PAID' GROUP BY session_type, currency""")
    op.execute("""CREATE OR REPLACE VIEW billing.vw_unpaid_payments AS
        SELECT id, user_id, session_type, session_id, amount, currency, status, paid_at
        FROM billing.payments WHERE status IN ('PENDING','FAILED')""")
    op.execute("""CREATE OR REPLACE VIEW billing.vw_tariff_history AS
        SELECT id, code, type, price_per_minute, price_per_kwh, currency, valid_from, valid_to
        FROM billing.tariffs ORDER BY type, valid_from DESC""")
    op.execute("""CREATE OR REPLACE VIEW billing.vw_monthly_summary AS
        SELECT date_trunc('month', COALESCE(paid_at, now()))::date AS month,
               count(*)::integer AS payment_count, round(coalesce(sum(amount), 0)::numeric, 2) AS total_revenue, currency
        FROM billing.payments WHERE status = 'PAID'
        GROUP BY date_trunc('month', COALESCE(paid_at, now()))::date, currency""")


def downgrade() -> None:
    for name in ("vw_monthly_summary", "vw_tariff_history", "vw_unpaid_payments", "vw_revenue_by_type", "vw_daily_revenue"):
        op.execute(f"DROP VIEW IF EXISTS billing.{name}")
