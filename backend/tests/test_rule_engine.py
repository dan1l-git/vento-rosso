from database import db
from models import Car, CompatibilityRule, Option, OptionCategory
from services.rule_engine import RuleEngine


def test_rule_engine_requires(app):
    """Tests whether the REQUIRES rule triggers correctly."""

    # 1. SETUP: Create a car and categories
    dummy_car = Car(brand="TestBrand", model_name="TestModel", base_price=10000)
    cat_engine = OptionCategory(name="Engines")
    cat_color = OptionCategory(name="Colors")

    db.session.add_all([dummy_car, cat_engine, cat_color])
    db.session.commit()  # Save to get their IDs

    # Create options, linking them to the newly created categories
    opt_engine = Option(name="V8 Engine", category_id=cat_engine.id, base_price=5000)
    opt_color = Option(name="Cherry Red", category_id=cat_color.id, base_price=500)
    db.session.add_all([opt_engine, opt_color])
    db.session.commit()

    rule = CompatibilityRule(
        car_id=dummy_car.id,
        trigger_option_id=opt_engine.id,
        dependent_option_id=opt_color.id,
        rule_type='REQUIRES'
    )
    db.session.add(rule)
    db.session.commit()

    # 2. ACT & ASSERT
    is_valid, errors = RuleEngine.validate_configuration([opt_engine.id])
    assert is_valid is False
    assert len(errors) == 1
    assert "вимагає обов'язкового додавання" in errors[0]

    is_valid_success, errors_success = RuleEngine.validate_configuration([opt_engine.id, opt_color.id])
    assert is_valid_success is True
    assert len(errors_success) == 0


def test_rule_engine_excludes(app):
    """Tests whether the EXCLUDES rule triggers correctly."""

    # 1. SETUP: Create a car and CATEGORIES
    dummy_car = Car(brand="TestBrand", model_name="TestModel", base_price=10000)
    cat_bumpers = OptionCategory(name="Bumpers")
    cat_exhaust = OptionCategory(name="Exhausts")

    db.session.add_all([dummy_car, cat_bumpers, cat_exhaust])
    db.session.commit()

    # Create options using the IDs of the new categories
    opt_base_bumper = Option(name="Base Bumper", category_id=cat_bumpers.id, base_price=0)
    opt_sport_exhaust = Option(name="Sport Exhaust", category_id=cat_exhaust.id, base_price=1000)
    db.session.add_all([opt_base_bumper, opt_sport_exhaust])
    db.session.commit()

    rule = CompatibilityRule(
        car_id=dummy_car.id,
        trigger_option_id=opt_sport_exhaust.id,
        dependent_option_id=opt_base_bumper.id,
        rule_type='EXCLUDES'
    )
    db.session.add(rule)
    db.session.commit()

    # 2. ACT & ASSERT
    is_valid, errors = RuleEngine.validate_configuration([opt_sport_exhaust.id, opt_base_bumper.id])
    assert is_valid is False
    assert len(errors) == 1
    assert "несумісна" in errors[0]