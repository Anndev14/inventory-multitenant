import requests
import urllib3
import uuid

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30

def test_post_api_v1_user_register_new_user():
    tenant_id = f"tenant-{uuid.uuid4().hex[:8]}"
    tenant_payload = {
        "id": tenant_id,
        "name": "Test Tenant",
        "isolated": True
    }
    # Create tenant
    try:
        res_tenant = requests.post(
            f"{BASE_URL}/tenants",
            json=tenant_payload,
            timeout=TIMEOUT,
            verify=False
        )
        assert res_tenant.status_code == 201, f"Failed to create tenant: {res_tenant.text}"
    except Exception as e:
        raise Exception(f"Tenant creation failed: {str(e)}")

    # Prepare user data for registration
    user_email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"
    user_username = f"user{uuid.uuid4().hex[:6]}"
    valid_password = "Test@1234"

    headers = {
        "tenant": tenant_id,
        "Content-Type": "application/json"
    }
    user_data = {
        "email": user_email,
        "userName": user_username,
        "password": valid_password
    }

    # 1. Test successful user registration (expect 200 with UserDto)
    try:
        res_register = requests.post(
            f"{BASE_URL}/user/register",
            headers=headers,
            json=user_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert res_register.status_code == 200, f"User registration failed: {res_register.text}"
        json_data = res_register.json()
        assert isinstance(json_data, dict), "Response is not a JSON object"
        assert "email" in json_data and json_data["email"].lower() == user_email.lower()
        assert "userName" in json_data and json_data["userName"] == user_username
        assert "token" in json_data and isinstance(json_data["token"], str) and len(json_data["token"]) > 0
    except Exception as e:
        # Delete tenant before raising if any failure
        requests.delete(f"{BASE_URL}/tenants/{tenant_id}", timeout=TIMEOUT, verify=False)
        raise Exception(f"Successful user registration test failed: {str(e)}")

    # 2. Test registration with duplicate email (expect 400)
    try:
        res_dup = requests.post(
            f"{BASE_URL}/user/register",
            headers=headers,
            json=user_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert res_dup.status_code == 400, f"Duplicate email registration should be 400 but got {res_dup.status_code}"
    except Exception as e:
        # Delete tenant before raising if any failure
        requests.delete(f"{BASE_URL}/tenants/{tenant_id}", timeout=TIMEOUT, verify=False)
        raise Exception(f"Duplicate email registration test failed: {str(e)}")

    # 3. Test registration with invalid data (e.g. missing password) expect 400
    invalid_user_data = {
        "email": f"invalid_{uuid.uuid4().hex[:8]}@example.com",
        "userName": "invalidUser"
        # Missing password
    }
    try:
        res_invalid = requests.post(
            f"{BASE_URL}/user/register",
            headers=headers,
            json=invalid_user_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert res_invalid.status_code == 400, f"Invalid user data registration should be 400 but got {res_invalid.status_code}"
    except Exception as e:
        # Delete tenant before raising if any failure
        requests.delete(f"{BASE_URL}/tenants/{tenant_id}", timeout=TIMEOUT, verify=False)
        raise Exception(f"Invalid user data registration test failed: {str(e)}")

    # Cleanup: delete tenant (which deletes all tenant data)
    requests.delete(f"{BASE_URL}/tenants/{tenant_id}", timeout=TIMEOUT, verify=False)

test_post_api_v1_user_register_new_user()