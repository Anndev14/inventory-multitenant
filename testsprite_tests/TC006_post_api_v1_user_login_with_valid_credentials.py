import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def test_post_api_v1_user_login_with_valid_credentials():
    session = requests.Session()
    session.verify = False  # Skip SSL verification as per instructions
    
    tenant_a_id = "tenant_a_" + str(uuid.uuid4())
    tenant_b_id = "tenant_b_" + str(uuid.uuid4())

    try:
        # 1. Create tenant_a
        tenant_a_data = {"id": tenant_a_id, "name": "Tenant A", "isolated": False}
        resp = session.post(f"{BASE_URL}/api/v1/tenants", json=tenant_a_data, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create tenant_a: {resp.text}"

        # 2. Create tenant_b
        tenant_b_data = {"id": tenant_b_id, "name": "Tenant B", "isolated": False}
        resp = session.post(f"{BASE_URL}/api/v1/tenants", json=tenant_b_data, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create tenant_b: {resp.text}"

        # 3. Register user in tenant_a
        user_a_payload = {
            "userName": "user1a",
            "email": f"user1a_{uuid.uuid4().hex[:8]}@test.com",
            "password": "Test@1234!"
        }
        headers_tenant_a = {"tenant": tenant_a_id}
        resp = session.post(f"{BASE_URL}/api/v1/user/register", json=user_a_payload, headers=headers_tenant_a, timeout=TIMEOUT)
        assert resp.status_code == 200, f"User registration failed for tenant_a: {resp.text}"
        user_a_data = resp.json()
        assert "token" in user_a_data and "email" in user_a_data and "userName" in user_a_data
        user_a_email = user_a_payload["email"]
        user_a_password = user_a_payload["password"]

        # 4. Register user in tenant_b
        user_b_payload = {
            "userName": "user1b",
            "email": f"user1b_{uuid.uuid4().hex[:8]}@test.com",
            "password": "Test@1234!"
        }
        headers_tenant_b = {"tenant": tenant_b_id}
        resp = session.post(f"{BASE_URL}/api/v1/user/register", json=user_b_payload, headers=headers_tenant_b, timeout=TIMEOUT)
        assert resp.status_code == 200, f"User registration failed for tenant_b: {resp.text}"
        user_b_data = resp.json()
        assert "token" in user_b_data and "email" in user_b_data and "userName" in user_b_data
        user_b_email = user_b_payload["email"]
        user_b_password = user_b_payload["password"]

        # 5. Login user in tenant_a with valid credentials
        login_payload_a = {"email": user_a_email, "password": user_a_password}
        resp = session.post(f"{BASE_URL}/api/v1/user/login", headers=headers_tenant_a, json=login_payload_a, timeout=TIMEOUT)
        assert resp.status_code == 200, f"Login failed for tenant_a user: {resp.text}"
        login_data_a = resp.json()
        assert "token" in login_data_a and login_data_a.get("email") == user_a_email and login_data_a.get("userName") == user_a_payload["userName"]

        # Extract tenant_a JWT token for next steps
        tenant_a_token = login_data_a["token"]
        auth_header_a = {"tenant": tenant_a_id, "Authorization": f"Bearer {tenant_a_token}"}

        # 6. Tenant A creates a product (requires category, brand, supplier first)
        # Create category
        category_payload = {"categoryName": "TestCategory", "categoryDescription": "Category Desc"}
        resp = session.post(f"{BASE_URL}/api/v1/categories", headers=auth_header_a, json=category_payload, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create category: {resp.text}"
        category_id = resp.json().get("id")
        assert category_id is not None

        # Create brand
        brand_payload = {"brandName": "TestBrand", "brandDescription": "Brand Desc"}
        resp = session.post(f"{BASE_URL}/api/v1/brands", headers=auth_header_a, json=brand_payload, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create brand: {resp.text}"
        brand_id = resp.json().get("id")
        assert brand_id is not None

        # Create supplier
        supplier_payload = {"name": "TestSupplier", "contactInfo": "supplier@test.com", "phone": "1234567890", "address": "123 Test St"}
        resp = session.post(f"{BASE_URL}/api/v1/suppliers", headers=auth_header_a, json=supplier_payload, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create supplier: {resp.text}"
        supplier_id = resp.json().get("id")
        assert supplier_id is not None

        # Create product under tenant_a
        product_payload = {
            "name": "TenantAProduct",
            "description": "Sample product",
            "sku": "SKU123A",
            "quantity": 10,
            "unitPrice": 9.99,
            "isActive": True,
            "imageUrl": "https://example.com/image.png",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }
        resp = session.post(f"{BASE_URL}/api/v1/products", headers=auth_header_a, json=product_payload, timeout=TIMEOUT)
        assert resp.status_code == 201, f"Failed to create product for tenant_a: {resp.text}"
        product_id = resp.json().get("id")
        assert product_id is not None

        # 7. Login user in tenant_b with valid credentials (test login)
        login_payload_b = {"email": user_b_email, "password": user_b_password}
        resp = session.post(f"{BASE_URL}/api/v1/user/login", headers=headers_tenant_b, json=login_payload_b, timeout=TIMEOUT)
        assert resp.status_code == 200, f"Login failed for tenant_b user: {resp.text}"
        login_data_b = resp.json()
        assert "token" in login_data_b and login_data_b.get("email") == user_b_email and login_data_b.get("userName") == user_b_payload["userName"]
        tenant_b_token = login_data_b["token"]
        auth_header_b = {"tenant": tenant_b_id, "Authorization": f"Bearer {tenant_b_token}"}

        # 8. Tenant B attempts to GET products - should not see tenant_a product (isolation)
        resp = session.get(f"{BASE_URL}/api/v1/products", headers=auth_header_b, timeout=TIMEOUT)
        assert resp.status_code == 200
        products_b = resp.json()
        # tenant_b should not see tenant_a's product
        assert isinstance(products_b, list)
        assert all(p.get("id") != product_id for p in products_b), "Tenant B can see Tenant A's product, isolation failed"

    finally:
        # Cleanup: delete tenants (will cascade delete isolated data)
        session.delete(f"{BASE_URL}/api/v1/tenants/{tenant_a_id}", timeout=TIMEOUT)
        session.delete(f"{BASE_URL}/api/v1/tenants/{tenant_b_id}", timeout=TIMEOUT)

test_post_api_v1_user_login_with_valid_credentials()
