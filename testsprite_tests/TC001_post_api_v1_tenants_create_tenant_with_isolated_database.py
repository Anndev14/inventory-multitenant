import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def test_post_api_v1_tenants_create_tenant_with_isolated_database():
    tenant_id = f"tenant_{uuid.uuid4().hex[:8]}"
    tenant_data = {
        "id": tenant_id,
        "name": "Tenant Isolated DB Test",
        "isolated": True
    }
    url = f"{BASE_URL}/api/v1/tenants"

    # No auth or tenant header required for tenant creation as per PRD
    try:
        response = requests.post(url, json=tenant_data, timeout=TIMEOUT, verify=False)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 201, f"Expected status 201, got {response.status_code}"
    json_data = response.json()
    assert "id" in json_data, "Response JSON does not contain 'id'"
    assert json_data["id"] == tenant_id, f"Response tenant ID '{json_data['id']}' does not match request '{tenant_id}'"

    # Cleanup - delete the created tenant to prevent leftover data
    try:
        delete_url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        del_resp = requests.delete(delete_url, timeout=TIMEOUT, verify=False)
        # TenantsController currently has no authorization, so delete should succeed without auth
        assert del_resp.status_code == 200, f"Cleanup tenant delete expected 200, got {del_resp.status_code}"
    except requests.RequestException as e:
        # Can't raise in finally/cleanup, but log/assertion is enough
        assert False, f"Cleanup delete request failed: {e}"

test_post_api_v1_tenants_create_tenant_with_isolated_database()
