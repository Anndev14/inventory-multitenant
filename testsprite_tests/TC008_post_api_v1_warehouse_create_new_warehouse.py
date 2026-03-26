import requests
import urllib3
import uuid
import random
import string

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30


def generate_random_string(length=8):
    letters = string.ascii_letters
    return ''.join(random.choice(letters) for i in range(length))


def create_tenant(tenant_id, tenant_name):
    url = f"{BASE_URL}/tenants"
    body = {
        "id": tenant_id,
        "name": tenant_name,
        "isolated": True
    }
    resp = requests.post(url, json=body, verify=False, timeout=TIMEOUT)
    if resp.status_code not in (201, 400):
        resp.raise_for_status()
    return resp


def register_user(tenant_id, email, userName, password):
    url = f"{BASE_URL}/user/register"
    headers = {"tenant": tenant_id}
    body = {
        "email": email,
        "userName": userName,
        "password": password
    }
    resp = requests.post(url, headers=headers, json=body, verify=False, timeout=TIMEOUT)
    if resp.status_code not in (200, 400):
        resp.raise_for_status()
    return resp


def create_warehouse(tenant_id, token, name, address):
    url = f"{BASE_URL}/warehouse"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    body = {
        "name": name,
        "address": address
    }
    resp = requests.post(url, headers=headers, json=body, verify=False, timeout=TIMEOUT)
    return resp


def delete_warehouse(tenant_id, token, warehouse_id):
    url = f"{BASE_URL}/warehouse/{warehouse_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.delete(url, headers=headers, verify=False, timeout=TIMEOUT)
    if resp.status_code not in (204, 404):
        resp.raise_for_status()
    return resp


def test_post_api_v1_warehouse_create_new_warehouse():
    # Step 1: Create tenant
    tenant_id = f"tenant-{uuid.uuid4().hex[:8]}"
    tenant_name = f"Tenant {tenant_id}"
    tenant_resp = create_tenant(tenant_id, tenant_name)
    assert tenant_resp.status_code == 201 or tenant_resp.status_code == 400
    if tenant_resp.status_code == 400:
        # Tenant exists already, proceed anyway
        pass

    # Step 2: Register user for tenant
    user_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
    user_name = f"user_{uuid.uuid4().hex[:8]}"
    # Password meets requirements: min 8 chars, uppercase, lowercase, digit, special char
    user_password = "Test@1234"
    reg_resp = register_user(tenant_id, user_email, user_name, user_password)
    assert reg_resp.status_code == 200 or reg_resp.status_code == 400

    if reg_resp.status_code == 400:
        raise AssertionError(f"User registration failed with 400: {reg_resp.text}")

    token = reg_resp.json().get("token")
    assert token is not None and len(token) > 0

    # Step 3: Create warehouse with valid data - expect 201
    warehouse_name = f"Warehouse {generate_random_string(6)}"
    warehouse_address = f"{random.randint(1,9999)} Test St, Test City"
    warehouse_resp = create_warehouse(tenant_id, token, warehouse_name, warehouse_address)
    assert warehouse_resp.status_code == 201, f"Expected 201, got {warehouse_resp.status_code}"
    warehouse_data = warehouse_resp.json()
    warehouse_id = warehouse_data.get("id")
    assert warehouse_id is not None

    try:
        # Step 4: Create warehouse with invalid data (missing required fields) - expect 400
        url = f"{BASE_URL}/warehouse"
        headers = {
            "tenant": tenant_id,
            "Authorization": f"Bearer {token}"
        }
        # Missing 'name' and 'address' fields to simulate validation error
        invalid_payloads = [
            {},
            {"name": ""},
            {"address": ""},
            {"name": None, "address": None}
        ]

        for payload in invalid_payloads:
            resp = requests.post(url, headers=headers, json=payload, verify=False, timeout=TIMEOUT)
            assert resp.status_code == 400, f"Expected 400 for payload {payload}, got {resp.status_code}"

    finally:
        # Cleanup: delete the warehouse created
        delete_resp = delete_warehouse(tenant_id, token, warehouse_id)
        # Accept 204 no content or 404 not found in case already deleted
        assert delete_resp.status_code in (204, 404)


test_post_api_v1_warehouse_create_new_warehouse()