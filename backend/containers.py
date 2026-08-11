from dependency_injector import containers, providers

from database import db
from repositories.car_repository import CarRepository
from repositories.trim_repository import TrimRepository
from repositories.option_repository import OptionRepository
from repositories.car_image_repository import CarImageRepository
from repositories.user_repository import UserRepository
from repositories.order_repository import OrderRepository
from repositories.session_repository import SessionRepository
from repositories.rule_repository import RuleRepository

from services.domain.car_service import CarService
from services.domain.rule_service import RuleService
from services.domain.user_service import UserService
from services.domain.order_service import OrderService
from services.domain.option_service import OptionService

class Container(containers.DeclarativeContainer):
    wiring_config = containers.WiringConfiguration(
        modules=[
            "routes.cars",
            "routes.users",
            "routes.options",
            "routes.orders",
            "routes.rules",
        ]
    )

    socketio = providers.Dependency()
    notify_task = providers.Dependency()
    pdf_task = providers.Dependency()
    telegram_task = providers.Dependency()
    email_task = providers.Dependency()

    db_session = providers.Object(db.session)

    car_repository = providers.Singleton(CarRepository, session=db_session)
    trim_repository = providers.Singleton(TrimRepository, session=db_session)
    option_repository = providers.Singleton(OptionRepository, session=db_session)
    car_image_repository = providers.Singleton(CarImageRepository, session=db_session)
    user_repository = providers.Singleton(UserRepository, session=db_session)
    order_repository = providers.Singleton(OrderRepository, session=db_session)
    session_repository = providers.Singleton(SessionRepository, session=db_session)
    rule_repository = providers.Singleton(RuleRepository, session=db_session)

    car_service = providers.Factory(
        CarService,
        car_repository=car_repository,
        trim_repository=trim_repository,
        car_image_repository=car_image_repository,
    )

    user_service = providers.Factory(
        UserService,
        user_repository=user_repository,
        session_repository=session_repository,
    )

    order_service = providers.Factory(
        OrderService,
        order_repository=order_repository,
        user_repository=user_repository,
        socketio=socketio,
        notify_task=notify_task,
        pdf_task=pdf_task,
        telegram_task=telegram_task,
        email_task=email_task,
    )

    option_service = providers.Factory(
        OptionService,
        option_repository=option_repository,
    )

    rule_service = providers.Factory(
        RuleService,
        rule_repository=rule_repository,
        car_repository=car_repository,
    )