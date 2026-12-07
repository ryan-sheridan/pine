from datetime import datetime

from pydantic import BaseModel


class SignupIn(BaseModel):
    email: str
    password: str
    confirm: str


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    created_at: datetime


class AuthOut(BaseModel):
    token: str
    user: UserOut
