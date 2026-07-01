from app import app
from database import db
from models import User, Car, Trim, OptionCategory, Option, TrimOption, CompatibilityRule, RuleType
from werkzeug.security import generate_password_hash

def seed_data():
    # app.app_context() потрібен, щоб SQLAlchemy знала, з яким додатком Flask вона працює
    with app.app_context():
        print("Очищення старої бази даних...")
        db.drop_all()
        db.create_all()

        print("Створення тестового адміністратора...")
        admin = User(
            email="admin@ventorosso.com",
            password_hash=generate_password_hash("admin123"),
            role="ADMIN",
            first_name="Admin",
            last_name="User"
        )
        db.session.add(admin)

        print("Створення автомобілів та комплектацій...")
        car_vento = Car(brand="Vento", model_name="Rosso V1", base_price=25000.00)
        db.session.add(car_vento)
        db.session.commit() # Робимо коміт, щоб отримати ID автомобіля

        trim_base = Trim(car_id=car_vento.id, name="Base", additional_cost=0.00)
        trim_sport = Trim(car_id=car_vento.id, name="Sport", additional_cost=3500.00)
        db.session.add_all([trim_base, trim_sport])

        print("Створення категорій та опцій...")
        cat_color = OptionCategory(name="Paint", ui_type="color_hex")
        cat_engine = OptionCategory(name="Engine", ui_type="hidden")
        db.session.add_all([cat_color, cat_engine])
        db.session.commit()

        opt_red = Option(category_id=cat_color.id, name="Cherry Red", base_price=500.00, hex_code="#FF0000")
        opt_v6 = Option(category_id=cat_engine.id, name="3.0L V6", base_price=2000.00)
        opt_v8 = Option(category_id=cat_engine.id, name="5.0L V8", base_price=5000.00)
        db.session.add_all([opt_red, opt_v6, opt_v8])
        db.session.commit()

        print("Налаштування зв'язків комплектацій та опцій...")
        # Базова комплектація отримує V6 за замовчуванням
        to_base_v6 = TrimOption(trim_id=trim_base.id, option_id=opt_v6.id, is_default=True)
        # Спортивна комплектація отримує V8 за замовчуванням
        to_sport_v8 = TrimOption(trim_id=trim_sport.id, option_id=opt_v8.id, is_default=True)
        db.session.add_all([to_base_v6, to_sport_v8])

        print("Додавання тестових правил (Rule Engine)...")
        # Правило: Двигун V8 ВИМАГАЄ червоний колір (просто для тестування логіки)
        rule1 = CompatibilityRule(
            car_id=car_vento.id,
            trigger_option_id=opt_v8.id,
            dependent_option_id=opt_red.id,
            rule_type=RuleType.REQUIRES
        )
        db.session.add(rule1)

        db.session.commit()
        print("✅ Успіх! Базу даних заповнено тестовими даними.")

if __name__ == "__main__":
    seed_data()