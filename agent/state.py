from typing import List, Optional, TypedDict

from diff_parser.parser import FileDiff
from reviewer.judge import JudgedComment
from reviewer.schemas import ReviewComment


class ReviewState(TypedDict):
    owner: str
    repo: str
    pr_number: int

    pr_title: str
    pr_description: str
    pr_author: str
    head_branch: str
    raw_diff: str
    file_diffs: List[FileDiff]

    chunks_count: int

    raw_comments: List[ReviewComment]

    judged_comments: List[JudgedComment]
    final_comments: List[ReviewComment]

    review_url: Optional[str]
    status: str
    error_message: Optional[str]