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