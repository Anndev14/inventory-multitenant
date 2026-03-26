import requests
import uuid

BASE_URL = "https://localhost:5001/api/v1"
REQUEST_TIMEOUT = 30


def test_post_api_v1_tenants_create_new_tenant():
    session = requests.Session()
    session.verify = False  # Ignore SSL cert errors per instructions

    # Generate unique tenant ID and name
    tenant_id = f"testtenant-{uuid.uuid4().hex[:8]}"
    tenant_name = f"Test Tenant {uuid.uuid4().hex[:6]}"
    isolated_flag = True

    tenant_payload = {
        "id": tenant_id,
        "name": tenant_name,
        "isolated": isolated_flag
    }

    # Create new tenant - should succeed with 201
    create_tenant_response = session.post(
        f"{BASE_URL}/tenants",
        json=tenant_payload,
        timeout=REQUEST_TIMEOUT
    )
    try:
        assert create_tenant_response.status_code == 201, \
            f"Expected 201 Created, got {create_tenant_response.status_code}: {create_tenant_response.text}"
        tenant_data = create_tenant_response.json()
        assert tenant_data.get("id") == tenant_id or tenant_data.get("tenantId") == tenant_id, \
            f"Tenant ID in response does not match request: {tenant_data}"
        # 'isolated' flag might be reflected too - check if present
        if "isolated" in tenant_data:
            assert tenant_data["isolated"] == isolated_flag, "Isolated flag mismatch in response"

        # Attempt to create the same tenant again - should fail with 400
        duplicate_response = session.post(
            f"{BASE_URL}/tenants",
            json=tenant_payload,
            timeout=REQUEST_TIMEOUT
        )
        assert duplicate_response.status_code == 400, \
            f"Expected 400 Bad Request for duplicate tenant creation, got {duplicate_response.status_code}: {duplicate_response.text}"

    finally:
        # Cleanup: delete the tenant created to avoid side effects
        delete_response = session.delete(
            f"{BASE_URL}/tenants/{tenant_id}",
            timeout=REQUEST_TIMEOUT
        )
        # Delete might return 200 or 400 if already deleted, ignore exceptions here
        if delete_response.status_code not in (200, 400):
            raise AssertionError(f"Unexpected status code deleting tenant: {delete_response.status_code} {delete_response.text}")


test_post_api_v1_tenants_create_new_tenant()