class OptionNotFoundError(Exception):
    """Raised when an option doesn't exist."""
    pass

class OptionInUseError(Exception):
    """Raised when trying to delete an option that's referenced by real orders."""
    pass

class CategoryNotFoundError(Exception):
    """Raised when a category doesn't exist."""
    pass

class CategoryInUseError(Exception):
    """Raised when trying to delete a category that still has options in it."""
    pass