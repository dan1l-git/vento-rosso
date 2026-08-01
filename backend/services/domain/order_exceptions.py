class InvalidConfigurationError(Exception):
    """Raised when an invalid configuration is provided."""
    pass

class OrderNotFoundError(Exception):
    """Raised when an order doesn't exist."""
    pass

class UserNotFoundError(Exception):
    """Raised when the authenticated user cannot be found while creating an order."""
    pass
