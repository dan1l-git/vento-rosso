class CarNotFoundError(Exception):
    """Raised when a car doesn't exist."""
    pass

class OptionAlreadyLinkedError(Exception):
    """Raised when a option is already linked to a trim."""
    pass

class OptionNotLinkedError(Exception):
    """Raised when trying to unlink an option that isn't linked to the trim."""
    pass

class TrimHasOrdersError(Exception):
    """Raised when trying to delete a trim that has real orders against it."""
    pass