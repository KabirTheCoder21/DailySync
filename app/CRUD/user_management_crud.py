
from typing import Sequence
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from starlette import status
from app.CRUD.user_crud import ChangeUserPassword, UserUpdate
from app.Models.CategoryModel import CategoryCreate
from app.Models.UserModel import UserResponse, UserRole
from app.Models.todo_model import TodoCreate, TodoUpdate
from app.core.common import get_password_hash, verify_password
from app.schema.schema import Category, Todo, Users
import logging

logger = logging.getLogger(__name__)

async def update_user_data(db: AsyncSession,target_user_id:int,
                           admin:dict, update: UserUpdate) -> None | Todo:
    
    update_data = update.model_dump(exclude_unset=True)
    try:
        result = await db.execute(select(Users).where(Users.id == target_user_id))
        user = result.scalar_one_or_none()
        if not user:
            return None
        if "role" in update_data and UserRole.ADMIN.value!=admin["user_role"]:
            logger.warning(
                "Unauthorized role update attempt | non_admin_id=%s | target_user_id=%s",
                admin["user_id"],
                target_user_id
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to update role."
            )
        for key,value in update_data.items():
            setattr(user,key,value)

        await db.commit()
        await db.refresh(user)

        logger.info(
            "Todo updated | for_user_id=%s | updated_fields=%s",
            user.id,
            list(update_data.keys())
        )
        return user
    except HTTPException as e:
        raise
    except Exception as e:
        await db.rollback()
        logger.exception(
            "User Update failed | unexpected error | for_user_id=%s | error=%s",
            target_user_id,
            str(e)
        )
        raise
        
async def get_users(db:AsyncSession,id:int) -> None | Sequence[Users]:
    try:
        # result = await db.execute(select(Users))
        result = await db.execute(
        select(Users)
        .options(
            selectinload(Users.todos),
            selectinload(Users.categories)
        )
    )
        users = result.scalars().all()
        if not users:
            return None
        
        response = []
        for user in users:
            response.append(
                UserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                role=user.role,
                total_todos=len(user.todos),
                total_categories=len(user.categories)
                )
            )

        return response
    except Exception as e:
        await db.rollback()
        logger.exception(
            "User fetching failed | unexpected error | checked_by_user_id=%s | error=%s",
            id,
            str(e)
        )
        raise

async def change_user_password(db: AsyncSession,
    curr_user: dict,
    change_password: ChangeUserPassword
):
    logger.info(
        "Password change attempt | user_id=%s",
        curr_user["user_id"]
    )

    try:
        result = await db.execute(
            select(Users).where(Users.id == curr_user["user_id"])
        )
        user = result.scalar_one_or_none()

        # User not found (router will handle None)
        if not user:
            logger.warning(
                "Password change failed | user not found | user_id=%s",
                curr_user["user_id"]
            )
            return None

        # Current password mismatch
        if not verify_password(
            change_password.curr_password,
            user.hashed_password
        ):
            logger.warning(
                "Password change failed | incorrect current password | user_id=%s",
                curr_user["user_id"]
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password does not match."
            )

        # Update password
        user.hashed_password = get_password_hash(
            change_password.new_password
        )

        await db.commit()
        await db.refresh(user)
        return {"message": "Password changed successfully."}

    except HTTPException:
        raise

    except Exception as exc:
        await db.rollback()
        logger.exception(
            "Password change failed | unexpected error | user_id=%s | error=%s",
            curr_user["user_id"],
            str(exc)
        )
        raise
