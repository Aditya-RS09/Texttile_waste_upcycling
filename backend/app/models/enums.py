"""Enum values match the React app exactly (see flow/src/data/*.js),
so the API can return them as-is and the badges keep working."""

from enum import StrEnum

from sqlalchemy import Enum as SAEnum


def db_enum(enum_cls: type[StrEnum], name: str) -> SAEnum:
    # store the lowercase *value* ('picked_up'), not the Python member name
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
    )


class UserRole(StrEnum):
    seller = "seller"  # garment unit that posts scrap
    buyer = "buyer"    # bag / toy maker, artisan, student
    admin = "admin"    # verifies units, drives simulated delivery, handles refunds


class ListingStatus(StrEnum):
    draft = "draft"
    live = "live"
    reserved = "reserved"  # a buyer is paying right now (see listings.reserved_until)
    sold = "sold"
    withdrawn = "withdrawn"


class WeightClass(StrEnum):
    light = "Light"
    medium = "Medium"
    heavy = "Heavy"


class QualityGrade(StrEnum):
    a = "A"
    b = "B"
    c = "C"


class OrderStatus(StrEnum):
    placed = "placed"
    paid = "paid"
    picked_up = "picked_up"
    in_transit = "in_transit"
    delivered = "delivered"
    cancelled = "cancelled"
    refunded = "refunded"


class PaymentStatus(StrEnum):
    pending = "pending"
    paid = "paid"
    failed = "failed"
    refunded = "refunded"


class PayoutStatus(StrEnum):
    pending = "pending"
    settled = "settled"
