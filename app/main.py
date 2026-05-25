import logging
from fastapi import FastAPI
from fastapi.concurrency import asynccontextmanager
from app.database.engine import *
from app.logging_config import setup_logging
from app.routers import auth,todos, users
from app.schema.schema import Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    setup_logging()  
    logging.getLogger(__name__).info("Logging setup completed")
    yield
    
app = FastAPI(lifespan=lifespan)

app.include_router(auth.router)
app.include_router(todos.router)
app.include_router(users.router)