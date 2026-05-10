from datetime import datetime

from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str


class DocumentUpdate(BaseModel):
    content: str
    version: int = Field(ge=1)


class DocumentRead(BaseModel):
    id: int
    title: str
    content: str
    version: int
    updated_at: datetime

    class Config:
        from_attributes = True
