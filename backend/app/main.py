from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import async_engine, Base
from app.routers import auth, users, questions, answers, matches


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await async_engine.dispose()


app = FastAPI(title="One Question API", version="0.1.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(questions.router)
app.include_router(answers.router)
app.include_router(matches.router)


@app.get("/health")
async def health():
    return {"status": "ok"}