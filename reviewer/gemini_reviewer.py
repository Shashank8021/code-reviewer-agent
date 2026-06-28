import json
from typing import List

import google.generativeai as genai

from config import GEMINI_API_KEY
from reviewer.prompts import build_review_prompt
from reviewer.schemas import FileReview, ReviewComment

genai.configure(api_key=GEMINI_API_KEY)


class GeminiReviewer:
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config={
                "temperature": 0,
                "max_output_tokens": 8192,
            },
        )
        print(f"Using model: {model_name}")

    def review_hunk(
        self,
        diff_hunk: str,
        filename: str,
        retrieved_context: list,
        pr_title: str = "",
        pr_description: str = "",
    ) -> FileReview:
        prompt = build_review_prompt(
            diff_hunk=diff_hunk,
            retrieved_context=retrieved_context,
            pr_title=pr_title,
            pr_description=pr_description,
        )

        print(f"Reviewing {filename}")

        try:
            response = self.model.generate_content(prompt)
            data = json.loads(_clean_json_response(response.text))

            review = FileReview(**data)

            for comment in review.comments:
                comment.filename = filename

            print(f"Found {len(review.comments)} comment(s)")
            return review

        except json.JSONDecodeError as e:
            print(f"Failed to parse response: {e}")
            return FileReview(
                comments=[],
                summary="Unable to parse model response.",
            )

        except Exception as e:
            print(f"Review failed: {e}")
            return FileReview(
                comments=[],
                summary=str(e),
            )

    def review_pr(
        self,
        file_diffs: list,
        embedder,
        pr_title: str = "",
        pr_description: str = "",
    ) -> List[ReviewComment]:
        from diff_parser.parser import format_hunk_for_llm

        comments = []

        for file_diff in file_diffs:
            print(f"\n{file_diff.filename}")

            for index, hunk in enumerate(file_diff.hunks, start=1):
                diff_text = format_hunk_for_llm(file_diff, hunk)
                context = embedder.query(diff_text, n_results=3)

                review = self.review_hunk(
                    diff_hunk=diff_text,
                    filename=file_diff.filename,
                    retrieved_context=context,
                    pr_title=pr_title,
                    pr_description=pr_description,
                )

                comments.extend(review.comments)
                print(f"Hunk {index}: {review.summary}")

        return comments


def _clean_json_response(text: str) -> str:
    text = text.strip()

    if text.startswith("```"):
        lines = text.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        text = "\n".join(lines)

    return text.strip()