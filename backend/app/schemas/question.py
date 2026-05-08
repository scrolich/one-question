from pydantic import BaseModel
from datetime import date

class QuestionOut(BaseModel):
    id: str
    text: str
    scheduled_date: date
    class Config:
        from_attributes = True

class QuestionCreate(BaseModel):
    text: str
    scheduled_date: date
