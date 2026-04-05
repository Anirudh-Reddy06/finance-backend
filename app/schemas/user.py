from pydantic import BaseModel, ConfigDict


class UserBase(BaseModel):
    email: str
    role: str
    is_active: bool = True


class UserCreate(UserBase):
    password: str


class UserRoleUpdate(BaseModel):
    new_role: str


class UserResponse(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
