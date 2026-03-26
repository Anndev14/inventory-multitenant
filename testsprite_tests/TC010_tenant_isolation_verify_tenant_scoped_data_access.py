import requests
import urllib3
import time

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30


def test_tenant_isolation_verify_tenant_scoped_data_access():
    session = requests.Session()
    session.verify = False  # ignore SSL cert errors

    def create_tenant(tenant_id, tenant_name):
        url = f"{BASE_URL}/tenants"
        body = {"id": tenant_id, "name": tenant_name, "isolated": True}
        resp = session.post(url, json=body, timeout=TIMEOUT)
        assert resp.status_code == 201 or resp.status_code == 400
        if resp.status_code == 201:
            return resp.json()
        else:
            # If tenant exists, proceed anyway
            return None

    def register_user(tenant_id, email, username, password):
        url = f"{BASE_URL}/user/register"
        headers = {"tenant": tenant_id}
        body = {"email": email, "userName": username, "password": password}
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        return data["token"]

    def create_category(tenant_id, token, name, description):
        url = f"{BASE_URL}/categories"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"categoryName": name, "categoryDescription": description}
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        assert resp.status_code == 201
        return resp.json()

    def create_brand(tenant_id, token, name, description):
        url = f"{BASE_URL}/brands"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"brandName": name, "brandDescription": description}
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        assert resp.status_code == 201
        return resp.json()

    def create_supplier(tenant_id, token, name, contactInfo, phone, address):
        url = f"{BASE_URL}/suppliers"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"name": name, "contactInfo": contactInfo, "phone": phone, "address": address}
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        assert resp.status_code == 201
        return resp.json()

    def create_product(tenant_id, token, name, description, sku, quantity, unitPrice, isActive, imageUrl, categoryId, brandId, supplierId):
        url = f"{BASE_URL}/products"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {
            "name": name,
            "description": description,
            "sku": sku,
            "quantity": quantity,
            "unitPrice": unitPrice,
            "isActive": isActive,
            "imageUrl": imageUrl,
            "categoryId": categoryId,
            "brandId": brandId,
            "supplierId": supplierId,
        }
        resp = session.post(url, headers=headers, json=body, timeout=TIMEOUT)
        assert resp.status_code == 201
        return resp.json()

    def delete_product(tenant_id, token, product_id):
        url = f"{BASE_URL}/products/{product_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        resp = session.delete(url, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 204

    def delete_category(tenant_id, token, category_id):
        url = f"{BASE_URL}/categories/{category_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        resp = session.delete(url, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 204

    def delete_brand(tenant_id, token, brand_id):
        url = f"{BASE_URL}/brands/{brand_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        resp = session.delete(url, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 204

    def delete_supplier(tenant_id, token, supplier_id):
        url = f"{BASE_URL}/suppliers/{supplier_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        resp = session.delete(url, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 204

    def get_products(tenant_id, token):
        url = f"{BASE_URL}/products"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        resp = session.get(url, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 200
        return resp.json()

    # 1. Create two tenants
    tenant_alpha_id = "tenant-alpha"
    tenant_beta_id = "tenant-beta"
    create_tenant(tenant_alpha_id, "Tenant Alpha")
    create_tenant(tenant_beta_id, "Tenant Beta")

    # 2. Register a user for tenant-alpha and get token
    timestamp = int(time.time())
    email_alpha = f"user_alpha{timestamp}@example.com"
    token_alpha = register_user(tenant_alpha_id, email_alpha, f"useralpha{timestamp}", "Test@1234")

    # 3. Register a user for tenant-beta and get token (used only for access testing)
    email_beta = f"user_beta{timestamp}@example.com"
    token_beta = register_user(tenant_beta_id, email_beta, f"userbeta{timestamp}", "Test@1234")

    # 4. Under tenant-alpha create category, brand, supplier, and product
    category = create_category(tenant_alpha_id, token_alpha, "Electronics", "Electronic devices")
    brand = create_brand(tenant_alpha_id, token_alpha, "BrandX", "Brand X description")
    supplier = create_supplier(tenant_alpha_id, token_alpha, "Supplier1", "Contact Info", "1234567890", "Address 123")

    product = None
    try:
        product = create_product(
            tenant_alpha_id,
            token_alpha,
            "Smartphone",
            "Latest model smartphone",
            "SM123",
            100,
            299.99,
            True,
            "https://example.com/image.png",
            categoryId=category["id"],
            brandId=brand["id"],
            supplierId=supplier["id"],
        )

        # 5. Using tenant-beta headers + token_beta, GET /products should NOT see the product created for tenant-alpha
        products_beta_view = get_products(tenant_beta_id, token_beta)
        assert isinstance(products_beta_view, list)
        # No products from tenant-alpha visible under tenant-beta
        assert all(p["name"] != "Smartphone" for p in products_beta_view)

        # 6. Using tenant-alpha headers + token_alpha, GET /products should see the product
        products_alpha_view = get_products(tenant_alpha_id, token_alpha)
        found = any(p["id"] == product["id"] for p in products_alpha_view)
        assert found

        # 7. GET /products without tenant header but with valid Authorization (simulate missing tenant header)
        url = f"{BASE_URL}/products"
        headers = {"Authorization": f"Bearer {token_alpha}"}
        resp_missing_tenant = session.get(url, headers=headers, timeout=TIMEOUT)
        assert resp_missing_tenant.status_code == 200
        data_missing_tenant = resp_missing_tenant.json()
        # Missing tenant header known limitation returns empty array
        assert isinstance(data_missing_tenant, list)
        assert len(data_missing_tenant) == 0 or all("id" not in item for item in data_missing_tenant)

        # 8. Attempt data modifying request to tenant-alpha product but with tenant-beta header: should return 404 on DELETE
        url_del = f"{BASE_URL}/products/{product['id']}"
        headers_wrong_tenant = {"tenant": tenant_beta_id, "Authorization": f"Bearer {token_beta}"}
        resp_wrong_tenant_delete = session.delete(url_del, headers=headers_wrong_tenant, timeout=TIMEOUT)
        assert resp_wrong_tenant_delete.status_code == 404

    finally:
        # Cleanup: delete product, category, brand, supplier under tenant-alpha
        if product:
            delete_product(tenant_alpha_id, token_alpha, product["id"])
        delete_category(tenant_alpha_id, token_alpha, category["id"])
        delete_brand(tenant_alpha_id, token_alpha, brand["id"])
        delete_supplier(tenant_alpha_id, token_alpha, supplier["id"])


test_tenant_isolation_verify_tenant_scoped_data_access()