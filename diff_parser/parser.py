import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class DiffHunk:
    header: str
    old_start: int
    new_start: int
    lines: List[str]


@dataclass
class FileDiff:
    filename: str
    old_filename: str
    change_type: str
    hunks: List[DiffHunk] = field(default_factory=list)
    raw_diff: str = ""


def parse_diff(raw_diff: str) -> List[FileDiff]:
    file_diffs = []

    sections = re.split(r"(?=^diff --git)", raw_diff, flags=re.MULTILINE)

    for section in sections:
        if not section.strip():
            continue

        file_diff = _parse_file_section(section)
        if file_diff is not None:
            file_diffs.append(file_diff)

    return file_diffs


def _parse_file_section(section: str) -> FileDiff | None:
    lines = section.splitlines()

    match = re.match(r"diff --git a/(.*) b/(.*)", lines[0])
    if not match:
        return None

    old_filename, new_filename = match.groups()

    change_type = "modified"

    for line in lines[:10]:
        if line.startswith("new file mode"):
            change_type = "added"
        elif line.startswith("deleted file mode"):
            change_type = "deleted"
        elif old_filename != new_filename:
            change_type = "renamed"

    file_diff = FileDiff(
        filename=new_filename,
        old_filename=old_filename,
        change_type=change_type,
        raw_diff=section,
    )

    hunk_pattern = re.compile(
        r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@",
        re.MULTILINE,
    )

    matches = list(hunk_pattern.finditer(section))

    for i, match in enumerate(matches):
        content_start = match.end()
        content_end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(section)
        )

        hunk_body = section[content_start:content_end]

        hunk_lines = [
            line
            for line in hunk_body.splitlines()
            if line.startswith(("+", "-", " "))
        ]

        file_diff.hunks.append(
            DiffHunk(
                header=match.group(0),
                old_start=int(match.group(1)),
                new_start=int(match.group(2)),
                lines=hunk_lines,
            )
        )

    return file_diff


def format_hunk_for_llm(file_diff: FileDiff, hunk: DiffHunk) -> str:
    added = [line[1:] for line in hunk.lines if line.startswith("+")]
    removed = [line[1:] for line in hunk.lines if line.startswith("-")]

    return f"""
File: {file_diff.filename}
Change type: {file_diff.change_type}
Location: {hunk.header}
Start line: {hunk.new_start}

Removed:
{chr(10).join(removed) if removed else "(none)"}

Added:
{chr(10).join(added) if added else "(none)"}
""".strip()