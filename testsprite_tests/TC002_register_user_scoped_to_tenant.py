import requests
import urllib3
import uuid

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
TIMEOUT = 30


def test_register_user_scoped_to_tenant():
    session = requests.Session()
    session.verify = False  # accept self-signed certificate

    tenants = [
        {"id": "tenant-a-" + str(uuid.uuid4()), "name": "Tenant A", "isolated": False},
        {"id": "tenant-b-" + str(uuid.uuid4()), "name": "Tenant B", "isolated": False},
    ]

    created_tenants = []

    def create_tenant(tenant):
        url = f"{BASE_URL}/api/v1/tenants"
        resp = session.post(url, json=tenant, timeout=TIMEOUT)
        if resp.status_code == 201:
            return resp.json()
        elif resp.status_code == 400 and "already exists" in resp.text:
            # Tenant exists, could happen if rerun test quickly
            return None
        else:
            resp.raise_for_status()

    def delete_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        resp = session.delete(url, timeout=TIMEOUT)
        assert resp.status_code in [200, 400]

    def register_user(tenant_id, email, username, password):
        url = f"{BASE_URL}/api/v1/user/register"
        headers = {"tenant": tenant_id}
        body = {
            "email": email,
            "userName": username,
            "password": password
        }
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        return resp

    def login_user(tenant_id, email, password):
        url = f"{BASE_URL}/api/v1/user/login"
        headers = {"tenant": tenant_id}
        body = {
            "email": email,
            "password": password
        }
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        return resp

    try:
        # Step 1: Create tenants tenant-a and tenant-b
        for tenant in tenants:
            created = create_tenant(tenant)
            created_tenants.append(tenant["id"])

        # Step 2 & 3: Register and login a user for each tenant (first user is Admin)
        tenant_tokens = {}
        for tenant in tenants:
            tenant_id = tenant["id"]
            email = f"admin@{tenant_id}.com"
            username = f"admin_{tenant_id}"
            password = "Pass123!"

            # Register user
            reg_resp = register_user(tenant_id, email, username, password)
            assert reg_resp.status_code == 200, f"User registration failed for tenant {tenant_id}: {reg_resp.text}"
            reg_json = reg_resp.json()
            assert reg_json.get("email") == email
            assert reg_json.get("userName") == username
            assert "token" in reg_json and isinstance(reg_json["token"], str) and len(reg_json["token"]) > 0

            # Login user
            login_resp = login_user(tenant_id, email, password)
            assert login_resp.status_code == 200, f"User login failed for tenant {tenant_id}: {login_resp.text}"
            login_json = login_resp.json()
            assert login_json.get("email") == email
            assert login_json.get("userName") == username
            token = login_json.get("token")
            assert token is not None and isinstance(token, str) and len(token) > 0
            tenant_tokens[tenant_id] = token

        # Step 4 & 5 (implied): Test tenant isolation and usage of token + tenant header for authorization
        # Because TC002 scope is user registration and token validity under tenants, test ends here.

    finally:
        for tenant_id in created_tenants:
            try:
                delete_tenant(tenant_id)
            except Exception:
                pass


test_register_user_scoped_to_tenant()