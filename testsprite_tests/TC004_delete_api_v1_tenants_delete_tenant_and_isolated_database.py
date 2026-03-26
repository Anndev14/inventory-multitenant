import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def test_TC004_delete_tenant_and_isolated_database():
    # Tenant IDs for isolation test
    tenant_a_id = "tenant_a_" + str(uuid.uuid4())[:8]
    tenant_b_id = "tenant_b_" + str(uuid.uuid4())[:8]

    # User details for both tenants
    user_a = {
        "userName": "user_a",
        "email": f"user_a_{tenant_a_id}@test.com",
        "password": "Test@1234!"
    }
    user_b = {
        "userName": "user_b",
        "email": f"user_b_{tenant_b_id}@test.com",
        "password": "Test@1234!"
    }

    headers_none = {}
    try:
        # Step 1: Create tenant_a (not isolated)
        resp = requests.post(
            f"{BASE_URL}/api/v1/tenants",
            json={"id": tenant_a_id, "name": "Tenant A", "isolated": False},
            headers=headers_none,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 201, f"Create tenant_a failed: {resp.text}"

        # Step 2: Create tenant_b (not isolated)
        resp = requests.post(
            f"{BASE_URL}/api/v1/tenants",
            json={"id": tenant_b_id, "name": "Tenant B", "isolated": False},
            headers=headers_none,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 201, f"Create tenant_b failed: {resp.text}"

        # Step 3: Register user in tenant_a
        resp = requests.post(
            f"{BASE_URL}/api/v1/user/register",
            headers={"tenant": tenant_a_id},
            json=user_a,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 200, f"User registration tenant_a failed: {resp.text}"
        token_a = resp.json().get("token")
        assert token_a, "No token returned for tenant_a user"

        # Step 4: Register user in tenant_b
        resp = requests.post(
            f"{BASE_URL}/api/v1/user/register",
            headers={"tenant": tenant_b_id},
            json=user_b,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 200, f"User registration tenant_b failed: {resp.text}"
        token_b = resp.json().get("token")
        assert token_b, "No token returned for tenant_b user"

        auth_header_a = {"Authorization": f"Bearer {token_a}", "tenant": tenant_a_id}
        auth_header_b = {"Authorization": f"Bearer {token_b}", "tenant": tenant_b_id}

        # Create brand in tenant_a
        brand_data = {
            "brandName": "TestBrand",
            "brandDescription": "Brand for test"
        }
        resp = requests.post(
            f"{BASE_URL}/api/v1/brands",
            headers=auth_header_a,
            json=brand_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 201, f"Creating brand failed tenant_a: {resp.text}"
        brand_id = resp.json().get("id")
        assert brand_id, "No brand ID returned from tenant_a brand creation"

        # Create category in tenant_a
        category_data = {
            "categoryName": "TestCategory",
            "categoryDescription": "Category for test"
        }
        resp = requests.post(
            f"{BASE_URL}/api/v1/categories",
            headers=auth_header_a,
            json=category_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 201, f"Creating category failed tenant_a: {resp.text}"
        category_id = resp.json().get("id")
        assert category_id, "No category ID returned from tenant_a category creation"

        # Create supplier in tenant_a
        supplier_data = {
            "name": "TestSupplier",
            "contactInfo": "supplier@test.com",
            "phone": "1234567890",
            "address": "123 Test St"
        }
        resp = requests.post(
            f"{BASE_URL}/api/v1/suppliers",
            headers=auth_header_a,
            json=supplier_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 201, f"Creating supplier failed tenant_a: {resp.text}"
        supplier_id = resp.json().get("id")
        assert supplier_id, "No supplier ID returned from tenant_a supplier creation"

        # Product data to create within tenant_a with real IDs
        product_data = {
            "name": "IsolatedProduct",
            "description": "A product in tenant A",
            "sku": "SKU-A",
            "quantity": 10,
            "unitPrice": 19.99,
            "isActive": True,
            "imageUrl": "https://example.com/image.jpg",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }

        # Step 5: Create product in tenant_a
        resp = requests.post(
            f"{BASE_URL}/api/v1/products",
            headers=auth_header_a,
            json=product_data,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 201, f"Creating product failed tenant_a: {resp.text}"
        product_id = resp.json().get("id")
        assert product_id, "No product ID returned from tenant_a product creation"

        # Step 6: Verify tenant_b cannot see tenant_a's products
        resp = requests.get(
            f"{BASE_URL}/api/v1/products",
            headers=auth_header_b,
            timeout=TIMEOUT,
            verify=False
        )
        assert resp.status_code == 200, f"Get products failed tenant_b: {resp.text}"
        products_b = resp.json()
        assert isinstance(products_b, list), "Tenant_b products response is not a list"
        assert all(prod.get("id") != product_id for prod in products_b), "tenant_b can see tenant_a product, isolation failed"

        # Step 7: Test DELETE tenant success (tenant_a)
        delete_resp = requests.delete(
            f"{BASE_URL}/api/v1/tenants/{tenant_a_id}",
            timeout=TIMEOUT,
            verify=False
        )
        assert delete_resp.status_code == 200, f"DELETE tenant_a failed: {delete_resp.text}"
        assert "success" in delete_resp.text.lower() or "ok" in delete_resp.text.lower(), "Expected success message on delete tenant_a"

        # Step 8: Confirm tenant_a no longer exists - expect 400 on GET
        get_resp = requests.get(
            f"{BASE_URL}/api/v1/tenants/{tenant_a_id}",
            timeout=TIMEOUT,
            verify=False
        )
        assert get_resp.status_code == 400, f"Expected 400 for non-existent tenant_a: {get_resp.text}"

        # Step 9: Test DELETE for non-existent tenant returns 400
        non_exist_id = "nonexistent_" + str(uuid.uuid4())[:8]
        delete_resp = requests.delete(
            f"{BASE_URL}/api/v1/tenants/{non_exist_id}",
            timeout=TIMEOUT,
            verify=False
        )
        assert delete_resp.status_code == 400, f"Expected 400 for DELETE non-existent tenant: {delete_resp.text}"

    finally:
        # Cleanup: Try to delete tenant_b if exists
        try:
            requests.delete(f"{BASE_URL}/api/v1/tenants/{tenant_b_id}", timeout=TIMEOUT, verify=False)
        except Exception:
            pass
        # Also try to delete tenant_a in case test failed before delete step
        try:
            requests.delete(f"{BASE_URL}/api/v1/tenants/{tenant_a_id}", timeout=TIMEOUT, verify=False)
        except Exception:
            pass

test_TC004_delete_tenant_and_isolated_database()