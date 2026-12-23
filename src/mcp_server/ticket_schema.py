"""Validation schema for NavDesk AI support tickets."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SupportTicket(BaseModel):
    """Validated employee support ticket details."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    subject: str = Field(
        min_length=5,
        max_length=120,
        description="Short summary of the employee's issue.",
    )

    description: str = Field(
        min_length=10,
        max_length=1000,
        description="Detailed explanation of the employee's issue.",
    )

    category: Literal["HR", "IT"]

    priority: Literal["Low", "Medium", "High"] = "Medium"