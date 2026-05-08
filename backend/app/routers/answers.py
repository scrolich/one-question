from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date, timedelta
from typing import List
from app.database import get_db
from app.models.answer import Answer
from app.models.user import User
from app.models.question import Question
from app.schemas.answer import AnswerCreate, AnswerFeedItem
from app.utils.security import get_current_user

router = APIRouter(prefix="/answers", tags=["answers"])

@router.post("/", status_code=status.HTTP_201_CREATED)
async def submit_answer(data: AnswerCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    today = date.today()
    result = await db.execute(select(Question).where(Question.id == data.question_id))
    question = result.scalar_one_or_none()
    if not question or question.scheduled_date != today:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Этот вопрос не сегодняшний")
    result = await db.execute(select(Answer).where(Answer.user_id == current_user.id, Answer.question_id == data.question_id))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Вы уже ответили на этот вопрос")
    answer = Answer(user_id=current_user.id, question_id=data.question_id, text=data.text)
    db.add(answer)
    yesterday = today - timedelta(days=1)
    if current_user.last_answer_date == yesterday:
        current_user.current_streak += 1
    elif current_user.last_answer_date != today:
        current_user.current_streak = 1
    if current_user.current_streak > current_user.longest_streak:
        current_user.longest_streak = current_user.current_streak
    current_user.last_answer_date = today
    current_user.answers_count += 1
    await db.commit()
    return {"status": "ok", "streak": current_user.current_streak}

@router.get("/feed", response_model=List[AnswerFeedItem])
async def get_answers_feed(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db), skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=50)):
    result = await db.execute(select(Question).where(Question.scheduled_date == date.today()))
    question = result.scalar_one_or_none()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Сегодня ещё нет вопроса")
    result = await db.execute(
        select(Answer.id, Answer.text, User.gender, User.age, Answer.created_at)
        .join(User, Answer.user_id == User.id)
        .where(Answer.question_id == question.id, Answer.user_id != current_user.id)
        .order_by(func.random()).offset(skip).limit(limit)
    )
    return [AnswerFeedItem(answer_id=row[0], text=row[1], gender=row[2], age=row[3], created_at=row[4]) for row in result.all()]
