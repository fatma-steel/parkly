"""SQLAlchemy models for tariffs, payments and invoices."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from services.billing_service.app.db.base import Base


class Tariff(Base):
    __tablename__ = "tariffs"
    __table_args__ = (
        UniqueConstraint("code", name="uq_billing_tariffs_code"),
        CheckConstraint("type IN ('PARKING','CHARGING')", name="ck_billing_tariffs_type"),
        CheckConstraint("price_per_minute >= 0", name="ck_billing_tariffs_minute_nonnegative"),
        CheckConstraint("price_per_kwh >= 0", name="ck_billing_tariffs_kwh_nonnegative"),
        CheckConstraint("valid_to > valid_from", name="ck_billing_tariffs_validity"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    price_per_minute: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False, default=0)
    price_per_kwh: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="TRY", server_default="TRY")
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("session_type", "session_id", name="uq_billing_payments_session"),
        CheckConstraint("amount >= 0", name="ck_billing_payments_amount"),
        CheckConstraint(
            "session_type IN ('PARKING','CHARGING')",
            name="ck_billing_payments_session_type",
        ),
        CheckConstraint(
            "status IN ('PENDING','PAID','FAILED','REFUNDED','CANCELLED')",
            name="ck_billing_payments_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    session_type: Mapped[str] = mapped_column(String(20), nullable=False)
    session_id: Mapped[str] = mapped_column(String(36), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="TRY", server_default="TRY")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PAID", server_default="PAID")
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint("number", name="uq_billing_invoices_number"),
        UniqueConstraint("payment_id", name="uq_billing_invoices_payment"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    payment_id: Mapped[str] = mapped_column(
        ForeignKey("billing.payments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    number: Mapped[str] = mapped_column(String(60), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
