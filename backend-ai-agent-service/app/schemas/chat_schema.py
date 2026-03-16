from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class Message(BaseModel):
    role: str
    content: str
    created_at: datetime

class MessageCreate(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    user_id: str = Field(..., example="user123")
    query: str = Field(..., example="What is the stock price of AAPL?")
    session_id: Optional[str] = Field(None, example="a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6")

class ChatResponse(BaseModel):
    answer: str
    session_id: str