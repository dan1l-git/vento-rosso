class RuleNotFoundError(Exception):
    """Raised when a compatibility rule doesn't exist."""
    pass

class InvalidRuleError(Exception):
    """Raised when a rule's options are invalid for the target car."""
    pass

class DuplicateRuleError(Exception):
    """Raised when the same trigger/dependent/type combination already exists."""
    pass