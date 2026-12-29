from pydantic import BaseModel, Field


# --- 认证相关 ---
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=20)
    password: str = Field(min_length=6, max_length=32)


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    created_at: str | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ChatRequest(BaseModel):
    message: str
    image_url: str | None = None
    thread_id: str


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    image_url: str | None = None
    created_at: str | None = None
