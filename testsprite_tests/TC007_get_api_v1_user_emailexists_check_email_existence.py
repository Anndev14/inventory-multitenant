import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30
HEADERS_COMMON = {"Content-Type": "application/json"}


def create_tenant(tenant_id: str, tenant_name: str, isolated: bool):
    url = f"{BASE_URL}/api/v1/tenants"
    body = {"id": tenant_id, "name": tenant_name, "isolated": isolated}
    res = requests.post(url, json=body, timeout=TIMEOUT, headers=HEADERS_COMMON, verify=False)
    return res


def delete_tenant(tenant_id: str):
    url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
    res = requests.delete(url, timeout=TIMEOUT, headers=HEADERS_COMMON, verify=False)
    return res


def register_user(tenant: str, user_name: str, email: str, password: str):
    url = f"{BASE_URL}/api/v1/user/register"
    headers = HEADERS_COMMON.copy()
    headers["tenant"] = tenant
    body = {"email": email, "userName": user_name, "password": password}
    res = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
    return res


def login_user(tenant: str, email: str, password: str):
    url = f"{BASE_URL}/api/v1/user/login"
    headers = HEADERS_COMMON.copy()
    headers["tenant"] = tenant
    body = {"email": email, "password": password}
    res = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
    return res


def get_email_exists(tenant: str, token: str, email: str):
    url = f"{BASE_URL}/api/v1/user/emailexists"
    headers = {"tenant": tenant, "Authorization": f"Bearer {token}"}
    params = {"email": email}
    res = requests.get(url, headers=headers, params=params, timeout=TIMEOUT, verify=False)
    return res


def test_tc007_get_api_v1_user_emailexists_check_email_existence():
    tenant_a = f"tenant_a_{uuid.uuid4().hex[:8]}"
    tenant_b = f"tenant_b_{uuid.uuid4().hex[:8]}"
    # User details for tenant_a and tenant_b
    user_a_email = f"usera_{uuid.uuid4().hex[:8]}@test.com"
    user_b_email = f"userb_{uuid.uuid4().hex[:8]}@test.com"
    user_password = "Test@1234!"
    user_a_name = "user_a"
    user_b_name = "user_b"

    # Create tenants tenant_a and tenant_b (no auth required for tenant creation)
    res_create_tenant_a = create_tenant(tenant_a, "Tenant A", isolated=False)
    assert res_create_tenant_a.status_code == 201, f"Failed to create tenant_a: {res_create_tenant_a.text}"
    res_create_tenant_b = create_tenant(tenant_b, "Tenant B", isolated=False)
    assert res_create_tenant_b.status_code == 201, f"Failed to create tenant_b: {res_create_tenant_b.text}"

    try:
        # Register user in tenant_a
        res_reg_a = register_user(tenant_a, user_a_name, user_a_email, user_password)
        assert res_reg_a.status_code == 200, f"Failed to register user in tenant_a: {res_reg_a.text}"
        token_a = res_reg_a.json().get("token")
        assert token_a, "No token received for user in tenant_a"

        # Register user in tenant_b
        res_reg_b = register_user(tenant_b, user_b_name, user_b_email, user_password)
        assert res_reg_b.status_code == 200, f"Failed to register user in tenant_b: {res_reg_b.text}"
        token_b = res_reg_b.json().get("token")
        assert token_b, "No token received for user in tenant_b"

        # Verify email existence in tenant_a (should be True)
        res_email_exists_a = get_email_exists(tenant_a, token_a, user_a_email)
        assert res_email_exists_a.status_code == 200, f"Email exists check failed tenant_a: {res_email_exists_a.text}"
        exists_a = res_email_exists_a.json()
        assert exists_a is True, f"Email {user_a_email} should exist in tenant_a but got {exists_a}"

        # Verify email existence in tenant_b for tenant_a's email (should be False or return 200 False)
        res_email_exists_b = get_email_exists(tenant_b, token_b, user_a_email)
        assert res_email_exists_b.status_code == 200, f"Email exists check failed tenant_b: {res_email_exists_b.text}"
        exists_b = res_email_exists_b.json()
        # Tenant isolation: tenant_b should NOT see tenant_a's user email
        assert exists_b is False, f"Email {user_a_email} should NOT exist in tenant_b but got {exists_b}"

    finally:
        # Cleanup: Delete tenants tenant_a and tenant_b
        delete_tenant(tenant_a)
        delete_tenant(tenant_b)


test_tc007_get_api_v1_user_emailexists_check_email_existence()
