import requests
from requests.exceptions import RequestException
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def test_create_tenant_with_isolated_database():
    tenant_a = {"id": "tenant-a", "name": "Tenant A", "isolated": True}
    tenant_b = {"id": "tenant-b", "name": "Tenant B", "isolated": True}

    created_tenants = []

    try:
        # Create tenant-a
        resp_a = requests.post(
            f"{BASE_URL}/api/v1/tenants",
            json=tenant_a,
            timeout=TIMEOUT,
            verify=False,
        )
        assert resp_a.status_code == 201, f"Failed to create tenant-a: {resp_a.text}"
        data_a = resp_a.json()
        assert data_a.get("id") == tenant_a["id"]

        created_tenants.append(tenant_a["id"])

        # Create tenant-b
        resp_b = requests.post(
            f"{BASE_URL}/api/v1/tenants",
            json=tenant_b,
            timeout=TIMEOUT,
            verify=False,
        )
        assert resp_b.status_code == 201, f"Failed to create tenant-b: {resp_b.text}"
        data_b = resp_b.json()
        assert data_b.get("id") == tenant_b["id"]

        created_tenants.append(tenant_b["id"])

        # Verify tenant-a isolated database is provisioned by retrieving tenant info
        get_a = requests.get(
            f"{BASE_URL}/api/v1/tenants/{tenant_a['id']}",
            timeout=TIMEOUT,
            verify=False,
        )
        assert get_a.status_code == 200, f"Failed to retrieve tenant-a: {get_a.text}"
        tenant_a_data = get_a.json()
        assert tenant_a_data.get("id") == tenant_a["id"]
        # Check isolated flag present and true
        assert tenant_a_data.get("isolated") is True

        # Verify tenant-b isolated database is provisioned by retrieving tenant info
        get_b = requests.get(
            f"{BASE_URL}/api/v1/tenants/{tenant_b['id']}",
            timeout=TIMEOUT,
            verify=False,
        )
        assert get_b.status_code == 200, f"Failed to retrieve tenant-b: {get_b.text}"
        tenant_b_data = get_b.json()
        assert tenant_b_data.get("id") == tenant_b["id"]
        assert tenant_b_data.get("isolated") is True

    finally:
        # Cleanup: delete created tenants
        for t_id in created_tenants:
            try:
                del_resp = requests.delete(
                    f"{BASE_URL}/api/v1/tenants/{t_id}",
                    timeout=TIMEOUT,
                    verify=False,
                )
                # Deletion might return 200 or 400 if already deleted, accept both
                assert del_resp.status_code in (200, 400), f"Failed to delete tenant {t_id}: {del_resp.text}"
            except RequestException:
                pass

test_create_tenant_with_isolated_database()