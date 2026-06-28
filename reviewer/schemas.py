from typing import List, Literal

from pydantic import BaseModel, Field


class ReviewComment(BaseModel):
    filename: str = Field(description="File path")
    line_number: int = Field(description="Line number")
    severity: Literal["low", "medium", "high"] = Field(
        description="Issue severity"
    )
    category: Literal[
        "bug",
        "security",
        "performance",
        "style",
        "logic",
    ] = Field(description="Issue category")
    issue: str = Field(description="Issue description")
    suggestion: str = Field(description="Suggested fix")


class FileReview(BaseModel):
    comments: List[ReviewComment] = Field(default_factory=list)
    summary: str