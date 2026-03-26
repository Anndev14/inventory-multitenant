import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30


def test_post_api_v1_products_create_product_with_valid_references():
    session = requests.Session()
    session.verify = False  # Skip SSL verification as per instructions

    tenant = "tenant_a"
    tenant_header = {"tenant": tenant}

    def create_tenant(tenant_id, tenant_name):
        url = f"{BASE_URL}/api/v1/tenants"
        body = {"id": tenant_id, "name": tenant_name, "isolated": False}
        resp = session.post(url, json=body, timeout=TIMEOUT)
        assert resp.status_code in (201, 400)
        return resp

    def delete_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        resp = session.delete(url, timeout=TIMEOUT)
        assert resp.status_code in (200, 400)

    def register_user(tenant_id, user_name, email, password):
        url = f"{BASE_URL}/api/v1/user/register"
        headers = {"tenant": tenant_id}
        body = {"userName": user_name, "email": email, "password": password}
        resp = session.post(url, json=body, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "token" in data
        return data["token"]

    def create_category(token):
        url = f"{BASE_URL}/api/v1/categories"
        headers = {"tenant": tenant, "Authorization": f"Bearer {token}"}
        body = {
            "categoryName": "TestCategory",
            "categoryDescription": "Category Description"
        }
        resp = session.post(url, json=body, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 201, resp.text
        return resp.json()["id"] if "id" in resp.json() else resp.json().get("categoryId")

    def create_brand(token):
        url = f"{BASE_URL}/api/v1/brands"
        headers = {"tenant": tenant, "Authorization": f"Bearer {token}"}
        body = {
            "brandName": "TestBrand",
            "brandDescription": "Brand Description"
        }
        resp = session.post(url, json=body, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 201, resp.text
        return resp.json()["id"] if "id" in resp.json() else resp.json().get("brandId")

    def create_supplier(token):
        url = f"{BASE_URL}/api/v1/suppliers"
        headers = {"tenant": tenant, "Authorization": f"Bearer {token}"}
        body = {
            "name": "TestSupplier",
            "contactInfo": "supplier@test.com",
            "phone": "1234567890",
            "address": "123 Test St"
        }
        resp = session.post(url, json=body, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 201, resp.text
        return resp.json()["id"] if "id" in resp.json() else resp.json().get("supplierId")

    def create_product(token, categoryId, brandId, supplierId):
        url = f"{BASE_URL}/api/v1/products"
        headers = {"tenant": tenant, "Authorization": f"Bearer {token}"}
        body = {
            "name": "TestProduct",
            "description": "A test product",
            "sku": f"SKU-{uuid.uuid4().hex[:8]}",
            "quantity": 10,
            "unitPrice": 19.99,
            "isActive": True,
            "imageUrl": "https://example.com/image.jpg",
            "categoryId": categoryId,
            "brandId": brandId,
            "supplierId": supplierId
        }
        resp = session.post(url, json=body, headers=headers, timeout=TIMEOUT)
        return resp

    def delete_product(token, product_id):
        url = f"{BASE_URL}/api/v1/products/{product_id}"
        headers = {"tenant": tenant, "Authorization": f"Bearer {token}"}
        resp = session.delete(url, headers=headers, timeout=TIMEOUT)
        # The product may already be deleted or not found, accept 204 or 404
        assert resp.status_code in (204, 404)

    # Setup tenant and register user, login
    try:
        create_tenant(tenant, "Tenant A")
        user_name = "productuser"
        email = f"productuser_{uuid.uuid4().hex[:6]}@test.com"
        password = "Test@1234!"
        token = register_user(tenant, user_name, email, password)

        # Create category, brand, supplier to get valid references
        categoryId = create_category(token)
        brandId = create_brand(token)
        supplierId = create_supplier(token)

        # Now create the product with valid references
        product_resp = create_product(token, categoryId, brandId, supplierId)
        assert product_resp.status_code == 201, product_resp.text
        product_data = product_resp.json()

        # Verify response contains expected fields and the correct references
        assert "id" in product_data or "productId" in product_data
        assert product_data["categoryId"] == categoryId
        assert product_data["brandId"] == brandId
        assert product_data["supplierId"] == supplierId
        assert product_data["name"] == "TestProduct"
    finally:
        # Cleanup product and tenant
        try:
            if 'product_data' in locals():
                pid = product_data.get("id") or product_data.get("productId")
                if pid:
                    delete_product(token, pid)
        except Exception:
            pass
        try:
            delete_tenant(tenant)
        except Exception:
            pass


test_post_api_v1_products_create_product_with_valid_references()