import enum

class OrderStatus(enum.Enum):
    PENDING = "PENDING"
    IN_PRODUCTION = "IN_PRODUCTION"
    READY = "READY"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"