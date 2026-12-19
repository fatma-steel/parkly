"""Billing fee calculation functions exposed as stored-procedure style APIs."""

from alembic import op

revision = "0003_procedures"
down_revision = "0002_views"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE FUNCTION billing.sp_calculate_parking_fee(
        p_started_at timestamptz, p_ended_at timestamptz, p_tariff_id text DEFAULT NULL)
        RETURNS numeric AS $$
        DECLARE v_tariff_id text; v_amount numeric;
        BEGIN
            v_tariff_id := p_tariff_id;
            IF v_tariff_id IS NULL THEN SELECT id INTO v_tariff_id FROM billing.tariffs
                WHERE type = 'PARKING' AND valid_from <= p_started_at AND valid_to > p_started_at
                ORDER BY valid_from DESC LIMIT 1; END IF;
            SELECT round(greatest(extract(epoch FROM (p_ended_at-p_started_at))/60, 0) * price_per_minute, 2)
            INTO v_amount FROM billing.tariffs WHERE id = v_tariff_id AND type = 'PARKING';
            RETURN v_amount;
        END; $$ LANGUAGE plpgsql STABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION billing.sp_calculate_charging_fee(
        p_kwh_used numeric, p_tariff_id text DEFAULT NULL, p_at_time timestamptz DEFAULT now())
        RETURNS numeric AS $$
        DECLARE v_tariff_id text; v_amount numeric;
        BEGIN
            v_tariff_id := p_tariff_id;
            IF v_tariff_id IS NULL THEN SELECT id INTO v_tariff_id FROM billing.tariffs
                WHERE type = 'CHARGING' AND valid_from <= p_at_time AND valid_to > p_at_time
                ORDER BY valid_from DESC LIMIT 1; END IF;
            SELECT round(greatest(p_kwh_used, 0) * price_per_kwh, 2)
            INTO v_amount FROM billing.tariffs WHERE id = v_tariff_id AND type = 'CHARGING';
            RETURN v_amount;
        END; $$ LANGUAGE plpgsql STABLE""")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS billing.sp_calculate_charging_fee(numeric,text,timestamptz)")
    op.execute("DROP FUNCTION IF EXISTS billing.sp_calculate_parking_fee(timestamptz,timestamptz,text)")
