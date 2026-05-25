
from typing import Annotated, Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.CRUD.user_crud import create_user_db, login_for_token, refresh_access_token
from app.database.engine import get_db
from app.Models.UserModel import *
from app.schema.schema import Users
import logging

from pydantic import BaseModel

class ErrorResponse(BaseModel):
    detail: str


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix='/auth',
    tags=['auth']
)

@router.post("/users", response_model=UserResponse,status_code=status.HTTP_201_CREATED,
    responses={
        400: {
            "model": ErrorResponse,
            "description": "Invalid data",
        },
        409: {
            "model": ErrorResponse,
            "description": "User already exists",
        }
    })
async def create_user(
    create_user_request: CreateUserRequest,
    db: AsyncSession = Depends(get_db)
) -> Users:

    logger.debug(
        "POST /users | create user called | email=%s",
        create_user_request.email
    )

    try:
        user = await create_user_db(db, create_user_request)

        logger.info(
            "User created successfully | user_id=%s | email=%s",
            user.id,
            user.email
        )

        return user
    
    except IntegrityError:
        logger.warning(
            "User creation failed | duplicate email=%s | username=%s",
            create_user_request.email,
            create_user_request.username
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email or username already exists"
        )

    except Exception as e:
        logger.error(
            "User creation failed | email=%s | error=%s",
            create_user_request.email,
            str(e),
            exc_info=True
        )
        raise 

@router.post("/token", response_model = TokenLoginResponse)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:

    logger.info(
        "Login request received | username=%s",
        form_data.username
    )

    return await login_for_token(db, form_data)

@router.post("/refresh",response_model=TokenRefreshResponse)
async def refresh_token(request: RefreshTokenRequest,db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    logger.info("Refresh token attempt")
    try:
        token = await refresh_access_token(request.refresh_token,db)
        logger.info("Refresh token successful")
        return token
    except Exception:
        logger.exception("Refresh token failed")
        raise




