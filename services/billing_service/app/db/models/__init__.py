from .billing import Invoice, Payment, Tariff

TariffRecord = Tariff
PaymentRecord = Payment

__all__ = ["Tariff", "Payment", "Invoice", "TariffRecord", "PaymentRecord"]
