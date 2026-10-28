from decimal import Decimal

from app.models import ReferencePrice
from app.services.pricing import profile_for, suggest_price


def test_profile_matching():
    assert profile_for("cotton").name == "Cotton"
    assert profile_for("  Cotton canvas ").name == "Cotton"           # contains a known fibre
    assert profile_for("cotton jersey knit").name == "Cotton jersey"  # longest match wins
    assert profile_for("Bamboo").name == "Other"


def test_price_without_ai_is_reference_times_grade(db_session):
    b = suggest_price(db_session, "Cotton", "B")
    assert (b.price_paise, b.low_paise, b.high_paise, b.adjusted) == (19500, 18000, 21000, False)

    a = suggest_price(db_session, "Cotton", "A")  # 195 x 1.15 = 224.25 -> nearest Rs 5
    assert a.price_paise == 22500


def test_reasonable_ai_price_and_range_are_kept(db_session):
    s = suggest_price(db_session, "Cotton", "A", 210, 200, 230)
    assert (s.price_paise, s.low_paise, s.high_paise, s.adjusted) == (21000, 20000, 23000, False)


def test_absurd_ai_prices_are_clamped(db_session):
    high = suggest_price(db_session, "Cotton", "A", 5000)  # cap 1.75 x 224.25 = 392.4 -> 390
    assert (high.price_paise, high.adjusted) == (39000, True)
    assert (high.low_paise, high.high_paise) == (36000, 42000)  # +/- 8%, not the AI's range

    low = suggest_price(db_session, "Cotton", "A", 10)  # floor 0.5 x 224.25 = 112.1 -> 110
    assert (low.price_paise, low.adjusted) == (11000, True)


def test_insane_ai_range_is_replaced(db_session):
    s = suggest_price(db_session, "Cotton", "B", 195, 250, 300)  # range doesn't contain the price
    assert (s.low_paise, s.high_paise) == (18000, 21000)


def test_reference_prices_table_overrides_defaults(db_session):
    db_session.add(ReferencePrice(
        fibre="Cotton", base_scrap_price_per_kg_paise=30000,
        new_fabric_price_per_kg_paise=0, co2_factor_kg_per_kg=Decimal("0"),
    ))
    db_session.commit()
    assert suggest_price(db_session, "cotton", "B").price_paise == 30000
