import requests
import urllib3

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def create_tenant(tenant_id, name, isolated):
    url = f"{BASE_URL}/api/v1/tenants"
    body = {"id": tenant_id, "name": name, "isolated": isolated}
    resp = requests.post(url, json=body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def delete_tenant(tenant_id):
    url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
    resp = requests.delete(url, timeout=TIMEOUT, verify=False)
    # Accept 200 or 400 (not found)
    if resp.status_code not in (200, 400):
        resp.raise_for_status()


def register_user(tenant_id, email, userName, password):
    url = f"{BASE_URL}/api/v1/user/register"
    headers = {"tenant": tenant_id}
    body = {"email": email, "userName": userName, "password": password}
    resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def login_user(tenant_id, email, password):
    url = f"{BASE_URL}/api/v1/user/login"
    headers = {"tenant": tenant_id}
    body = {"email": email, "password": password}
    resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def create_category(tenant_id, token, category_name, category_desc):
    url = f"{BASE_URL}/api/v1/categories"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    body = {"categoryName": category_name, "categoryDescription": category_desc}
    resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def delete_category(tenant_id, token, category_id):
    url = f"{BASE_URL}/api/v1/categories/{category_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)
    if resp.status_code != 204:
        resp.raise_for_status()


def create_brand(tenant_id, token, brand_name, brand_desc):
    url = f"{BASE_URL}/api/v1/brands"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    body = {"brandName": brand_name, "brandDescription": brand_desc}
    resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def delete_brand(tenant_id, token, brand_id):
    url = f"{BASE_URL}/api/v1/brands/{brand_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)
    if resp.status_code != 204:
        resp.raise_for_status()


def create_supplier(tenant_id, token, name, contact_info, phone, address):
    url = f"{BASE_URL}/api/v1/suppliers"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    body = {
        "name": name,
        "contactInfo": contact_info,
        "phone": phone,
        "address": address
    }
    resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def delete_supplier(tenant_id, token, supplier_id):
    url = f"{BASE_URL}/api/v1/suppliers/{supplier_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)
    if resp.status_code != 204:
        resp.raise_for_status()


def create_product(tenant_id, token, product_body):
    url = f"{BASE_URL}/api/v1/products"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.post(url, headers=headers, json=product_body, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def get_product(tenant_id, token, product_id):
    url = f"{BASE_URL}/api/v1/products/{product_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=False)
    resp.raise_for_status()
    return resp.json()


def delete_product(tenant_id, token, product_id):
    url = f"{BASE_URL}/api/v1/products/{product_id}"
    headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}"
    }
    resp = requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)
    if resp.status_code != 204:
        resp.raise_for_status()


def test_create_product_with_valid_references():
    tenant_a = "tenant-a"
    tenant_b = "tenant-b"

    created_tenants = []
    created_users = []
    created_categories = []
    created_brands = []
    created_suppliers = []
    created_products = []

    try:
        # 1) Create two tenants
        t1 = create_tenant(tenant_a, "Tenant A", isolated=False)
        t2 = create_tenant(tenant_b, "Tenant B", isolated=False)
        created_tenants.extend([tenant_a, tenant_b])

        # 2) Register a user for each tenant (admin)
        user1 = register_user(tenant_a, "admin@tenant-a.com", "admina", "Pass123!")
        user2 = register_user(tenant_b, "admin@tenant-b.com", "adminb", "Pass123!")
        created_users.extend([
            (tenant_a, user1["email"]),
            (tenant_b, user2["email"])
        ])

        # 3) Login each user for tokens
        login1 = login_user(tenant_a, "admin@tenant-a.com", "Pass123!")
        login2 = login_user(tenant_b, "admin@tenant-b.com", "Pass123!")
        token_a = login1["token"]
        token_b = login2["token"]

        # 4) Create category, brand, supplier under tenant A
        category = create_category(tenant_a, token_a, "Electronics", "Electronic items")
        created_categories.append((tenant_a, category["id"]))
        brand = create_brand(tenant_a, token_a, "Acme", "Acme Co")
        created_brands.append((tenant_a, brand["id"]))
        supplier = create_supplier(tenant_a, token_a, "Supplier A", "supplier@example.com", "1234567890", "123 St")
        created_suppliers.append((tenant_a, supplier["id"]))

        # 5) Create a product with valid references under tenant A
        product_body = {
            "name": "Widget",
            "description": "A widget",
            "sku": "W-100",
            "quantity": 10,
            "unitPrice": 9.99,
            "isActive": True,
            "imageUrl": "https://example.com/widget.png",
            "categoryId": category["id"],
            "brandId": brand["id"],
            "supplierId": supplier["id"]
        }
        product = create_product(tenant_a, token_a, product_body)
        created_products.append((tenant_a, product["id"]))

        # Verify product creation response content
        assert product["name"] == product_body["name"]
        assert product["description"] == product_body["description"]
        assert product["sku"] == product_body["sku"]
        assert product["quantity"] == product_body["quantity"]
        assert product["unitPrice"] == product_body["unitPrice"]
        assert product["isActive"] is True
        assert product["categoryId"] == category["id"]
        assert product["brandId"] == brand["id"]
        assert product["supplierId"] == supplier["id"]

        # 6) Verify product is returned only under tenant A
        prod_get = get_product(tenant_a, token_a, product["id"])
        assert prod_get["id"] == product["id"]

        # Check that tenant B cannot see tenant A's product (should get 404)
        url = f"{BASE_URL}/api/v1/products/{product['id']}"
        headers_b = {"tenant": tenant_b, "Authorization": f"Bearer {token_b}"}
        resp_b = requests.get(url, headers=headers_b, timeout=TIMEOUT, verify=False)
        assert resp_b.status_code == 404

    finally:
        # Cleanup all created resources
        # Products
        for tenant, pid in created_products:
            try:
                delete_product(tenant, token_a if tenant == tenant_a else token_b, pid)
            except Exception:
                pass

        # Categories
        for tenant, cid in created_categories:
            try:
                delete_category(tenant, token_a if tenant == tenant_a else token_b, cid)
            except Exception:
                pass

        # Brands
        for tenant, bid in created_brands:
            try:
                delete_brand(tenant, token_a if tenant == tenant_a else token_b, bid)
            except Exception:
                pass

        # Suppliers
        for tenant, sid in created_suppliers:
            try:
                delete_supplier(tenant, token_a if tenant == tenant_a else token_b, sid)
            except Exception:
                pass

        # Tenants - no auth required, just delete
        for tenant in created_tenants:
            try:
                delete_tenant(tenant)
            except Exception:
                pass


test_create_product_with_valid_references()