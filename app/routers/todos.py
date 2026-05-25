from typing import Annotated, Sequence
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from app.Models.CategoryModel import CategoryCreate
from app.Models.UserModel import UserRole
from app.database.engine import get_db
from app.Models.todo_model import PaginatedTodoResponse, TodoCreate, TodoOut, TodoUpdate
from app.CRUD.todo_crud import create_category, create_todo, delete_todo, get_categories, get_todos, get_todos_by_category, update_todo
from app.schema.schema import Todo
from app.core.common import require_roles
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix='/todos',
    tags=['todos'])

@router.post("/add", response_model=TodoOut)
async def add_todo(
    todo: TodoCreate,
    user: Annotated[dict, Depends(require_roles(UserRole.ADMIN, UserRole.Manager))],
    db: AsyncSession = Depends(get_db)
) -> Todo:
    logger.debug(
        "POST /todos | user_id=%s | payload_received",
        user.get("user_id")
    )
    try:
        created_todo = await create_todo(user, db, todo)

        logger.info(
            "Todo created | todo_id=%s | user_id=%s",
            created_todo.id,
            user.get("user_id")
        )

        return created_todo

    except HTTPException:
        raise

    except Exception as e:
        logger.error(
            "Todo creation failed | user_id=%s | error=%s",
            user.get("user_id"),
            str(e),
            exc_info=True
        )
        raise


    # return await create_todo(user,db, todo)

@router.get("/list_todo", response_model=PaginatedTodoResponse)
async def list_todos(
    user: Annotated[dict, Depends(require_roles(UserRole.ADMIN, UserRole.Manager,UserRole.GUEST))],
    db: AsyncSession = Depends(get_db),
    page: int = 1,
    limit: int = 10,
    sort_by: str | None = None,
    order: str = "desc") -> Sequence[Todo]:
    
    logger.debug(
        "GET /list_todo | user_id=%s",
        user.get("user_id")
    )
    
    try:
        # todo_list = await get_todos(user,db)
        # logger.info(
        #     "Todo List fetched successfully. | user_id=%s",
        #     user.get("user_id")
        # )
        todo_list = await get_todos(
            user=user,
            db=db,
            page=page,
            limit=limit,
            sort_by=sort_by,
            order=order
        )
        return todo_list
    
    except HTTPException:
        raise

    except Exception as e:
        logger.error(
            "Not fetched Todo | user_id=%s | error=%s",
            user.get("user_id"),
            str(e),
            exc_info=True
        )
        raise

@router.patch("/update_todo/{todo_id}", response_model=TodoOut)
async def update_todo_by_id(
    todo_id: int,
    todo: TodoUpdate,
    user: Annotated[dict, Depends(require_roles(UserRole.ADMIN, UserRole.Manager))],
    db: AsyncSession = Depends(get_db)
) -> Todo:
    logger.debug(
        "PATCH /todos/%s | mark completed called | todo_id=%s | user_id=%s",
        todo_id,  # first %s for URL
        todo_id,  # second %s for todo_id
        user.get("user_id")  # third %s for user_id
    )
    try:
        updated = await update_todo(db, user, todo_id, todo)

        if not updated:
            logger.warning(
                "Todo not found | todo_id=%s | user_id=%s",
                todo_id,
                user.get("user_id")
            )
            raise HTTPException(status_code=404, detail="Todo not found")

        logger.info(
            "Todo update completed.")

        return updated

    except HTTPException:
        # Already handled, just re-raise
        raise

    except Exception as e:
        logger.exception(
            "Failed to update todo | todo_id=%s | user_id=%s | error=%s",
            todo_id,
            user.get("user_id"),
            str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error."
        )

@router.delete("/delete_by_id/{todo_id}")
async def delete_by_id(
    todo_id:int,
    user: Annotated[dict, Depends(require_roles(UserRole.ADMIN))],
    db:AsyncSession = Depends(get_db)
) -> dict[str, str]:
    logger.debug(
        "DELETE /todos/%s | mark completed called",
        todo_id
    )
    try:
        deleted = await delete_todo(db,user,todo_id)
        if not deleted:
            logger.warning(
                "Todo not found | todo_id=%s",
                todo_id
            )
            raise HTTPException(status_code=404, detail="Todo not found")
        logger.info(
            "Todo deleted | todo_id=%s | title=%s",
            deleted.id,
            deleted.title
        )

        return {"msg":f"Todo_id {todo_id} deleted successfully."}
    
    except HTTPException:
        raise

    except Exception as e:
        logger.error(
            "Failed to mark todo completed | todo_id=%s | error=%s",
            todo_id,
            str(e),
            exc_info=True
        )
        raise

# @router.get("/get_all_user",response_model=Sequence[UserResponse])
# async def get_all_user(db:Annotated[AsyncSession,Depends(get_db)],
#                        curr_user: Annotated[dict, Depends(require_roles(UserRole.ADMIN))]):
#     logger.debug(
#         "Get all user attempt | user_id=%s",
#         curr_user["user_id"]
#     )
#     users = await get_users(db,curr_user["user_id"])
#     if not users:
#         logger.warning(
#             "Users fetching failed | No user not found | checked_by_user_id=%s",
#             curr_user["user_id"]
#         )
#         raise HTTPException(status_code=404, detail="User not found")
#     return users

# @router.patch("/update_user/{userid}",response_model=UserResponse,status_code=status.HTTP_200_OK)
# async def update_user(userid:int,update:UserUpdate,
#                       admin: Annotated[dict, Depends(require_roles(UserRole.ADMIN,UserRole.GUEST))],
#                       db:AsyncSession = Depends(get_db)):
    
#     logger.debug(
#         "Admin user update attempt | target_user_id=%s | admin_id=%s",
#         userid,
#         admin["user_id"]
#     )
 
#     updated_user = await update_user_data(
#         db = db,
#         target_user_id = userid,
#         update = update,
#         admin = admin
#     )

#     if not updated_user:
#         logger.warning(
#             "User update failed | user not found | user_id=%s",
#             userid
#         )
#         raise HTTPException(status_code=404, detail="User not found")
    
#     logger.info(
#         "User updated successfully | user_id=%s | updated_by=%s",
#         userid,
#         admin["user_id"]
#     )
#     return updated_user

# @router.patch("/change_password")
# async def change_password(db:Annotated[AsyncSession,Depends(get_db)],
#                           curr_user:Annotated[dict, Depends(require_roles(UserRole.ADMIN,UserRole.GUEST,UserRole.Manager))],
#                           change_password:ChangeUserPassword) -> dict[str, str]:
#     logger.debug(
#         "Password change attempt | target_user_id=%s",
#         curr_user["user_id"])
#     changed_password_result = await change_user_password(db,curr_user,change_password)
#     if not changed_password_result:
#         logger.warning(
#             "Password change failed | user not found | user_id=%s",
#             curr_user["user_id"]
#         )
#         raise HTTPException(status_code=404, detail="User not found")
#     logger.info(
#         "Password changes successfully. | user_id=%s",
#         curr_user["user_id"]
#     )
#     return changed_password_result

@router.post("/create_category")
async def createCategory(db:Annotated[AsyncSession,Depends(get_db)],
                          curr_user:Annotated[dict, Depends(require_roles(UserRole.ADMIN,UserRole.GUEST,UserRole.Manager))],
                          category: CategoryCreate):
    return await create_category(db,curr_user,category)

@router.get("/get_category")
async def getCategories(db:Annotated[AsyncSession,Depends(get_db)],
                          curr_user:Annotated[dict, Depends(require_roles(UserRole.ADMIN,UserRole.GUEST,UserRole.Manager))]):
    return await get_categories(db,curr_user)
    
@router.get(
    "/todos_by_category",
    response_model=list[TodoOut]
)
async def get_todos_by_category_endpoint(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.GUEST,
            UserRole.Manager
        )
    )
):
    return await get_todos_by_category(
        db=db,
        current_user=current_user,
        category_id=category_id
    )
