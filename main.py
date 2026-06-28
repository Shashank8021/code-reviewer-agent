from agent.graph import review_graph
from config import TEST_PR_NUMBER, TEST_REPO_NAME, TEST_REPO_OWNER


def main():
    print("-" * 50)
    print("Code Reviewer")
    print(f"Repository : {TEST_REPO_OWNER}/{TEST_REPO_NAME}")
    print(f"Pull Request: #{TEST_PR_NUMBER}")
    print("-" * 50)

    initial_state = {
        "owner": TEST_REPO_OWNER,
        "repo": TEST_REPO_NAME,
        "pr_number": TEST_PR_NUMBER,
        "status": "starting",
        "error_message": None,
        "review_url": None,
    }

    final_state = review_graph.invoke(initial_state)

    final_comments = final_state.get("final_comments", [])

    print("\nReview Summary")
    print("-" * 50)
    print(f"Status   : {final_state['status']}")
    print(f"Comments : {len(final_comments)}")

    for comment in final_comments:
        print(f"\n[{comment.severity.upper()}] {comment.category}")
        print(f"{comment.filename}:{comment.line_number}")
        print(f"Issue: {comment.issue[:80]}")

    review_url = final_state.get("review_url")
    if review_url:
        print(f"\nReview: {review_url}")

    if not final_comments:
        print("\nNo issues found.")

    print("\nDone.")


if __name__ == "__main__":
    main()