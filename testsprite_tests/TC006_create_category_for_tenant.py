import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30
VERIFY_SSL = False  # Accept self-signed certificate


def create_tenant(tenant_id, name, isolated):
    url = f"{BASE_URL}/api/v1/tenants"
    payload = {
        "id": tenant_id,
        "name": name,
        "isolated": isolated
    }
    resp = requests.post(url, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp


def register_user(tenant_id, email, username, password):
    url = f"{BASE_URL}/api/v1/user/register"
    headers = {"tenant": tenant_id}
    payload = {
        "email": email,
        "userName": username,
        "password": password
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp


def login_user(tenant_id, email, password):
    url = f"{BASE_URL}/api/v1/user/login"
    headers = {"tenant": tenant_id}
    payload = {
        "email": email,
        "password": password
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp


def create_category(tenant_id, token, category_name, category_desc):
    url = f"{BASE_URL}/api/v1/categories"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    payload = {
        "categoryName": category_name,
        "categoryDescription": category_desc
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp


def get_categories(tenant_id, token):
    url = f"{BASE_URL}/api/v1/categories"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp


def delete_tenant(tenant_id):
    url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
    resp = requests.delete(url, timeout=TIMEOUT, verify=VERIFY_SSL)
    return resp


def test_create_category_for_tenant():
    # Generate unique tenant IDs
    tenantA_id = f"tenant-a-{uuid.uuid4()}"
    tenantB_id = f"tenant-b-{uuid.uuid4()}"

    tenants_created = []

    try:
        # Step 1: Create two tenants
        respA = create_tenant(tenantA_id, "Tenant A", isolated=False)
        assert respA.status_code == 201, f"Failed to create tenant A: {respA.text}"
        tenants_created.append(tenantA_id)

        respB = create_tenant(tenantB_id, "Tenant B", isolated=False)
        assert respB.status_code == 201, f"Failed to create tenant B: {respB.text}"
        tenants_created.append(tenantB_id)

        # Step 2: Register a user for each tenant (first user becomes admin)
        # Tenant A user
        emailA = f"admin_{tenantA_id}@example.com"
        usernameA = f"admin_{tenantA_id}"
        passwordA = "Pass123!"
        regA = register_user(tenantA_id, emailA, usernameA, passwordA)
        assert regA.status_code == 200, f"Failed to register user for tenant A: {regA.text}"
        tokenA = regA.json().get("token")
        assert tokenA, "No token returned for tenant A user"

        # Tenant B user
        emailB = f"admin_{tenantB_id}@example.com"
        usernameB = f"admin_{tenantB_id}"
        passwordB = "Pass123!"
        regB = register_user(tenantB_id, emailB, usernameB, passwordB)
        assert regB.status_code == 200, f"Failed to register user for tenant B: {regB.text}"
        tokenB = regB.json().get("token")
        assert tokenB, "No token returned for tenant B user"

        # Step 3 & 4: Use tokens + tenant header to create categories scoped to tenant
        category_name_A = "Tenant A Category"
        category_desc_A = "Category belonging to tenant A"
        cat_resp_A = create_category(tenantA_id, tokenA, category_name_A, category_desc_A)
        assert cat_resp_A.status_code == 201, f"Failed to create category for tenant A: {cat_resp_A.text}"
        categoryA = cat_resp_A.json()
        assert categoryA.get("categoryName") == category_name_A
        assert categoryA.get("categoryDescription") == category_desc_A

        category_name_B = "Tenant B Category"
        category_desc_B = "Category belonging to tenant B"
        cat_resp_B = create_category(tenantB_id, tokenB, category_name_B, category_desc_B)
        assert cat_resp_B.status_code == 201, f"Failed to create category for tenant B: {cat_resp_B.text}"
        categoryB = cat_resp_B.json()
        assert categoryB.get("categoryName") == category_name_B
        assert categoryB.get("categoryDescription") == category_desc_B

        # Step 5: Test tenant isolation:
        # Categories created under tenant A should not be visible under tenant B and vice versa

        # Get categories of tenant A with tenant A's token
        listA = get_categories(tenantA_id, tokenA)
        assert listA.status_code == 200, f"Failed to list categories for tenant A: {listA.text}"
        categoriesA = listA.json()
        category_names_A = [c["categoryName"] for c in categoriesA]
        assert category_name_A in category_names_A, "Tenant A's category is missing in tenant A's category list"
        assert category_name_B not in category_names_A, "Tenant B's category found in tenant A's category list"

        # Get categories of tenant B with tenant B's token
        listB = get_categories(tenantB_id, tokenB)
        assert listB.status_code == 200, f"Failed to list categories for tenant B: {listB.text}"
        categoriesB = listB.json()
        category_names_B = [c["categoryName"] for c in categoriesB]
        assert category_name_B in category_names_B, "Tenant B's category is missing in tenant B's category list"
        assert category_name_A not in category_names_B, "Tenant A's category found in tenant B's category list"

    finally:
        # Cleanup tenants
        for t in tenants_created:
            resp = delete_tenant(t)
            # It's acceptable if tenant already deleted or not found
            assert resp.status_code in [200, 400], f"Failed to delete tenant {t}: {resp.text}"


test_create_category_for_tenant()