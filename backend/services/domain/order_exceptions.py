class InvalidConfigurationError(Exception):
    """Raised when an invalid configuration is provided."""
    pass

class OrderNotFoundError(Exception):
    """Raised when an order doesn't exist."""
    pass
