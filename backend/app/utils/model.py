"""Utility functions for model serialization."""

from sqlalchemy.orm import InstrumentedAttribute


def to_dict(model, exclude=None):
    """Convert a SQLAlchemy model instance to a dictionary.

    Args:
        model: SQLAlchemy model instance
        exclude: Set of field names to exclude from the output

    Returns:
        Dictionary representation of the model
    """
    if exclude is None:
        exclude = set()

    result = {}
    for column in model.__table__.columns:
        if column.name not in exclude:
            value = getattr(model, column.name)
            if isinstance(value, InstrumentedAttribute):
                value = getattr(model, column.name)
            result[column.name] = value
    return result