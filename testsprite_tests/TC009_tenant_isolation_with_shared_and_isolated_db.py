import requests
import urllib3
import time

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def test_tenant_isolation_with_shared_and_isolated_db():
    tenants = [
        {"id": "tenant-a", "name": "Tenant A Shared DB", "isolated": False},
        {"id": "tenant-b", "name": "Tenant B Isolated DB", "isolated": True}
    ]
    created_tenants = []

    users = [
        {"email": "admin@tenanta.com", "userName": "adminA", "password": "Pass123!"},
        {"email": "admin@tenantb.com", "userName": "adminB", "password": "Pass123!"}
    ]

    tokens = {}

    # Helper function to create a tenant
    def create_tenant(tenant):
        url = f"{BASE_URL}/api/v1/tenants"
        resp = requests.post(url, json=tenant, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed creating tenant {tenant['id']}: {resp.text}"
        return resp.json()

    # Helper function to delete a tenant
    def delete_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        resp = requests.delete(url, timeout=TIMEOUT, verify=False)
        # Deleting tenant may respond 200 Success or 400 Not found if already deleted
        assert resp.status_code in (200,400), f"Failed deleting tenant {tenant_id}: {resp.status_code} {resp.text}"

    # Helper function to register user for tenant
    def register_user(tenant_id, user):
        url = f"{BASE_URL}/api/v1/user/register"
        headers = {"tenant": tenant_id}
        resp = requests.post(url, json=user, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"Failed to register user for {tenant_id}: {resp.text}"
        return resp.json()

    # Helper function to login user for tenant
    def login_user(tenant_id, email, password):
        url = f"{BASE_URL}/api/v1/user/login"
        headers = {"tenant": tenant_id}
        body = {"email": email, "password": password}
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"Failed login for {tenant_id}: {resp.text}"
        return resp.json()

    # Helper to create brand
    def create_brand(tenant_id, token, brand_name):
        url = f"{BASE_URL}/api/v1/brands"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"brandName": brand_name, "brandDescription": f"{brand_name} Description"}
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed brand creation: {resp.text}"
        return resp.json()

    # Helper to create category
    def create_category(tenant_id, token, category_name):
        url = f"{BASE_URL}/api/v1/categories"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"categoryName": category_name, "categoryDescription": f"{category_name} Description"}
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed category creation: {resp.text}"
        return resp.json()

    # Helper to create supplier
    def create_supplier(tenant_id, token, supplier_name):
        url = f"{BASE_URL}/api/v1/suppliers"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {
            "name": supplier_name,
            "contactInfo": f"{supplier_name.lower()}@example.com",
            "phone": "555-0100",
            "address": "123 Supplier St"
        }
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed supplier creation: {resp.text}"
        return resp.json()

    # Helper to create product
    def create_product(tenant_id, token, product_name, category_id, brand_id, supplier_id):
        url = f"{BASE_URL}/api/v1/products"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {
            "name": product_name,
            "description": f"{product_name} description",
            "sku": f"{product_name[:3].upper()}-001",
            "quantity": 100,
            "unitPrice": 19.99,
            "isActive": True,
            "imageUrl": "https://example.com/image.png",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed product creation: {resp.text}"
        return resp.json()

    # Helper to get products for tenant
    def get_products(tenant_id, token):
        url = f"{BASE_URL}/api/v1/products"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"Failed get products: {resp.text}"
        return resp.json()

    # Create tenants
    try:
        for tenant in tenants:
            created_tenant = create_tenant(tenant)
            created_tenants.append(created_tenant["id"])

        # Register users and login to get tokens
        for i, tenant in enumerate(tenants):
            user_resp = register_user(tenant["id"], users[i])
            # UserDto has token field
            assert "token" in user_resp, f"No token on registration for tenant {tenant['id']}"
            # Login for fresh token (as per instructions)
            login_resp = login_user(tenant["id"], users[i]["email"], users[i]["password"])
            tokens[tenant["id"]] = login_resp["token"]

        # For each tenant, create brand, category, supplier, then product
        tenant_resources = {}
        for tenant in tenants:
            tid = tenant["id"]
            token = tokens[tid]

            brand = create_brand(tid, token, f"Brand-{tid}")
            category = create_category(tid, token, f"Category-{tid}")
            supplier = create_supplier(tid, token, f"Supplier-{tid}")
            product = create_product(tid, token, f"Product-{tid}", category["id"], brand["id"], supplier["id"])

            tenant_resources[tid] = {
                "brand": brand,
                "category": category,
                "supplier": supplier,
                "product": product
            }

        # Validate tenant isolation:
        # Products visible only under their tenant's context.
        products_tenant_a = get_products("tenant-a", tokens["tenant-a"])
        products_tenant_b = get_products("tenant-b", tokens["tenant-b"])

        # Each tenant should see exactly their product with name containing their product name, no cross-visibility
        product_names_a = [p["name"] for p in products_tenant_a]
        product_names_b = [p["name"] for p in products_tenant_b]

        assert any("Product-tenant-a" == name for name in product_names_a), "tenant-a product missing in tenant-a products"
        assert all("Product-tenant-b" != name for name in product_names_a), "tenant-b product visible in tenant-a products"
        assert any("Product-tenant-b" == name for name in product_names_b), "tenant-b product missing in tenant-b products"
        assert all("Product-tenant-a" != name for name in product_names_b), "tenant-a product visible in tenant-b products"

    finally:
        # Cleanup - delete tenants (which deletes isolated DB if applicable)
        for tenant_id in created_tenants:
            try:
                delete_tenant(tenant_id)
            except Exception:
                pass

test_tenant_isolation_with_shared_and_isolated_db()