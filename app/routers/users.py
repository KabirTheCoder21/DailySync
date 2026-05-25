import logging
from typing import Annotated, Sequence
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from app.CRUD.user_crud import ChangeUserPassword, UserResponse
from app.Models.UserModel import UserRole
from app.database.engine import get_db
from app.CRUD.user_management_crud import UserUpdate, change_user_password, get_users, update_user_data
from app.core.common import require_roles
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix='/users',
    tags=['user_management'])


@router.get("/get_all_user",response_model=Sequence[UserResponse])
async def get_all_user(db:Annotated[AsyncSession,Depends(get_db)],
                       curr_user: Annotated[dict, Depends(require_roles(UserRole.ADMIN))]):
    logger.debug(
        "Get all user attempt | user_id=%s",
        curr_user["user_id"]
    )
    users = await get_users(db,curr_user["user_id"])
    if not users:
        logger.warning(
            "Users fetching failed | No user not found | checked_by_user_id=%s",
            curr_user["user_id"]
        )
        raise HTTPException(status_code=404, detail="User not found")
    return users

@router.patch("/update_user/{userid}",response_model=UserResponse,status_code=status.HTTP_200_OK)
async def update_user(userid:int,update:UserUpdate,
                      admin: Annotated[dict, Depends(require_roles(UserRole.ADMIN,UserRole.GUEST))],
                      db:AsyncSession = Depends(get_db)):
    
    logger.debug(
        "Admin user update attempt | target_user_id=%s | admin_id=%s",
        userid,
        admin["user_id"]
    )
 
    updated_user = await update_user_data(
        db = db,
        target_user_id = userid,
        update = update,
        admin = admin
    )

    if not updated_user:
        logger.warning(
            "User update failed | user not found | user_id=%s",
            userid
        )
        raise HTTPException(status_code=404, detail="User not found")
    
    logger.info(
        "User updated successfully | user_id=%s | updated_by=%s",
        userid,
        admin["user_id"]
    )
    return updated_user

@router.patch("/change_password")
async def change_password(db:Annotated[AsyncSession,Depends(get_db)],
                          curr_user:Annotated[dict, Depends(require_roles(UserRole.ADMIN,UserRole.GUEST,UserRole.Manager))],
                          change_password:ChangeUserPassword) -> dict[str, str]:
    logger.debug(
        "Password change attempt | target_user_id=%s",
        curr_user["user_id"])
    changed_password_result = await change_user_password(db,curr_user,change_password)
    if not changed_password_result:
        logger.warning(
            "Password change failed | user not found | user_id=%s",
            curr_user["user_id"]
        )
        raise HTTPException(status_code=404, detail="User not found")
    logger.info(
        "Password changes successfully. | user_id=%s",
        curr_user["user_id"]
    )
    return changed_password_result
