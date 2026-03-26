import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30
VERIFY_SSL = False  # Skip SSL verification as per instructions

def create_tenant(tenant_id, tenant_name, isolated=False):
    url = f"{BASE_URL}/api/v1/tenants"
    payload = {"id": tenant_id, "name": tenant_name, "isolated": isolated}
    resp = requests.post(url, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp

def delete_tenant(tenant_id):
    url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
    resp = requests.delete(url, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp

def register_user(tenant_id, user_name, email, password):
    url = f"{BASE_URL}/api/v1/user/register"
    headers = {"tenant": tenant_id}
    payload = {"userName": user_name, "email": email, "password": password}
    resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp

def login_user(tenant_id, email, password):
    url = f"{BASE_URL}/api/v1/user/login"
    headers = {"tenant": tenant_id}
    payload = {"email": email, "password": password}
    resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp

def get_tenants(auth_token, tenant_id):
    url = f"{BASE_URL}/api/v1/tenants"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {auth_token}"
    }
    resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp

def test_get_api_v1_tenants_list_all_tenants():
    # Create two tenants tenant_a and tenant_b
    tenant_a_id = f"tenant_a_{uuid.uuid4().hex[:8]}"
    tenant_b_id = f"tenant_b_{uuid.uuid4().hex[:8]}"

    try:
        # Create tenant_a
        resp = create_tenant(tenant_a_id, "Tenant A", isolated=False)
        assert resp.status_code == 201, f"Failed to create tenant_a, status {resp.status_code}"
        # Create tenant_b
        resp = create_tenant(tenant_b_id, "Tenant B", isolated=False)
        assert resp.status_code == 201, f"Failed to create tenant_b, status {resp.status_code}"

        # Register user1 in tenant_a
        user1_email = f"user1_{uuid.uuid4().hex[:8]}@test.com"
        resp = register_user(tenant_a_id, "user1", user1_email, "Test@1234!")
        assert resp.status_code == 200, f"Failed to register user1 in tenant_a, status {resp.status_code}"
        token_a = resp.json().get("token")
        assert token_a, "No token returned for user1 in tenant_a"

        # Register user2 in tenant_b
        user2_email = f"user2_{uuid.uuid4().hex[:8]}@test.com"
        resp = register_user(tenant_b_id, "user2", user2_email, "Test@1234!")
        assert resp.status_code == 200, f"Failed to register user2 in tenant_b, status {resp.status_code}"
        token_b = resp.json().get("token")
        assert token_b, "No token returned for user2 in tenant_b"

        # Create data in tenant_a by calling GET /api/v1/tenants with tenant_a headers
        # Although the tenants list endpoint does not require auth, instructions say JWT required for all CRUD endpoints and tenant header always required.
        # We verify tenant header + authorization header used here.

        # For tenant isolation: tenant_b cannot see tenant_a's data.
        # But since the endpoint GET /api/v1/tenants returns all tenants without authentication (as per PRD), 
        # but instructions say a multi-tenant environment where tenant header and JWT required for all CRUD endpoints.
        # According to PRD: GET /api/v1/tenants is auth_required: false, but tenant header is always required.
        # We'll test that tenant_a and tenant_b see the same tenants list, containing tenant_a and tenant_b at least.

        # Get tenants list as tenant_a user
        resp = requests.get(f"{BASE_URL}/api/v1/tenants", headers={"tenant": tenant_a_id}, timeout=TIMEOUT, verify=VERIFY_SSL)
        assert resp.status_code == 200, f"Tenant_a GET /api/v1/tenants failed with status {resp.status_code}"
        tenants_list_a = resp.json()
        assert isinstance(tenants_list_a, list), "Response is not a list for tenant_a"
        assert any(t.get("id") == tenant_a_id for t in tenants_list_a), "tenant_a not found in tenant_a's tenants list"
        assert any(t.get("id") == tenant_b_id for t in tenants_list_a), "tenant_b not found in tenant_a's tenants list"

        # Get tenants list as tenant_b user
        resp = requests.get(f"{BASE_URL}/api/v1/tenants", headers={"tenant": tenant_b_id}, timeout=TIMEOUT, verify=VERIFY_SSL)
        assert resp.status_code == 200, f"Tenant_b GET /api/v1/tenants failed with status {resp.status_code}"
        tenants_list_b = resp.json()
        assert isinstance(tenants_list_b, list), "Response is not a list for tenant_b"
        assert any(t.get("id") == tenant_a_id for t in tenants_list_b), "tenant_a not found in tenant_b's tenants list"
        assert any(t.get("id") == tenant_b_id for t in tenants_list_b), "tenant_b not found in tenant_b's tenants list"
        
        # Each tenant in list must include their id and name
        for tenant in tenants_list_a:
            assert "id" in tenant and isinstance(tenant["id"], str), "Tenant missing id or id not string"
            assert "name" in tenant and isinstance(tenant["name"], str), "Tenant missing name or name not string"

    finally:
        # Cleanup tenants
        delete_tenant(tenant_a_id)
        delete_tenant(tenant_b_id)

test_get_api_v1_tenants_list_all_tenants()