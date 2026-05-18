from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class SchoolCreate(BaseModel):
    name: str
    region: str


class SchoolResponse(BaseModel):
    id: UUID
    name: str
    region: str
    created_at: datetime

    class Config:
        from_attributes = True