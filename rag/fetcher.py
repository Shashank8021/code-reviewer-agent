import base64

import requests

from github_client.pr_fetcher import _get_installation_token


def get_file_content(
    owner: str,
    repo: str,
    filepath: str,
    branch: str,
) -> str:
    token = _get_installation_token()

    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{filepath}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = requests.get(
        url,
        headers=headers,
        params={"ref": branch},
    )
    response.raise_for_status()

    return base64.b64decode(response.json()["content"]).decode("utf-8")


def get_changed_files_content(
    owner: str,
    repo: str,
    file_diffs: list,
    branch: str,
) -> dict:
    files_content = {}

    for file_diff in file_diffs:
        if file_diff.change_type == "deleted":
            continue

        try:
            print(f"Fetching {file_diff.filename}")

            files_content[file_diff.filename] = get_file_content(
                owner,
                repo,
                file_diff.filename,
                branch,
            )

        except Exception as e:
            print(f"Failed to fetch {file_diff.filename}: {e}")

    return files_content