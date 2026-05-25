import math
from typing import Sequence
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import case, func, select
from starlette import status
from app.CRUD.user_crud import ChangeUserPassword, UserUpdate
from app.Models.CategoryModel import CategoryCreate
from app.Models.UserModel import UserRole
from app.Models.todo_model import TodoCreate, TodoUpdate
from app.core.common import get_password_hash, verify_password
from app.routers.todos import PaginatedTodoResponse
from app.schema.schema import Category, Todo, Users
import logging

logger = logging.getLogger(__name__)

async def create_todo(user: dict, db: AsyncSession, todo: TodoCreate) -> Todo:

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate user."
        )

    result = await db.execute(
        select(Category).where(
            Category.id == todo.category_id,
            Category.owner_id == user["user_id"]
        )
    )
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found"
        )

    new_todo = Todo(
        title=todo.title,
        description=todo.description,
        priority=todo.priority.value if todo.priority else "low", 
        owner_id=user["user_id"],
        category_id=todo.category_id
    )

    db.add(new_todo)

    try:
        await db.commit()
        await db.refresh(new_todo)
        return new_todo

    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Todo already exists."
        )

async def get_todos(user: dict, 
    db: AsyncSession,
    page: int,
    limit: int,
    sort_by: str,
    order: str) -> Sequence[Todo]:
    
    skip = (page - 1) * limit

    query = select(Todo).where(
        Todo.owner_id == user.get("user_id")
    )

    # total count query
    total_result = await db.execute(
        select(func.count())
        .select_from(Todo)
        .where(Todo.owner_id == user.get("user_id"))
    )

    total = total_result.scalar()

    if sort_by == "priority":
        priority_order = case(
            (Todo.priority == "high", 3),
            (Todo.priority == "medium", 2),
            (Todo.priority == "low", 1),
        )

        if order.lower() == "asc":
            query = query.order_by(priority_order.asc())
        else:
            query = query.order_by(priority_order.desc())

    else:
        query = query.order_by(Todo.id)

    # pagination
    query = query.offset(skip).limit(limit)

    # execute query
    result = await db.execute(query)

    todos = result.scalars().all()

    total_pages = math.ceil(total / limit)

    return PaginatedTodoResponse(
        page=page,
        limit=limit,
        total=total,
        total_pages=total_pages,
        data=todos
    )

    
    # result = await db.execute(
    #     select(Todo)
    #     .where(Todo.owner_id == user.get("user_id"))
    #     .order_by(Todo.id)
    # )
    # todos = result.scalars().all()   
    return todos

async def update_todo(
    db: AsyncSession,
    user: dict,
    todo_id: int,
    todo_update: TodoUpdate
) -> Todo:

    result = await db.execute(
        select(Todo).where(
            Todo.owner_id == user["user_id"],
            Todo.id == todo_id
        )
    )
    todo = result.scalar_one_or_none()

    if not todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )

    update_data = todo_update.model_dump(exclude_unset=True)

    # ✅ If category update requested → validate ownership
    if "category_id" in update_data:
        result = await db.execute(
            select(Category).where(
                Category.id == update_data["category_id"],
                Category.owner_id == user["user_id"]
            )
        )
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid category"
            )

    # ✅ Handle enum conversion
    if "priority" in update_data and update_data["priority"]:
        update_data["priority"] = update_data["priority"]

    for key, value in update_data.items():
        setattr(todo, key, value)

    try:
        await db.commit()
        await db.refresh(todo)
        return todo

    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Update violates DB constraints."
        )

async def delete_todo(db: AsyncSession, user: dict, todo_id: int):

    result = await db.execute(
        select(Todo).where(
            Todo.owner_id == user["user_id"],
            Todo.id == todo_id
        )
    )

    todo = result.scalar_one_or_none()

    if not todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )

    await db.delete(todo)
    await db.commit()

    return {"message": "Todo deleted successfully"}

async def get_todos_by_category(
    db: AsyncSession,
    current_user: dict,
    category_id: int
):

    # Step 1: Validate category ownership
    category_result = await db.execute(
        select(Category).where(
            Category.id == category_id,
            Category.owner_id == current_user["user_id"]
        )
    )

    category = category_result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found"
        )

    # Step 2: Fetch todos
    result = await db.execute(
        select(Todo)
        .where(Todo.category_id == category_id)
        .order_by(Todo.id)
    )

    return result.scalars().all()

async def create_category(
    db: AsyncSession,
    current_user: dict,
    category: CategoryCreate):

    new_category = Category(
        name=category.name,
        owner_id=current_user.get("user_id")
    )

    db.add(new_category)
    await db.commit()
    await db.refresh(new_category)

    return new_category

async def get_categories(db: AsyncSession, current_user: dict):

    result = await db.execute(
        select(Category).where(Category.owner_id == current_user.get("user_id"))
    )

    return result.scalars().all()
