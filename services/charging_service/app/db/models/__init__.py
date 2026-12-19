from .charging import Charger, ChargingSession, ChargingStation, Reservation

ChargerRecord = Charger
ChargingReservationRecord = Reservation
ChargingSessionRecord = ChargingSession

__all__ = [
    "ChargingStation",
    "Charger",
    "Reservation",
    "ChargingSession",
    "ChargerRecord",
    "ChargingReservationRecord",
    "ChargingSessionRecord",
]
