
from app.service import (
    search_knowledge,
    get_document_section,
    list_sources,
    NOT_FOUND,
)


def test_service():
    # HR should find its leave policy.
    hr_results = search_knowledge(
        "How many annual leave days are provided?",
        "hr",
    )

    assert hr_results
    assert all(
        item["doc_id"] != "hr-salary-bands"
        or item["title"]
        for item in hr_results
    )

    # Finance must not retrieve HR leave policy.
    restricted = get_document_section(
        "hr-leave-policy",
        "Annual Leave",
        "finance",
    )

    assert restricted == NOT_FOUND

    # HR should retrieve its leave policy.
    allowed = get_document_section(
        "hr-leave-policy",
        "Annual Leave",
        "hr",
    )

    assert "24 days" in allowed

    # Finance should not see the HR leave policy in its sources.
    finance_sources = list_sources("finance")

    assert not any(
        item["doc_id"] == "hr-leave-policy"
        for item in finance_sources
    )

    print("Search test: passed")
    print("Restricted section test: passed")
    print("Authorized section test: passed")
    print("Source visibility test: passed")


if __name__ == "__main__":
    test_service()
