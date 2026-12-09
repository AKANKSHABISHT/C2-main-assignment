
from fastapi import HTTPException
from app.auth import authenticate


def test_authentication():
    assert authenticate("Bearer hr_key") == "hr"
    assert authenticate("Bearer finance_key") == "finance"
    assert authenticate("Bearer general_key") == "general"

    for key in [
        None,
        "Bearer invalid_key",
        "Bearer revoked_key",
        "InvalidFormat hr_key",
    ]:
        try:
            authenticate(key)
            raise AssertionError(f"Key should have been rejected: {key}")
        except HTTPException as error:
            assert error.status_code == 401

    print("All authentication tests passed!")


if __name__ == "__main__":
    test_authentication()
