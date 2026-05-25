from typing import Annotated
from fastapi import Depends, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import logging
from app.Models.UserModel import UserRole
from app.core.settings import settings
from app.core import security
from app.database.engine import get_db
from app.schema.schema import Users


logger = logging.getLogger(__name__)

async def verify_user_exists(user_id: int, db: AsyncSession) -> None:
    """
    Checks if a user with the given user_id exists in the DB.
    Raises HTTPException if the user does not exist.
    """
    result = await db.execute(select(Users).where(Users.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        logger.warning("Access attempt by non-existent user | user_id=%s", user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User does not exist."
        )
    return user.role
    
async def get_current_user(token:Annotated[str,Depends(security.oauth2_bearer)],db: Annotated[AsyncSession,Depends(get_db)]):
    unauthorized_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate user.",
    )
    try:
        payload = jwt.decode(token,settings.SECRET_KEY,algorithms=[settings.ALGORITHM])
        username = payload.get('sub')
        user_id = payload.get('id')
        role = await verify_user_exists(user_id,db)
        user_role = role
        if username is None or user_id is None:
            logger.warning(
                "Auth | getting current user failed | missing claims"
            )
            raise unauthorized_exc
        logger.debug(
            "Auth | get current user successful",
            extra={"user_id": user_id},
        )
        return {'user_name':username,'user_id':user_id,'user_role':user_role}
    except JWTError:
        logger.warning(
            "Auth | getting current user failed | invalid or expired token"
        )
        raise unauthorized_exc
    except Exception:
        logger.exception(
            "Auth | getting current user failed | unexpected error"
        )
        raise
    
def require_roles(*allowed_roles: UserRole):
    async def checker(user: dict = Depends(get_current_user)):
        if user["user_role"] not in [role.value for role in allowed_roles]:
            logger.warning(
                "Permission denied | user_id=%s | user_role=%s | allowed_roles=%s",
                user["user_id"],
                user["user_role"],
                [role.value for role in allowed_roles]
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied."
            )
        return user
    return checker

def get_password_hash(password: str) -> str:
    try:
        return security.pwd_context.hash(password)
    except Exception:
        logger.exception("Password hashing failed")
        raise

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return security.pwd_context.verify(plain, hashed)
    except Exception:
        logger.exception("Password verification failed due to internal error")
        return False
