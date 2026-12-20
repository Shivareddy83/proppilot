from uuid import UUID
from pydantic import BaseModel


class BaseRead(BaseModel):
    """Base read schema with model_config for ORM mode."""
    model_config = {"from_attributes": True}


class BaseCreate(BaseModel):
    """Base create schema."""
    pass


class BaseUpdate(BaseModel):
    """Base update schema with model_config for ORM mode."""
    model_config = {"from_attributes": True}


class IdUpdate(BaseUpdate):
    """Schema for updating by ID only."""
    id: UUID