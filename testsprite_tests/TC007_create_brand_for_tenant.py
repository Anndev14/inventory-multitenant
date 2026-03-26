import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"


def create_tenant(tenant_id, tenant_name, isolated=True):
    url = f"{BASE_URL}/api/v1/tenants"
    json_data = {
        "id": tenant_id,
        "name": tenant_name,
        "isolated": isolated
    }
    response = requests.post(url, json=json_data, timeout=30, verify=False)
    return response


def delete_tenant(tenant_id):
    url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
    response = requests.delete(url, timeout=30, verify=False)
    return response


def register_user(tenant_id, email, userName, password):
    url = f"{BASE_URL}/api/v1/user/register"
    headers = {"tenant": tenant_id}
    json_data = {
        "email": email,
        "userName": userName,
        "password": password
    }
    response = requests.post(url, headers=headers, json=json_data, timeout=30, verify=False)
    return response


def login_user(tenant_id, email, password):
    url = f"{BASE_URL}/api/v1/user/login"
    headers = {"tenant": tenant_id}
    json_data = {
        "email": email,
        "password": password
    }
    response = requests.post(url, headers=headers, json=json_data, timeout=30, verify=False)
    return response


def create_brand(tenant_id, token, brand_name, brand_description):
    url = f"{BASE_URL}/api/v1/brands"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    json_data = {
        "brandName": brand_name,
        "brandDescription": brand_description
    }
    response = requests.post(url, headers=headers, json=json_data, timeout=30, verify=False)
    return response


def get_brands(tenant_id, token):
    url = f"{BASE_URL}/api/v1/brands"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    response = requests.get(url, headers=headers, timeout=30, verify=False)
    return response


def delete_brand(tenant_id, token, brand_id):
    url = f"{BASE_URL}/api/v1/brands/{brand_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    response = requests.delete(url, headers=headers, timeout=30, verify=False)
    return response


def test_create_brand_for_tenant():
    tenant_a = "tenant-a"
    tenant_b = "tenant-b"
    tenant_a_name = "Tenant A"
    tenant_b_name = "Tenant B"
    password = "Pass123!"
    admin_a_email = "adminA@example.com"
    admin_b_email = "adminB@example.com"
    admin_a_username = "adminA"
    admin_b_username = "adminB"

    created_tenants = []
    created_brands = []

    try:
        # 1) Create two tenants
        resp = create_tenant(tenant_a, tenant_a_name, isolated=True)
        assert resp.status_code == 201, f"Failed to create tenant {tenant_a}: {resp.text}"
        created_tenants.append(tenant_a)

        resp = create_tenant(tenant_b, tenant_b_name, isolated=True)
        assert resp.status_code == 201, f"Failed to create tenant {tenant_b}: {resp.text}"
        created_tenants.append(tenant_b)

        # 2) Register a user for each tenant (admin)
        resp = register_user(tenant_a, admin_a_email, admin_a_username, password)
        assert resp.status_code == 200, f"Failed to register admin for {tenant_a}: {resp.text}"
        token_a = resp.json().get("token")
        assert token_a, "No token returned for tenant A user registration"

        resp = register_user(tenant_b, admin_b_email, admin_b_username, password)
        assert resp.status_code == 200, f"Failed to register admin for {tenant_b}: {resp.text}"
        token_b = resp.json().get("token")
        assert token_b, "No token returned for tenant B user registration"

        # 3) Login each user to get JWT token (redundant since token returned on registration, but follow flow)
        resp = login_user(tenant_a, admin_a_email, password)
        assert resp.status_code == 200, f"Failed to login user for {tenant_a}: {resp.text}"
        token_a = resp.json().get("token")
        assert token_a, "No token returned for tenant A user login"

        resp = login_user(tenant_b, admin_b_email, password)
        assert resp.status_code == 200, f"Failed to login user for {tenant_b}: {resp.text}"
        token_b = resp.json().get("token")
        assert token_b, "No token returned for tenant B user login"

        # 4) Use each token + tenant header to create a brand for each tenant
        brand_name_a = "Brand for Tenant A"
        brand_desc_a = "Description A"
        resp = create_brand(tenant_a, token_a, brand_name_a, brand_desc_a)
        assert resp.status_code == 201, f"Failed to create brand for tenant A: {resp.text}"
        brand_a = resp.json()
        created_brands.append((tenant_a, token_a, brand_a["id"]))
        assert brand_a["brandName"] == brand_name_a
        assert brand_a["brandDescription"] == brand_desc_a

        brand_name_b = "Brand for Tenant B"
        brand_desc_b = "Description B"
        resp = create_brand(tenant_b, token_b, brand_name_b, brand_desc_b)
        assert resp.status_code == 201, f"Failed to create brand for tenant B: {resp.text}"
        brand_b = resp.json()
        created_brands.append((tenant_b, token_b, brand_b["id"]))
        assert brand_b["brandName"] == brand_name_b
        assert brand_b["brandDescription"] == brand_desc_b

        # 5) Test tenant isolation: brands created under tenant-a must NOT be visible with tenant-b header/token and vice versa

        # Get brands under tenant A with tenant A token
        resp = get_brands(tenant_a, token_a)
        assert resp.status_code == 200
        brands_in_a = resp.json()
        brand_ids_a = {b["id"] for b in brands_in_a}
        assert brand_a["id"] in brand_ids_a, "Brand created in tenant A not found in tenant A brand list"
        assert brand_b["id"] not in brand_ids_a, "Brand of tenant B found in tenant A brand list"

        # Get brands under tenant B with tenant B token
        resp = get_brands(tenant_b, token_b)
        assert resp.status_code == 200
        brands_in_b = resp.json()
        brand_ids_b = {b["id"] for b in brands_in_b}
        assert brand_b["id"] in brand_ids_b, "Brand created in tenant B not found in tenant B brand list"
        assert brand_a["id"] not in brand_ids_b, "Brand of tenant A found in tenant B brand list"

    finally:
        # Cleanup: delete created brands
        for tenant_id, token, brand_id in created_brands:
            resp = delete_brand(tenant_id, token, brand_id)
            # Accept 204 (No Content) or 200 (some APIs might return 200)
            assert resp.status_code in (204, 200), f"Failed to delete brand {brand_id} for tenant {tenant_id}: {resp.text}"

        # Cleanup: delete created tenants
        for tenant_id in created_tenants:
            resp = delete_tenant(tenant_id)
            assert resp.status_code == 200, f"Failed to delete tenant {tenant_id}: {resp.text}"


test_create_brand_for_tenant()