import requests
from typing import List

from github_client.pr_fetcher import _get_installation_token
from reviewer.schemas import ReviewComment


def _headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get_pr_head_commit(owner: str, repo: str, pr_number: int) -> str:
    token = _get_installation_token()

    response = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
        headers=_headers(token),
    )
    response.raise_for_status()

    commit_sha = response.json()["head"]["sha"]
    print(f"Head commit: {commit_sha[:8]}")

    return commit_sha


def post_review_with_comments(
    owner: str,
    repo: str,
    pr_number: int,
    comments: List[ReviewComment],
    commit_sha: str,
) -> dict:
    if not comments:
        print("No comments to post.")
        return {}

    token = _get_installation_token()

    github_comments = [
        {
            "path": comment.filename,
            "line": comment.line_number,
            "side": "RIGHT",
            "body": _format_comment_body(comment),
        }
        for comment in comments
    ]

    payload = {
        "commit_id": commit_sha,
        "body": _format_review_summary(comments),
        "event": "COMMENT",
        "comments": github_comments,
    }

    response = requests.post(
        f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
        headers=_headers(token),
        json=payload,
    )

    response.raise_for_status()

    print(f"Posted {len(comments)} comment(s).")
    return response.json()


def _format_comment_body(comment: ReviewComment) -> str:
    return (
        f"Severity: {comment.severity.capitalize()}\n"
        f"Category: {comment.category.capitalize()}\n\n"
        f"Issue:\n{comment.issue}\n\n"
        f"Suggestion:\n{comment.suggestion}"
    )


def _format_review_summary(comments: List[ReviewComment]) -> str:
    return (
        f"Review complete.\n\n"
        f"Total: {len(comments)}\n"
        f"High: {sum(c.severity == 'high' for c in comments)}\n"
        f"Medium: {sum(c.severity == 'medium' for c in comments)}\n"
        f"Low: {sum(c.severity == 'low' for c in comments)}"
    )


def post_simple_comment(
    owner: str,
    repo: str,
    pr_number: int,
    message: str,
) -> dict:
    token = _get_installation_token()

    response = requests.post(
        f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments",
        headers=_headers(token),
        json={"body": message},
    )
    response.raise_for_status()

    return response.json()