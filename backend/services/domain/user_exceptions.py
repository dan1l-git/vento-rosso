class EmailAlreadyExistsError(Exception):
    """Raised when registering with an email that's already taken."""
    pass

class InvalidCredentialsError(Exception):
    """Raised when login credentials don't match a user."""
    pass

class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is missing, unknown, expired, or already rotated."""
    pass
