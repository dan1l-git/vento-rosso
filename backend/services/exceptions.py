class EmailAlreadyExistsError(Exception):
    """Raised when registering with an email that's already taken."""
    pass

class InvalidCredentialsError(Exception):
    """Raised when login credentials don't match a user."""
    pass

class CarNotFoundError(Exception):
    """Raised when a car doesn't exist."""
    pass

class OptionAlreadyLinkedError(Exception):
    """Raised when a option is already linked to a trim."""
    pass

class InvalidConfigurationError(Exception):
    """Raised when an invalid configuration is provided."""
    pass

class OrderNotFoundError(Exception):
    """Raised when an order doesn't exist."""
    pass