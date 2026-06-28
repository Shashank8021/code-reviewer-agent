import time

import jwt
import requests

from config import (
    GITHUB_APP_ID,
    GITHUB_INSTALLATION_ID,
    GITHUB_PRIVATE_KEY_PATH,
)


def _load_private_key() -> str:
    with open(GITHUB_PRIVATE_KEY_PATH) as f:
        return f.read()


def _generate_jwt() -> str:
    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + 540,
        "iss": str(GITHUB_APP_ID),
    }

    return jwt.encode(
        payload,
        _load_private_key(),
        algorithm="RS256",
    )


def _github_headers(token: str, accept: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _get_installation_token() -> str:
    url = (
        f"https://api.github.com/app/installations/"
        f"{GITHUB_INSTALLATION_ID}/access_tokens"
    )

    response = requests.post(
        url,
        headers=_github_headers(
            _generate_jwt(),
            "application/vnd.github+json",
        ),
    )
    response.raise_for_status()

    return response.json()["token"]


def get_pr_diff(owner: str, repo: str, pr_number: int) -> str:
    token = _get_installation_token()

    response = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
        headers=_github_headers(token, "application/vnd.github.diff"),
    )
    response.raise_for_status()

    return response.text


def get_pr_metadata(owner: str, repo: str, pr_number: int) -> dict:
    token = _get_installation_token()

    response = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
        headers=_github_headers(token, "application/vnd.github+json"),
    )
    response.raise_for_status()

    data = response.json()

    return {
        "title": data["title"],
        "description": data.get("body", ""),
        "author": data["user"]["login"],
        "base_branch": data["base"]["ref"],
        "head_branch": data["head"]["ref"],
        "changed_files": data["changed_files"],
        "additions": data["additions"],
        "deletions": data["deletions"],
    }