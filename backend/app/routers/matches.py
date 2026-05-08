from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from typing import List
from app.database import get_db
from app.models.match import Match
from app.models.answer import Answer
from app.models.user import User
from app.models.chat import Message
from app.schemas.match import LikeCreate, MatchOut, MessageOut, MessageCreate
from app.utils.security import get_current_user
from app.config import settings

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("/like", status_code=status.HTTP_201_CREATED)
async def like_answer(data: LikeCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Answer).where(Answer.id == data.answer_id))
    answer = result.scalar_one_or_none()
    if not answer:
        raise HTTPException(status_code=404, detail="Ответ не найден")
    if answer.user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Нельзя лайкнуть свой ответ")
    result = await db.execute(select(Match).where(Match.user_id == current_user.id, Match.answer_id == data.answer_id))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Вы уже отметили этот ответ")

    match = Match(user_id=current_user.id, answer_id=data.answer_id, liked_user_id=answer.user_id)
    db.add(match)
    answer.likes_count += 1

    result = await db.execute(
        select(Match).where(
            Match.user_id == answer.user_id,
            Match.answer_id.in_(
                select(Answer.id).where(
                    Answer.user_id == current_user.id,
                    Answer.question_id == answer.question_id
                )
            )
        )
    )
    reverse_match = result.scalar_one_or_none()

    if reverse_match:
        match.is_mutual = True
        reverse_match.is_mutual = True
        expires_at = datetime.utcnow() + timedelta(hours=settings.CHAT_TTL_HOURS)
        match.chat_expires_at = expires_at
        reverse_match.chat_expires_at = expires_at

    await db.commit()
    await db.refresh(match)

    if match.is_mutual:
        other_user = await db.get(User, answer.user_id)
        return {
            "status": "match",
            "match_id": str(match.id),
            "other_user_name": other_user.name,
            "chat_expires_at": match.chat_expires_at.isoformat() if match.chat_expires_at else None,
        }
    return {"status": "liked"}


@router.get("/", response_model=List[MatchOut])
async def get_my_matches(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Match).where(
            Match.is_mutual == True,
            (Match.user_id == current_user.id) | (Match.liked_user_id == current_user.id)
        )
    )
    matches = result.scalars().all()

    # Убираем дубликаты: одна пара = один чат
    seen_pairs = set()
    unique_matches = []
    for m in matches:
        pair = tuple(sorted([str(m.user_id), str(m.liked_user_id)]))
        if pair not in seen_pairs:
            seen_pairs.add(pair)
            unique_matches.append(m)

    out = []
    for m in unique_matches:
        other_user_id = m.liked_user_id if m.user_id == current_user.id else m.user_id
        other_user = await db.get(User, other_user_id)
        out.append(MatchOut(
            match_id=m.id,
            other_user_name=other_user.name,
            chat_expires_at=m.chat_expires_at,
            is_mutual=True,
        ))
    return out


@router.get("/{match_id}/messages", response_model=List[MessageOut])
async def get_chat_messages(match_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Match).where(
            Match.id == match_id,
            Match.is_mutual == True,
            ((Match.user_id == current_user.id) | (Match.liked_user_id == current_user.id))
        )
    )
    match = result.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Чат не найден")

    if match.chat_expires_at and match.chat_expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Чат истёк")

    result = await db.execute(
        select(Message).where(Message.match_id == match_id).order_by(Message.created_at)
    )
    messages = result.scalars().all()
    return [MessageOut.model_validate(m) for m in messages]


@router.post("/{match_id}/messages", status_code=status.HTTP_201_CREATED)
async def send_message(match_id: str, data: MessageCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Match).where(
            Match.id == match_id,
            Match.is_mutual == True,
            ((Match.user_id == current_user.id) | (Match.liked_user_id == current_user.id))
        )
    )
    match = result.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Чат не найден")

    if match.chat_expires_at and match.chat_expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Чат истёк")

    message = Message(match_id=match_id, sender_id=current_user.id, text=data.text)
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return MessageOut.model_validate(message)


@router.post("/{match_id}/extend")
async def extend_chat(match_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Match).where(
            Match.id == match_id,
            Match.is_mutual == True,
            ((Match.user_id == current_user.id) | (Match.liked_user_id == current_user.id))
        )
    )
    match = result.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Чат не найден")

    match.chat_expires_at = datetime.utcnow() + timedelta(hours=settings.CHAT_TTL_HOURS)
    await db.commit()

    return {
        "chat_expires_at": match.chat_expires_at.isoformat(),
        "price_rub": settings.CHAT_EXTEND_PRICE_RUB,
    }
@router.get("/{match_id}/partner")
async def get_partner_info(match_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Match).where(
            Match.id == match_id,
            Match.is_mutual == True,
            ((Match.user_id == current_user.id) | (Match.liked_user_id == current_user.id))
        )
    )
    match = result.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Чат не найден")

    other_user_id = match.liked_user_id if match.user_id == current_user.id else match.user_id
    other_user = await db.get(User, other_user_id)
    return {"telegram_link": other_user.telegram_link}

@router.post("/{match_id}/share-telegram")
async def share_telegram(match_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Поделиться своим Telegram с собеседником."""
    result = await db.execute(
        select(Match).where(
            Match.id == match_id,
            Match.is_mutual == True,
            ((Match.user_id == current_user.id) | (Match.liked_user_id == current_user.id))
        )
    )
    match = result.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Чат не найден")

    if not current_user.telegram_link:
        raise HTTPException(status_code=400, detail="У вас не указан Telegram")

    return {"status": "ok", "telegram_link": current_user.telegram_link}