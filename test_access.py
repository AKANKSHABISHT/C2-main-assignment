
from app.store import search_chunks


def test_team_access():
    print("\n--- HR access test ---")

    hr_results = search_chunks(
        query="What is the annual leave entitlement?",
        team="hr",
        k=5,
    )

    for result in hr_results:
        print(
            result["metadata"]["title"],
            "|",
            result["metadata"]["team"],
        )

    assert all(
        result["metadata"]["team"] in ["hr", "all"]
        for result in hr_results
    )

    print("\n--- Finance access test ---")

    finance_results = search_chunks(
        query="What is the annual leave entitlement?",
        team="finance",
        k=5,
    )

    for result in finance_results:
        print(
            result["metadata"]["title"],
            "|",
            result["metadata"]["team"],
        )

    assert all(
        result["metadata"]["team"] in ["finance", "all"]
        for result in finance_results
    )

    assert not any(
        result["metadata"]["doc_id"] == "hr-leave-policy"
        for result in finance_results
    )

    print("\nAll team access tests passed!")


if __name__ == "__main__":
    test_team_access()