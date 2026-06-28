import json
from dataclasses import dataclass
from typing import List

from mistralai import Mistral

from config import MISTRAL_API_KEY
from reviewer.schemas import ReviewComment


@dataclass
class JudgedComment:
    comment: ReviewComment
    confidence: float
    reasoning: str
    kept: bool


class MistralJudge:
    def __init__(
        self,
        model_name: str = "mistral-small-latest",
        threshold: float = 0.6,
    ):
        self.client = Mistral(api_key=MISTRAL_API_KEY)
        self.model_name = model_name
        self.threshold = threshold

        print(f"Using model: {model_name} (threshold={threshold})")

    def _build_judge_prompt(
        self,
        comment: ReviewComment,
        diff_context: str,
    ) -> str:
        return f"""You are a senior code reviewer evaluating whether a code review comment is valid.

## Code Change
{diff_context}

## Comment
File: {comment.filename}
Line: {comment.line_number}
Severity: {comment.severity}
Category: {comment.category}
Issue: {comment.issue}
Suggestion: {comment.suggestion}

## Score
- 0.0-0.3: False positive
- 0.4-0.5: Borderline
- 0.6-0.8: Valid issue
- 0.9-1.0: Critical issue

Respond only with valid JSON:

{{
  "confidence": <float>,
  "reasoning": "<brief explanation>"
}}"""

    def judge_comment(
        self,
        comment: ReviewComment,
        diff_context: str,
    ) -> JudgedComment:
        prompt = self._build_judge_prompt(comment, diff_context)

        try:
            response = self.client.chat.complete(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=256,
            )

            raw_text = response.choices[0].message.content.strip()

            if raw_text.startswith("```"):
                lines = raw_text.splitlines()

                if lines and lines[0].startswith("```"):
                    lines = lines[1:]

                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]

                raw_text = "\n".join(lines)

            data = json.loads(raw_text)

            confidence = float(data["confidence"])
            reasoning = data["reasoning"]

        except Exception as e:
            print(f"Judge failed: {e}")

            confidence = 0.7
            reasoning = "Judge unavailable. Keeping comment."

        return JudgedComment(
            comment=comment,
            confidence=round(confidence, 2),
            reasoning=reasoning,
            kept=confidence >= self.threshold,
        )

    def judge_all(
        self,
        comments: List[ReviewComment],
        diff_context: str,
    ) -> List[JudgedComment]:
        if not comments:
            print("No comments to review.")
            return []

        print(f"Reviewing {len(comments)} comment(s)...")

        judged = []

        for index, comment in enumerate(comments, start=1):
            print(
                f"[{index}/{len(comments)}] "
                f"{comment.filename}:{comment.line_number}"
            )

            result = self.judge_comment(comment, diff_context)

            print(
                f"Confidence: {result.confidence} "
                f"({'kept' if result.kept else 'filtered'})"
            )

            judged.append(result)

        kept = sum(result.kept for result in judged)
        filtered = len(judged) - kept

        print(f"Finished. Kept: {kept}, Filtered: {filtered}")

        return judged


def filter_comments(
    judged_comments: List[JudgedComment],
) -> List[ReviewComment]:
    return [item.comment for item in judged_comments if item.kept]