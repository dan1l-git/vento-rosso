class CarNotFoundError(Exception):
    """Raised when a car doesn't exist."""
    pass

class OptionAlreadyLinkedError(Exception):
    """Raised when a option is already linked to a trim."""
    pass
