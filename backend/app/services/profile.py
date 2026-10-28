"""Profile strength: the "Profile strength 78%" card and the "Complete profile" button.

Each role has a list of fields that matter to the other side of the market:
buyers need a unit's GST and pickup address to trust it; units (and matching)
need a buyer's interests. Score = filled fields / all fields, as a whole percent.
Works on the User model or on UserOut (same attribute names).
"""

SELLER_FIELDS = [
    ("name", "Unit name"),
    ("contact_person", "Contact person"),
    ("phone", "Phone"),
    ("city", "City"),
    ("state", "State"),
    ("business_type", "Type of unit"),
    ("gst", "GST number"),
    ("pickup_address", "Pickup address"),
]
BUYER_FIELDS = [
    ("name", "Name or brand"),
    ("contact_person", "Contact person"),
    ("phone", "Phone"),
    ("city", "City"),
    ("state", "State"),
    ("business_type", "What you make"),
    ("interests", "Fabric interests"),
]


def profile_status(user) -> tuple[int, list[str]]:
    """(score 0-100, labels of the missing fields)."""
    role = getattr(user.role, "value", user.role)
    fields = {"seller": SELLER_FIELDS, "buyer": BUYER_FIELDS}.get(role)
    if not fields:
        return 100, []  # admins have nothing to complete
    missing = [label for attr, label in fields if not getattr(user, attr, None)]
    return round(100 * (len(fields) - len(missing)) / len(fields)), missing
