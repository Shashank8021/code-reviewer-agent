from dataclasses import dataclass
from typing import List


@dataclass
class CodeChunk:
    chunk_id: str
    filename: str
    content: str
    start_line: int
    end_line: int
    chunk_type: str


def chunk_file(
    filename: str,
    content: str,
    chunk_size: int = 40,
) -> List[CodeChunk]:
    if filename.endswith(".py"):
        chunks = _chunk_by_function(filename, content)
        if chunks:
            return chunks

    return _chunk_by_lines(filename, content, chunk_size)


def _chunk_by_function(filename: str, content: str) -> List[CodeChunk]:
    lines = content.splitlines()

    chunks = []
    current_lines = []
    current_start = 0
    current_type = "block"
    chunk_index = 0

    for i, line in enumerate(lines):
        is_new_block = (
            line.startswith("def ")
            or line.startswith("class ")
            or line.startswith("async def ")
        )

        if is_new_block and current_lines:
            chunk_content = "\n".join(current_lines).strip()

            if chunk_content:
                chunks.append(
                    CodeChunk(
                        chunk_id=f"{filename}::chunk_{chunk_index}",
                        filename=filename,
                        content=chunk_content,
                        start_line=current_start,
                        end_line=i - 1,
                        chunk_type=current_type,
                    )
                )
                chunk_index += 1

            current_lines = [line]
            current_start = i
            current_type = "function" if "def " in line else "class"
        else:
            current_lines.append(line)

    if current_lines:
        chunk_content = "\n".join(current_lines).strip()

        if chunk_content:
            chunks.append(
                CodeChunk(
                    chunk_id=f"{filename}::chunk_{chunk_index}",
                    filename=filename,
                    content=chunk_content,
                    start_line=current_start,
                    end_line=len(lines) - 1,
                    chunk_type=current_type,
                )
            )

    return chunks


def _chunk_by_lines(
    filename: str,
    content: str,
    chunk_size: int,
) -> List[CodeChunk]:
    lines = content.splitlines()
    chunks = []

    for i in range(0, len(lines), chunk_size):
        chunk_content = "\n".join(lines[i:i + chunk_size]).strip()

        if not chunk_content:
            continue

        chunks.append(
            CodeChunk(
                chunk_id=f"{filename}::lines_{i}_{i + chunk_size}",
                filename=filename,
                content=chunk_content,
                start_line=i,
                end_line=min(i + chunk_size, len(lines)) - 1,
                chunk_type="block",
            )
        )

    return chunks