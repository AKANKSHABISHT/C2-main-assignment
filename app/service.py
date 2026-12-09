
from app.config import TEAM_ACCESS
from app.store import search_chunks, get_collection
from app.audit import log_event


NOT_FOUND = "I don't know based on the available documents."


def search_knowledge(query: str, team: str, k: int = 5):
    """Search knowledge available to the requesting team."""

    try:
        if not query or not query.strip():
            log_event(team, "search_knowledge", "", "invalid_query")
            return []

        results = search_chunks(query, team, k)

        log_event(
            team,
            "search_knowledge",
            query,
            "success" if results else "not_found",
        )

        return [
            {
                "doc_id": result["metadata"]["doc_id"],
                "title": result["metadata"]["title"],
                "section": result["metadata"]["section"],
                "subsection": result["metadata"]["subsection"],
                "snippet": result["text"][:500],
            }
            for result in results
        ]

    except Exception:
        log_event(team, "search_knowledge", query, "error")
        raise


def get_document_section(doc_id: str, section: str, team: str):
    """Retrieve a section only if its document is visible to the team."""

    allowed_teams = TEAM_ACCESS.get(team)

    if not allowed_teams:
        log_event(team, "get_document_section", doc_id, "unauthorized")
        return NOT_FOUND

    collection = get_collection()

    # Restrict the database query before retrieving document text.
    records = collection.get(
        where={
            "$and": [
                {"doc_id": doc_id},
                {"team": {"$in": allowed_teams}},
            ]
        },
        include=["documents", "metadatas"],
    )

    matching_sections = []

    for content, metadata in zip(
        records["documents"],
        records["metadatas"],
    ):
        if (
            metadata["section"].lower() == section.lower()
            or metadata.get("subsection", "").lower() == section.lower()
        ):
            matching_sections.append(content)

    if not matching_sections:
        log_event(
            team,
            "get_document_section",
            f"{doc_id}:{section}",
            "not_found",
        )
        return NOT_FOUND

    log_event(
        team,
        "get_document_section",
        f"{doc_id}:{section}",
        "success",
    )

    return "\n\n".join(matching_sections)


def list_sources(team: str):
    """List only document sources visible to the requesting team."""

    allowed_teams = TEAM_ACCESS.get(team)

    if not allowed_teams:
        log_event(team, "list_sources", "", "unauthorized")
        return []

    collection = get_collection()

    records = collection.get(
        where={"team": {"$in": allowed_teams}},
        include=["metadatas"],
    )

    sources = {}

    for metadata in records["metadatas"]:
        doc_id = metadata["doc_id"]

        sources[doc_id] = {
            "doc_id": doc_id,
            "title": metadata["title"],
        }

    result = list(sources.values())

    log_event(
        team,
        "list_sources",
        "",
        "success" if result else "not_found",
    )

    return result
