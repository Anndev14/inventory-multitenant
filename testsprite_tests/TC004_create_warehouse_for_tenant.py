import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30
requests.packages.urllib3.disable_warnings()


def test_create_warehouse_for_tenant():
    tenant_ids = [f"tenant-a-{uuid.uuid4().hex[:8]}", f"tenant-b-{uuid.uuid4().hex[:8]}"]
    users = []
    tokens = {}

    headers_common = {"Content-Type": "application/json"}

    # Helper to create tenant
    def create_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants"
        payload = {"id": tenant_id, "name": tenant_id, "isolated": False}
        response = requests.post(url, json=payload, timeout=TIMEOUT, verify=False, headers=headers_common)
        assert response.status_code == 201, f"Failed to create tenant {tenant_id}: {response.text}"
        return response.json()

    # Helper to delete tenant
    def delete_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        resp = requests.delete(url, timeout=TIMEOUT, verify=False)
        # Delete may 400 if not found, ignore errors on cleanup
        if resp.status_code not in (200, 400):
            raise Exception(f"Failed to delete tenant {tenant_id}")

    # Helper to register user
    def register_user(tenant_id, email, userName, password):
        url = f"{BASE_URL}/api/v1/user/register"
        h = {"tenant": tenant_id, "Content-Type": "application/json"}
        payload = {"email": email, "userName": userName, "password": password}
        response = requests.post(url, json=payload, headers=h, timeout=TIMEOUT, verify=False)
        assert response.status_code == 200, f"Failed to register user {email} for {tenant_id}: {response.text}"
        return response.json()

    # Helper to login user
    def login_user(tenant_id, email, password):
        url = f"{BASE_URL}/api/v1/user/login"
        h = {"tenant": tenant_id, "Content-Type": "application/json"}
        payload = {"email": email, "password": password}
        response = requests.post(url, json=payload, headers=h, timeout=TIMEOUT, verify=False)
        assert response.status_code == 200, f"Failed to login user {email} for {tenant_id}: {response.text}"
        return response.json()

    # Helper to create warehouse
    def create_warehouse(tenant_id, token, name, address):
        url = f"{BASE_URL}/api/v1/warehouse"
        h = {
            "tenant": tenant_id,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        payload = {"name": name, "address": address}
        response = requests.post(url, json=payload, headers=h, timeout=TIMEOUT, verify=False)
        assert response.status_code == 201, f"Failed to create warehouse for {tenant_id}: {response.text}"
        return response.json()

    # Helper to get warehouses list
    def get_warehouses(tenant_id, token):
        url = f"{BASE_URL}/api/v1/warehouse"
        h = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        response = requests.get(url, headers=h, timeout=TIMEOUT, verify=False)
        assert response.status_code == 200, f"Failed to get warehouses for {tenant_id}: {response.text}"
        return response.json()

    created_tenants = []
    created_warehouses = {}

    try:
        # Step 1: Create two tenants
        for tenant_id in tenant_ids:
            tenant = create_tenant(tenant_id)
            created_tenants.append(tenant_id)

        # Step 2: Register users for each tenant
        for tenant_id in tenant_ids:
            email = f"admin@{tenant_id}.com"
            userName = f"admin_{tenant_id}"
            password = "Pass123!"
            user = register_user(tenant_id, email, userName, password)
            users.append((tenant_id, email, password))
            # The first user is admin by spec

        # Step 3: Login users to get JWT tokens
        for (tenant_id, email, password) in users:
            user_login = login_user(tenant_id, email, password)
            tokens[tenant_id] = user_login["token"]

        # Step 4: Use each token + tenant header to create warehouse
        warehouse_name_a = "Tenant A Warehouse"
        warehouse_addr_a = "100 Tenant A St"
        wh_a = create_warehouse(tenant_ids[0], tokens[tenant_ids[0]], warehouse_name_a, warehouse_addr_a)
        created_warehouses[tenant_ids[0]] = wh_a

        warehouse_name_b = "Tenant B Warehouse"
        warehouse_addr_b = "200 Tenant B Ave"
        wh_b = create_warehouse(tenant_ids[1], tokens[tenant_ids[1]], warehouse_name_b, warehouse_addr_b)
        created_warehouses[tenant_ids[1]] = wh_b

        # Step 5: Test tenant isolation - tenant A warehouses
        wh_list_a = get_warehouses(tenant_ids[0], tokens[tenant_ids[0]])
        assert any(w["id"] == wh_a["id"] and w["name"] == warehouse_name_a for w in wh_list_a), "Warehouse not found in tenant A list"
        # Tenant B's warehouse should NOT appear in tenant A's list
        assert all(w["id"] != wh_b["id"] for w in wh_list_a), "Tenant B's warehouse visible in Tenant A context"

        # Tenant B warehouses
        wh_list_b = get_warehouses(tenant_ids[1], tokens[tenant_ids[1]])
        assert any(w["id"] == wh_b["id"] and w["name"] == warehouse_name_b for w in wh_list_b), "Warehouse not found in tenant B list"
        # Tenant A's warehouse should NOT appear in tenant B's list
        assert all(w["id"] != wh_a["id"] for w in wh_list_b), "Tenant A's warehouse visible in Tenant B context"

    finally:
        # Cleanup: Delete created warehouses and tenants
        for tenant_id, wh in created_warehouses.items():
            try:
                url_del = f"{BASE_URL}/api/v1/warehouse/{wh['id']}"
                headers_del = {
                    "tenant": tenant_id,
                    "Authorization": f"Bearer {tokens[tenant_id]}",
                }
                resp_del = requests.delete(url_del, headers=headers_del, timeout=TIMEOUT, verify=False)
                # 204 expected or 404 if already deleted
                assert resp_del.status_code in (204, 404)
            except Exception:
                pass

        for tenant_id in created_tenants:
            try:
                delete_tenant(tenant_id)
            except Exception:
                pass


test_create_warehouse_for_tenant()