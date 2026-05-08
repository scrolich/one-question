from pydantic import BaseModel, Field
from datetime import datetime

class AnswerCreate(BaseModel):
    question_id: str
    text: str = Field(min_length=1, max_length=300)

class AnswerFeedItem(BaseModel):
    answer_id: str
    text: str
    gender: str
    age: int
    created_at: datetime
