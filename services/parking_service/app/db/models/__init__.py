from .parking import ParkingLot, ParkingSession, ParkingSpot, Reservation, Vehicle

ParkingSessionRecord = ParkingSession
ParkingReservationRecord = Reservation

__all__ = [
    "Vehicle",
    "ParkingLot",
    "ParkingSpot",
    "Reservation",
    "ParkingSession",
    "ParkingSessionRecord",
    "ParkingReservationRecord",
]
