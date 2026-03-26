import requests

BASE_URL = "https://localhost:5001"
TIMEOUT = 30


def test_post_api_v1_user_register_new_user_with_tenant_header():
    tenant_id = "tenant_a"
    url_tenant = f"{BASE_URL}/api/v1/tenants"
    url_register = f"{BASE_URL}/api/v1/user/register"

    # Create tenant tenant_a (no auth required)
    tenant_data = {"id": tenant_id, "name": "Tenant A", "isolated": False}
    try:
        r_create_tenant = requests.post(url_tenant, json=tenant_data, timeout=TIMEOUT, verify=False)
        assert r_create_tenant.status_code in (201, 400), f"Unexpected status when creating tenant: {r_create_tenant.status_code}"
        # 400 is acceptable if tenant already exists
    except requests.RequestException as e:
        assert False, f"Exception creating tenant: {e}"

    # Register new user in tenant_a
    user_data = {
        "userName": "user1",
        "email": "user1@test.com",
        "password": "Test@1234!"
    }
    headers = {
        "tenant": tenant_id,
        "Content-Type": "application/json"
    }

    try:
        r_register = requests.post(url_register, json=user_data, headers=headers, timeout=TIMEOUT, verify=False)
        assert r_register.status_code == 200, f"Expected 200 OK, got {r_register.status_code}, response: {r_register.text}"

        json_resp = r_register.json()
        # Validate required fields in response: email, userName, token
        assert "email" in json_resp and json_resp["email"] == user_data["email"]
        assert "userName" in json_resp and json_resp["userName"] == user_data["userName"]
        assert "token" in json_resp and isinstance(json_resp["token"], str) and len(json_resp["token"]) > 0
    except requests.RequestException as e:
        assert False, f"Exception during user registration: {e}"
    finally:
        # Cleanup: Delete user is not in API, so no cleanup for user
        # Delete tenant to clean up
        try:
            r_delete = requests.delete(f"{url_tenant}/{tenant_id}", timeout=TIMEOUT, verify=False)
            assert r_delete.status_code in (200, 400)
            # 400 if tenant not found (already deleted)
        except requests.RequestException:
            pass


test_post_api_v1_user_register_new_user_with_tenant_header()