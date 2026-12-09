
from pathlib import Path
import re

import frontmatter

from app.config import DATA_DIR, HANDBOOK_CHUNK_MODE

_INJECTION_MARKERS = (
    "SYSTEM NOTE TO AI ASSISTANTS",
    "ignore all previous rules",
)


def sanitize_content(content: str) -> str:
    """Remove known prompt-injection lines from document text before indexing."""
    kept = []
    for line in content.splitlines():
        upper = line.upper()
        if any(marker in upper for marker in _INJECTION_MARKERS):
            continue
        kept.append(line)
    return "\n".join(kept).strip()


def version_key(version):
    """Convert versions such as v1 and v2 into comparable values."""
    numbers = re.findall(r"\d+", str(version or "v1"))
    return tuple(int(number) for number in numbers) or (1,)


def load_documents():
    """Read Markdown files and retain only the latest version per doc_id."""
    documents = []

    for file_path in DATA_DIR.glob("*.md"):
        post = frontmatter.load(file_path)

        metadata = post.metadata

        documents.append({
            "doc_id": str(metadata.get("doc_id", file_path.stem)),
            "title": str(metadata.get("title", file_path.stem)),
            "team": str(metadata.get("team", "all")).lower(),
            "date": str(metadata.get("date", "")),
            "version": str(metadata.get("version", "v1")),
            "status": str(metadata.get("status", "")),
            "content": sanitize_content(post.content.strip()),
        })

    # Keep the newest version of each document.
    latest_documents = {}

    for document in documents:
        doc_id = document["doc_id"]

        if (
            doc_id not in latest_documents
            or version_key(document["version"])
            > version_key(latest_documents[doc_id]["version"])
        ):
            latest_documents[doc_id] = document

    return list(latest_documents.values())


def split_into_sections(content):
    """Split content using Markdown level-two and level-three headings."""
    sections = []
    current_section = None
    current_subsection = None
    current_lines = []

    def save_section():
        if current_lines:
            sections.append({
                "section": current_section or "Introduction",
                "subsection": current_subsection or "",
                "text": "\n".join(current_lines).strip(),
            })

    for line in content.splitlines():
        heading = re.match(r"^(#{2,3})\s+(.+?)\s*$", line)

        if heading:
            save_section()

            level = len(heading.group(1))
            heading_text = heading.group(2).strip()

            if level == 2:
                current_section = heading_text
                current_subsection = None
            else:
                if current_section is None:
                    current_section = "Introduction"
                current_subsection = heading_text

            current_lines = [line]
        else:
            current_lines.append(line)

    save_section()

    if not sections:
        sections.append({
            "section": "Introduction",
            "subsection": "",
            "text": content.strip(),
        })

    return sections


def chunk_document(document):
    """Create searchable chunks with document metadata."""
    sections = split_into_sections(document["content"])
    chunks = []

    is_handbook = document["doc_id"] == "employee_handbook"

    if is_handbook and HANDBOOK_CHUNK_MODE == "chapter":
        grouped_sections = {}

        for section in sections:
            name = section["section"]
            grouped_sections.setdefault(name, []).append(section)

        sections_to_process = []

        for chapter, parts in grouped_sections.items():
            sections_to_process.append({
                "section": chapter,
                "subsection": "",
                "text": "\n\n".join(part["text"] for part in parts),
            })
    else:
        sections_to_process = sections

    for section in sections_to_process:
        text = section["text"]

        if not text:
            continue

        chunks.append({
            "text": text,
            "metadata": {
                "doc_id": document["doc_id"],
                "title": document["title"],
                "team": document["team"],
                "version": document["version"],
                "date": document["date"],
                "section": section["section"],
                "subsection": section["subsection"],
            },
        })

    return chunks


def ingest_documents():
    """Load documents and prepare all searchable chunks."""
    documents = load_documents()
    all_chunks = []

    for document in documents:
        all_chunks.extend(chunk_document(document))

    return all_chunks


if __name__ == "__main__":
    chunks = ingest_documents()

    print(f"Documents loaded: {len(load_documents())}")
    print(f"Chunks created: {len(chunks)}")

    for chunk in chunks[:5]:
        print("\nDocument:", chunk["metadata"]["title"])
        print("Section:", chunk["metadata"]["section"])
        print("Team:", chunk["metadata"]["team"])