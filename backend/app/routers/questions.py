from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import date
from app.database import get_db
from app.models.question import Question
from app.schemas.question import QuestionOut, QuestionCreate
from app.utils.security import get_current_user
from app.models.user import User

router = APIRouter(prefix="/questions", tags=["questions"])

@router.get("/today", response_model=QuestionOut)
async def get_today_question(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Question).where(Question.scheduled_date == date.today()))
    question = result.scalar_one_or_none()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Вопрос на сегодня ещё не добавлен")
    return QuestionOut.model_validate(question)

@router.post("/", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
async def create_question(data: QuestionCreate, db: AsyncSession = Depends(get_db)):
    question = Question(text=data.text, scheduled_date=data.scheduled_date)
    db.add(question)
    await db.commit()
    await db.refresh(question)
    return QuestionOut.model_validate(question)
