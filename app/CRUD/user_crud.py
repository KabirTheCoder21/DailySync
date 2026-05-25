from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.security import OAuth2PasswordRequestForm
from app.Models.UserModel import ChangeUserPassword, CreateUserRequest, EmailStr, Enum, Optional, RefreshTokenRequest, Token, TokenLoginResponse, TokenRefreshResponse, UserResponse, UserRole, UserUpdate
from app.core.common import get_password_hash, verify_password, verify_user_exists
from app.schema.schema import Category, Users
from jose import jwt, JWTError
from app.core.settings import settings
import logging

logger = logging.getLogger(__name__)

async def create_user_db(db: AsyncSession, create_user_request:CreateUserRequest) -> Users:
    logger.debug(
        "DB | create_user started | email=%s | username=%s",
        create_user_request.email,
        create_user_request.username,
    )
    created_user_model = Users(
        email = create_user_request.email,
        username = create_user_request.username,
        first_name = create_user_request.first_name,
        last_name = create_user_request.last_name,
        hashed_password = get_password_hash(create_user_request.password),
        role = UserRole.GUEST.value
    )
    db.add(created_user_model)
    try:
        # await db.commit()
        # await db.refresh(created_user_model)
        await db.flush()
        default_category = Category(
        name="default",
        owner_id=created_user_model.id
        )
        db.add(default_category)
        await db.commit()
        await db.refresh(created_user_model)
        logger.debug(
            "DB | create_user committed | user_id=%s",
            created_user_model.id,
        )
        return created_user_model

    except IntegrityError:
        await db.rollback()

        logger.warning(
            "DB | create_user failed | integrity error | email=%s | username=%s",
            create_user_request.email,
            create_user_request.username,
        )
        raise

    except Exception:
        await db.rollback()

        logger.exception(
            "DB | create_user failed | unexpected error | email=%s",
            create_user_request.email,
        )
        raise

async def login_for_token(
    db: AsyncSession,
    form_data: OAuth2PasswordRequestForm
) -> dict[str, str]:

    username = form_data.username

    logger.debug(
        "Auth | login attempt | username=%s",
        username
    )

    try:
        result = await db.execute(
            select(Users).where(Users.username == username)
        )
        user = result.scalar_one_or_none()

    except Exception as exc:
        logger.exception(
            "Auth | login failed | DB error | username=%s | error=%s",
            username,
            str(exc)
        )
        raise

    # User not found
    if not user:
        logger.warning(
            "Auth | login failed | User not found | username=%s",
            username
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    # Password mismatch
    if not verify_password(form_data.password, user.hashed_password):
        logger.warning(
            "Auth | login failed | password not matched | username=%s",
            username
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    # Token generation
    try:
        access_token = create_access_token(
            username=user.username,
            user_id=user.id,
            user_role=user.role,
            expires_delta=timedelta(minutes=15),
        )

        refresh_token = create_refresh_token(
            username=user.username,
            user_id=user.id,
            user_role=user.role,
        )

    except Exception as exc:
        logger.exception(
            "Auth | token generation failed | user_id=%s | error=%s",
            user.id,
            str(exc)
        )
        raise

    logger.info(
        "Auth | login successful | user_id=%s",
        user.id
    )

    return TokenLoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    ).model_dump()

def create_access_token(
    username: str,
    user_id: int,
    user_role:str,
    expires_delta: timedelta,
) -> str:
    logger.debug("Auth | create access token attempt")
    try:
        payload = {
            "sub": username,
            "id": user_id,
            "role":user_role,
            "exp": datetime.now(timezone.utc) + expires_delta,
        }

        token = jwt.encode(
            payload,
            settings.SECRET_KEY,
            settings.ALGORITHM,
        )

        logger.debug(
            "JWT | access token created",
            extra={"user_id": user_id},
        )

        return token

    except Exception:
        logger.exception(
            "JWT | access token creation failed",
            extra={"user_id": user_id},
        )
        raise

def create_refresh_token(username: str, user_id: int,user_role:str):
    logger.debug("Auth | create refresh token attempt")
    try:
        payload = {
        "sub": username,
        "id": user_id,
        "role": user_role,
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
        }
        refresh_token =  jwt.encode(payload,settings.REFRESH_SECRET_KEY, algorithm=settings.ALGORITHM)
        logger.debug(
            "JWT | refresh token created",
            extra={"user_id": user_id},
        )
        return refresh_token
    except Exception:
        logger.exception(
            "JWT | access token creation failed",
            extra={"user_id": user_id},
        )
        raise

async def refresh_access_token(refresh_token: str,db:AsyncSession):
    logger.debug("Auth | refresh token attempt")
    try:
        payload = jwt.decode(
            refresh_token,
            settings.REFRESH_SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        username = payload.get("sub")
        user_id = payload.get("id")
        user_role = payload.get("role")

        if username is None or user_id is None:
            logger.warning(
                "Auth | refresh token failed | missing claims"
            )
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        
        await verify_user_exists(user_id, db)

        new_access_token = create_access_token(
            username=username,
            user_id=user_id,
            user_role = user_role,
            expires_delta=timedelta(minutes=15)
        )
        logger.debug(
            "Auth | refresh token successful",
            extra={"user_id": user_id},
        )
        return TokenRefreshResponse(access_token=new_access_token,token_type="bearer").model_dump()

    except JWTError:
        logger.warning(
            "Auth | refresh token failed | invalid or expired token"
        )
        raise HTTPException(status_code=401, detail="Refresh token expired or invalid")
    except Exception:
        logger.exception(
            "Auth | refresh token failed | unexpected error"
        )
        raise

