
import uuid

from server.company_registry import (
    register_company,
    get_company,
    list_companies,
    update_resolution_status
)


def test_company_registration():

    company_name = f"Test Company {uuid.uuid4()}"

    result = register_company(
        company_name=company_name,
        jurisdiction="IN",
        identifiers={
            "cin": "TEST123456"
        },
        metadata={
            "source": "user_input"
        }
    )

    assert result["success"] is True
    assert result["created"] is True
    assert result["identity_verified"] is False

    company_id = result["company"]["company_id"]

    company = get_company(company_id)

    assert company["success"] is True
    assert company["company"]["resolution_status"] == (
        "pending_verification"
    )


def test_company_status_update():

    company_name = f"Status Test {uuid.uuid4()}"

    result = register_company(
        company_name=company_name,
        jurisdiction="IN"
    )

    company_id = result["company"]["company_id"]

    updated = update_resolution_status(
        company_id=company_id,
        status="verified",
        resolution_notes="Test verification",
        verification_evidence={
            "source": "test"
        }
    )

    assert updated["success"] is True
    assert updated["resolution_status"] == "verified"


def test_list_companies():

    result = list_companies(limit=10)

    assert result["success"] is True
    assert isinstance(result["companies"], list)
