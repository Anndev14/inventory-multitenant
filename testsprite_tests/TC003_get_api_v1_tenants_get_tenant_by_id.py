import requests
import time

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def create_tenant(tenant_id, tenant_name, isolated=False):
    url = f"{BASE_URL}/api/v1/tenants"
    body = {"id": tenant_id, "name": tenant_name, "isolated": isolated}
    resp = requests.post(url, json=body, verify=False, timeout=TIMEOUT)
    return resp

def delete_tenant(tenant_id):
    url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
    resp = requests.delete(url, verify=False, timeout=TIMEOUT)
    return resp

def test_get_api_v1_tenants_get_tenant_by_id():
    # Create two tenants tenant_a and tenant_b
    tenant_a_id = "tenant_a"
    tenant_b_id = "tenant_b"
    try:
        # Ensure tenant_a
        resp_ta = create_tenant(tenant_a_id, "Tenant A", isolated=False)
        assert resp_ta.status_code in (201, 400), f"Unexpected status creating tenant_a: {resp_ta.status_code}"
        # Ensure tenant_b
        resp_tb = create_tenant(tenant_b_id, "Tenant B", isolated=False)
        assert resp_tb.status_code in (201, 400), f"Unexpected status creating tenant_b: {resp_tb.status_code}"

        # GET existing tenant tenant_a - expect 200 with tenant details
        url_get_a = f"{BASE_URL}/api/v1/tenants/{tenant_a_id}"
        resp_get_a = requests.get(url_get_a, verify=False, timeout=TIMEOUT)
        assert resp_get_a.status_code == 200, f"Expected 200 for existing tenant, got {resp_get_a.status_code}"
        data_a = resp_get_a.json()
        assert data_a.get("id") == tenant_a_id
        assert "name" in data_a

        # GET existing tenant tenant_b - expect 200 with tenant details
        url_get_b = f"{BASE_URL}/api/v1/tenants/{tenant_b_id}"
        resp_get_b = requests.get(url_get_b, verify=False, timeout=TIMEOUT)
        assert resp_get_b.status_code == 200, f"Expected 200 for existing tenant, got {resp_get_b.status_code}"
        data_b = resp_get_b.json()
        assert data_b.get("id") == tenant_b_id
        assert "name" in data_b

        # GET non-existent tenant - expect 400 response
        non_existent_tenant = "tenant_nonexistent_123"
        url_get_nonexist = f"{BASE_URL}/api/v1/tenants/{non_existent_tenant}"
        resp_get_nonexist = requests.get(url_get_nonexist, verify=False, timeout=TIMEOUT)
        assert resp_get_nonexist.status_code == 400, f"Expected 400 for non-existing tenant, got {resp_get_nonexist.status_code}"
    finally:
        # Cleanup tenants if possible
        try:
            delete_tenant(tenant_a_id)
        except Exception:
            pass
        try:
            delete_tenant(tenant_b_id)
        except Exception:
            pass

test_get_api_v1_tenants_get_tenant_by_id()