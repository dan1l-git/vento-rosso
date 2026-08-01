from pydantic import BaseModel
from enums.role import Role

class RegisterRequest(BaseModel):
    email: str
    password: str
    first_name: str
    last_name: str
    phone: str

class LoginRequest(BaseModel):
    email: str
    password: str

class CreateUserRequest(BaseModel):
    email: str
    password: str
    role: Role
    first_name: str
    last_name: str

class CheckEmailRequest(BaseModel):
    email: str