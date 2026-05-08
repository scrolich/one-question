from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class LikeCreate(BaseModel):
    answer_id: str

class MatchOut(BaseModel):
    match_id: str
    other_user_name: str
    chat_expires_at: Optional[datetime]
    is_mutual: bool
    class Config:
        from_attributes = True

class MessageOut(BaseModel):
    id: str
    sender_id: str
    text: str
    created_at: datetime
    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    text: str
