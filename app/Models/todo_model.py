from typing import List, Optional
from pydantic import BaseModel
from enum import Enum

class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"

class TodoCreate(BaseModel):
    title: str
    description: str
    category_id: int
    priority: Priority | None = None

class TodoOut(BaseModel):
    id: int
    owner_id: Optional[int] = None 
    title: str
    description: str
    priority: str
    completed: bool
    category_id: int

    class Config:
        from_attributes = True

class PaginatedTodoResponse(BaseModel):
    page: int
    limit: int
    total_records: int
    total_pages: int
    data: List[TodoOut]

class TodoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    completed: Optional[bool] = None
    category_id: Optional[int] = None


