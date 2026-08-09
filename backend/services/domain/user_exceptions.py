class EmailAlreadyExistsError(Exception):
    """Raised when registering with an email that's already taken."""
    pass

class InvalidCredentialsError(Exception):
    """Raised when login credentials don't match a user."""
    pass

class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is missing, unknown, expired, or already rotated."""
    pass

class UserNotFoundError(Exception):
    """Raised when a user doesn't exist."""
    pass

class CannotDeleteSelfError(Exception):
    """Raised when an admin tries to delete their own account."""
    pass

class LastAdminError(Exception):
    """Raised when deleting a user would leave the system with no admins."""
    pass
