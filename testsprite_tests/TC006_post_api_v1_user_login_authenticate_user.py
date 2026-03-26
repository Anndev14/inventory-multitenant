import requests
import uuid

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30
VERIFY_SSL = False  # Ignore SSL certificate errors as per instructions

def test_post_api_v1_user_login_authenticate_user():
    tenant_id = f"tenant-{uuid.uuid4()}"
    user_email = f"user_{uuid.uuid4()}@example.com"
    user_name = f"user{uuid.uuid4().hex[:6]}"
    valid_password = "Test@1234"
    invalid_password = "WrongPass@1"

    headers_tenant = {"tenant": tenant_id}

    # 1. Create tenant
    tenant_payload = {
        "id": tenant_id,
        "name": "Test Tenant for Login API",
        "isolated": True
    }
    resp = requests.post(
        f"{BASE_URL}/tenants",
        json=tenant_payload,
        timeout=TIMEOUT,
        verify=VERIFY_SSL
    )
    assert resp.status_code == 201, f"Failed to create tenant: {resp.text}"

    try:
        # 2. Register user for that tenant
        register_payload = {
            "email": user_email,
            "userName": user_name,
            "password": valid_password
        }
        resp = requests.post(
            f"{BASE_URL}/user/register",
            headers=headers_tenant,
            json=register_payload,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 200, f"User registration failed: {resp.text}"
        user_dto = resp.json()
        assert "email" in user_dto and user_dto["email"].lower() == user_email.lower()
        assert "userName" in user_dto and user_dto["userName"] == user_name
        assert "token" in user_dto and isinstance(user_dto["token"], str) and user_dto["token"]

        # 3. Login with valid credentials
        login_payload_valid = {
            "email": user_email,
            "password": valid_password
        }
        resp = requests.post(
            f"{BASE_URL}/user/login",
            headers=headers_tenant,
            json=login_payload_valid,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 200, f"Login with valid credentials failed: {resp.text}"
        user_login_dto = resp.json()
        assert "email" in user_login_dto and user_login_dto["email"].lower() == user_email.lower()
        assert "userName" in user_login_dto and user_login_dto["userName"] == user_name
        assert "token" in user_login_dto and isinstance(user_login_dto["token"], str) and user_login_dto["token"]

        # 4. Login with invalid credentials (wrong password)
        login_payload_invalid = {
            "email": user_email,
            "password": invalid_password
        }
        resp = requests.post(
            f"{BASE_URL}/user/login",
            headers=headers_tenant,
            json=login_payload_invalid,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 401, f"Login with invalid credentials did not fail as expected: {resp.text}"

    finally:
        # Cleanup: Delete the tenant - no auth required for tenant deletion as per docs
        requests.delete(
            f"{BASE_URL}/tenants/{tenant_id}",
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )

test_post_api_v1_user_login_authenticate_user()