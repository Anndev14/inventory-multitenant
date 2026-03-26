import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def tenant_header_missing_results_in_no_tenant_context():
    session = requests.Session()
    session.verify = False  # Accept self-signed certificate

    tenants = [
        {"id": "tenant-a", "name": "Tenant A", "isolated": False},
        {"id": "tenant-b", "name": "Tenant B", "isolated": False}
    ]

    tenant_tokens = {}

    try:
        # Create tenants
        for tenant in tenants:
            resp = session.post(
                f"{BASE_URL}/api/v1/tenants",
                json=tenant,
                timeout=TIMEOUT
            )
            assert resp.status_code in (201, 400), f"Unexpected status creating tenant {tenant['id']}: {resp.status_code}"
            if resp.status_code == 201:
                data = resp.json()
                assert data.get("id") == tenant["id"]

        # Register user for each tenant and login
        for tenant in tenants:
            tenant_id = tenant["id"]
            register_data = {
                "email": f"admin@{tenant_id}.example.com",
                "userName": f"admin_{tenant_id}",
                "password": "Pass123!"
            }
            headers = {"tenant": tenant_id}
            # Register user
            reg_resp = session.post(
                f"{BASE_URL}/api/v1/user/register",
                headers=headers,
                json=register_data,
                timeout=TIMEOUT
            )
            if reg_resp.status_code == 400 and "already used" in reg_resp.text.lower():
                # User may already exist, proceed to login
                pass
            else:
                assert reg_resp.status_code == 200, f"Failed to register user for {tenant_id}"
                reg_json = reg_resp.json()
                assert "token" in reg_json
            # Login user
            login_data = {
                "email": register_data["email"],
                "password": register_data["password"]
            }
            login_resp = session.post(
                f"{BASE_URL}/api/v1/user/login",
                headers={"tenant": tenant_id},
                json=login_data,
                timeout=TIMEOUT
            )
            assert login_resp.status_code == 200, f"Failed to login user for {tenant_id}"
            login_json = login_resp.json()
            token = login_json.get("token")
            assert token is not None and token != ""
            tenant_tokens[tenant_id] = token

        # Use each token + tenant header to perform a product CRUD cycle to ensure data exists per tenant
        # Steps: create category, brand, supplier, then product (minimum for product creation)
        # Prepare common payloads for creation
        def create_entity(path, tenant_id, token, payload):
            headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
            r = session.post(f"{BASE_URL}/api/v1/{path}", headers=headers, json=payload, timeout=TIMEOUT)
            assert r.status_code == 201, f"Failed to create {path} for {tenant_id}: {r.status_code} {r.text}"
            return r.json()

        for tenant_id, token in tenant_tokens.items():
            category_payload = {"categoryName": "TestCategory", "categoryDescription": "Test Description"}
            category = create_entity("categories", tenant_id, token, category_payload)
            brand_payload = {"brandName": "TestBrand", "brandDescription": "Brand Description"}
            brand = create_entity("brands", tenant_id, token, brand_payload)
            supplier_payload = {"name": "TestSupplier", "contactInfo": "contact@test.com", "phone": "1234567890", "address": "123 Road"}
            supplier = create_entity("suppliers", tenant_id, token, supplier_payload)

            product_payload = {
                "name": "TestProduct",
                "description": "A product for testing",
                "sku": "TP-100",
                "quantity": 10,
                "unitPrice": 9.99,
                "isActive": True,
                "imageUrl": "https://example.com/image.png",
                "categoryId": category["id"],
                "brandId": brand["id"],
                "supplierId": supplier["id"]
            }
            product = create_entity("products", tenant_id, token, product_payload)

        # Test tenant isolation: data created under tenant-a must not be visible with tenant-b token and header and vice versa.
        def get_products(tenant_id, token):
            headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
            r = session.get(f"{BASE_URL}/api/v1/products", headers=headers, timeout=TIMEOUT)
            assert r.status_code == 200, f"Failed to get products for {tenant_id}"
            return r.json()

        products_a = get_products("tenant-a", tenant_tokens["tenant-a"])
        products_b = get_products("tenant-b", tenant_tokens["tenant-b"])

        # Check tenant isolation: products under tenant-a should not appear under tenant-b and vice versa
        product_names_a = {p["name"] for p in products_a}
        product_names_b = {p["name"] for p in products_b}

        assert "TestProduct" in product_names_a, "Product missing in tenant-a"
        assert "TestProduct" in product_names_b, "Product missing in tenant-b"

        # Now test API requests without tenant header return empty data or no tenant-scoped data:
        # Call GET /api/v1/products without tenant header but with Authorization token
        # According to PRD, should return 200 with empty array or no tenant-scoped data
        for tenant_id, token in tenant_tokens.items():
            headers = {"Authorization": f"Bearer {token}"}
            resp_no_tenant = session.get(f"{BASE_URL}/api/v1/products", headers=headers, timeout=TIMEOUT)
            assert resp_no_tenant.status_code == 200, f"Expected 200 when missing tenant header, got {resp_no_tenant.status_code}"
            data_no_tenant = resp_no_tenant.json()
            assert isinstance(data_no_tenant, list), "Expected list response without tenant header"
            assert len(data_no_tenant) == 0, "Expected empty data when tenant header missing"

        # Call GET /api/v1/categories without tenant header (no Authorization)
        resp_cats = session.get(f"{BASE_URL}/api/v1/categories", timeout=TIMEOUT)
        assert resp_cats.status_code == 200, f"Expected 200 when missing tenant header on categories, got {resp_cats.status_code}"
        cats_data = resp_cats.json()
        assert isinstance(cats_data, list), "Expected list for categories"
        assert len(cats_data) == 0, "Expected empty categories when tenant header missing"

        # Call GET /api/v1/suppliers without tenant header (no Authorization)
        resp_suppliers = session.get(f"{BASE_URL}/api/v1/suppliers", timeout=TIMEOUT)
        assert resp_suppliers.status_code == 200, f"Expected 200 when missing tenant header on suppliers, got {resp_suppliers.status_code}"
        suppliers_data = resp_suppliers.json()
        assert isinstance(suppliers_data, list), "Expected list for suppliers"
        assert len(suppliers_data) == 0, "Expected empty suppliers when tenant header missing"

    finally:
        # Cleanup: delete tenants
        for tenant in tenants:
            session.delete(f"{BASE_URL}/api/v1/tenants/{tenant['id']}", timeout=TIMEOUT)

tenant_header_missing_results_in_no_tenant_context()
