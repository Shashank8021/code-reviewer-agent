def build_review_prompt(
    diff_hunk: str,
    retrieved_context: list,
    pr_title: str = "",
    pr_description: str = "",
) -> str:
    if retrieved_context:
        context_text = "\n\n".join(
            f"[Context {i + 1}] {chunk['filename']}:{chunk['start_line']} "
            f"(similarity: {chunk['similarity']})\n"
            f"{chunk['content']}"
            for i, chunk in enumerate(retrieved_context)
        )
    else:
        context_text = "No additional context."

    return f"""You are reviewing a GitHub pull request.

Focus on real issues such as:
- Bugs
- Security problems
- Performance issues
- Logic errors
- Maintainability issues

Do not report issues unless they are likely to be genuine.

## Pull Request

Title: {pr_title or "Not provided"}

Description:
{pr_description or "Not provided"}

## Diff

{diff_hunk}

## Additional Context

{context_text}

Return only valid JSON in the following format:

{{
  "comments": [
    {{
      "filename": "path/to/file.py",
      "line_number": 10,
      "severity": "low|medium|high",
      "category": "bug|security|performance|style|logic",
      "issue": "Description of the problem",
      "suggestion": "Suggested fix"
    }}
  ],
  "summary": "Brief summary"
}}

If there are no issues, return:

{{"comments": [], "summary": "No issues found."}}

Return only the JSON object.
"""