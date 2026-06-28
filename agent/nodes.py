from agent.state import ReviewState
from github_client.pr_fetcher import get_pr_diff, get_pr_metadata
from github_client.pr_commenter import (
    get_pr_head_commit,
    post_review_with_comments,
    post_simple_comment,
)
from diff_parser.parser import parse_diff, format_hunk_for_llm
from rag.fetcher import get_changed_files_content
from rag.chunker import chunk_file
from rag.embedder import CodebaseEmbedder
from reviewer.gemini_reviewer import GeminiReviewer
from reviewer.judge import MistralJudge, filter_comments

embedder = None


def fetch_pr_node(state: ReviewState) -> dict:
    print("\nFetching pull request...")
    owner = state["owner"]
    repo = state["repo"]
    pr_number = state["pr_number"]
    try:
        metadata = get_pr_metadata(owner, repo, pr_number)
        raw_diff = get_pr_diff(owner, repo, pr_number)
        file_diffs = parse_diff(raw_diff)
        print(f"Title: {metadata['title']}")
        print(f"Files changed: {len(file_diffs)}")
        return {
            "pr_title": metadata["title"],
            "pr_description": metadata.get("description") or "",
            "pr_author": metadata["author"],
            "head_branch": metadata["head_branch"],
            "raw_diff": raw_diff,
            "file_diffs": file_diffs,
            "status": "fetched",
        }
    except Exception as e:
        print(f"Fetch failed: {e}")
        return {
            "status": "error",
            "error_message": str(e),
            "file_diffs": [],
            "raw_diff": "",
        }


def build_rag_node(state: ReviewState) -> dict:
    print("\nBuilding code index...")
    file_diffs = state.get("file_diffs", [])
    if not file_diffs:
        return {"chunks_count": 0, "status": "error", "error_message": "No files to embed"}
    try:
        files_content = get_changed_files_content(
            state["owner"], state["repo"],
            file_diffs, branch=state["head_branch"],
        )
        chunks = []
        for filename, content in files_content.items():
            file_chunks = chunk_file(filename, content)
            print(f"{filename}: {len(file_chunks)} chunk(s)")
            chunks.extend(file_chunks)
        global embedder
        embedder = CodebaseEmbedder()
        embedder.clear()
        embedder.embed_chunks(chunks)
        print(f"Indexed {len(chunks)} chunks.")
        return {"chunks_count": len(chunks), "status": "rag_ready"}
    except Exception as e:
        print(f"Indexing failed: {e}")
        return {"chunks_count": 0, "status": "error", "error_message": str(e)}


def review_node(state: ReviewState) -> dict:
    print("\nReviewing changes...")
    file_diffs = state.get("file_diffs", [])
    if not file_diffs:
        return {"raw_comments": [], "status": "error"}
    try:
        global embedder
        reviewer = GeminiReviewer()
        raw_comments = reviewer.review_pr(
            file_diffs=file_diffs,
            embedder=embedder,
            pr_title=state.get("pr_title", ""),
            pr_description=state.get("pr_description", ""),
        )
        print(f"Generated {len(raw_comments)} comment(s).")
        return {"raw_comments": raw_comments, "status": "reviewed"}
    except Exception as e:
        print(f"Review failed: {e}")
        return {"raw_comments": [], "status": "error", "error_message": str(e)}


def judge_node(state: ReviewState) -> dict:
    print("\nValidating comments...")
    raw_comments = state.get("raw_comments", [])
    if not raw_comments:
        print("No comments to validate.")
        return {"judged_comments": [], "final_comments": [], "status": "judged"}
    try:
        diff_parts = []
        for file_diff in state.get("file_diffs", []):
            for hunk in file_diff.hunks:
                diff_parts.append(format_hunk_for_llm(file_diff, hunk))
        diff_context = "\n\n".join(diff_parts)
        judge = MistralJudge(threshold=0.6)
        judged = judge.judge_all(raw_comments, diff_context)
        final_comments = filter_comments(judged)
        print(f"Keeping {len(final_comments)} comment(s).")
        return {"judged_comments": judged, "final_comments": final_comments, "status": "judged"}
    except Exception as e:
        print(f"Validation failed: {e}")
        return {"judged_comments": [], "final_comments": raw_comments, "status": "error", "error_message": str(e)}


def post_comments_node(state: ReviewState) -> dict:
    print("\nPosting review...")
    final_comments = state.get("final_comments", [])
    owner = state["owner"]
    repo = state["repo"]
    pr_number = state["pr_number"]
    try:
        if final_comments:
            commit_sha = get_pr_head_commit(owner, repo, pr_number)
            result = post_review_with_comments(
                owner=owner, repo=repo, pr_number=pr_number,
                comments=final_comments, commit_sha=commit_sha,
            )
            print("Review posted.")
            return {"review_url": result.get("html_url", ""), "status": "success"}
        post_simple_comment(owner, repo, pr_number, "Review completed. No issues found.")
        return {"review_url": None, "status": "no_issues"}
    except Exception as e:
        print(f"Failed to post review: {e}")
        return {"status": "error", "error_message": str(e)}