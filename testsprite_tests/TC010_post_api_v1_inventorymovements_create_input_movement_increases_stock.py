import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30
VERIFY_SSL = False  # Skip SSL verification as per instructions

def test_post_api_v1_inventorymovements_create_input_movement_increases_stock():
    # Setup tenants
    tenants = [
        {"id": "tenant_a", "name": "Tenant A", "isolated": False},
        {"id": "tenant_b", "name": "Tenant B", "isolated": False}
    ]

    def create_tenant(tenant):
        response = requests.post(
            f"{BASE_URL}/api/v1/tenants",
            json=tenant,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert response.status_code in (201, 400)
        # If 400, tenant already exists - acceptable for idempotency
        return response

    for tenant in tenants:
        create_tenant(tenant)

    # Register users for each tenant
    def register_user(tenant_id, user_name, email, password):
        headers = {"tenant": tenant_id}
        body = {"userName": user_name, "email": email, "password": password}
        resp = requests.post(
            f"{BASE_URL}/api/v1/user/register",
            headers=headers,
            json=body,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 200, f"User register failed for {tenant_id}: {resp.text}"
        return resp.json()["token"]

    password = "Test@1234!"
    token_a = register_user("tenant_a", "user1", "user1@tenant_a.test", password)
    token_b = register_user("tenant_b", "user1", "user1@tenant_b.test", password)

    # Create required references for products in tenant_a: category, brand, supplier
    def create_category(token, tenant_id):
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"categoryName": "TestCategory", "categoryDescription": "Test category desc"}
        resp = requests.post(
            f"{BASE_URL}/api/v1/categories",
            headers=headers,
            json=body,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 201, f"Create category failed: {resp.text}"
        return resp.json()["id"]

    def create_brand(token, tenant_id):
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"brandName": "TestBrand", "brandDescription": "Test brand desc"}
        resp = requests.post(
            f"{BASE_URL}/api/v1/brands",
            headers=headers,
            json=body,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 201, f"Create brand failed: {resp.text}"
        return resp.json()["id"]

    def create_supplier(token, tenant_id):
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        body = {"name": "TestSupplier", "contactInfo": "supplier@test.com", "phone": "1234567890", "address": "123 Test St"}
        resp = requests.post(
            f"{BASE_URL}/api/v1/suppliers",
            headers=headers,
            json=body,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 201, f"Create supplier failed: {resp.text}"
        return resp.json()["id"]

    category_id = create_category(token_a, "tenant_a")
    brand_id = create_brand(token_a, "tenant_a")
    supplier_id = create_supplier(token_a, "tenant_a")

    # Create a product in tenant_a for movement
    def create_product(token, tenant_id, category_id, brand_id, supplier_id):
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {token}"}
        sku = f"SKU-{uuid.uuid4()}"
        body = {
            "name": "TestProduct",
            "description": "Product for inventory movement test",
            "sku": sku,
            "quantity": 5,  # initial quantity
            "unitPrice": 19.99,
            "isActive": True,
            "imageUrl": "https://example.com/image.png",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }
        resp = requests.post(
            f"{BASE_URL}/api/v1/products",
            headers=headers,
            json=body,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 201, f"Create product failed: {resp.text}"
        return resp.json()

    product = create_product(token_a, "tenant_a", category_id, brand_id, supplier_id)
    product_id = product["id"]
    original_quantity = product["quantity"]

    headers = {"tenant": "tenant_a", "Authorization": f"Bearer {token_a}"}
    inventory_movement_id = None

    try:
        # Create inventory movement of type Input to increase stock
        movement_body = {
            "productId": product_id,
            "quantity": 10,
            "movementType": "Input",
            "comment": "Stock increase test"
        }
        resp = requests.post(
            f"{BASE_URL}/api/v1/inventorymovements",
            headers=headers,
            json=movement_body,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp.status_code == 201, f"Inventory movement creation failed: {resp.text}"
        movement = resp.json()
        inventory_movement_id = movement["id"]
        assert movement["productId"] == product_id
        assert movement["quantity"] == 10
        assert movement["movementType"] == "Input"
        assert movement["comment"] == "Stock increase test"

        # Verify product quantity is updated
        resp_product = requests.get(
            f"{BASE_URL}/api/v1/products/{product_id}",
            headers=headers,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp_product.status_code == 200, f"Get product after movement failed: {resp_product.text}"
        updated_product = resp_product.json()
        assert updated_product["quantity"] == original_quantity + 10, \
            f"Expected quantity {original_quantity + 10}, got {updated_product['quantity']}"

        # Verify tenant isolation: tenant_b should not see this product
        headers_b = {"tenant": "tenant_b", "Authorization": f"Bearer {token_b}"}
        resp_b = requests.get(
            f"{BASE_URL}/api/v1/products/{product_id}",
            headers=headers_b,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        # tenant_b should get 404 Not Found as product belongs to tenant_a
        assert resp_b.status_code == 404 or resp_b.status_code == 400, \
            f"Tenant isolation failed, tenant_b should not see tenant_a product, got {resp_b.status_code}"

    finally:
        # Clean up: delete inventory movement and product; also delete category, brand, supplier
        if inventory_movement_id:
            resp_del_mv = requests.delete(
                f"{BASE_URL}/api/v1/inventorymovements/{inventory_movement_id}",
                headers=headers,
                timeout=TIMEOUT,
                verify=VERIFY_SSL
            )
            # Accept 204 No Content or 200 OK as success for deletion
            assert resp_del_mv.status_code in (200, 204), f"Delete inventory movement failed: {resp_del_mv.text}"

        # Delete product
        resp_del_prod = requests.delete(
            f"{BASE_URL}/api/v1/products/{product_id}",
            headers=headers,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp_del_prod.status_code in (204, 200), f"Delete product failed: {resp_del_prod.text}"

        # Delete category
        resp_del_cat = requests.delete(
            f"{BASE_URL}/api/v1/categories/{category_id}",
            headers=headers,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp_del_cat.status_code in (204, 200), f"Delete category failed: {resp_del_cat.text}"

        # Delete brand
        resp_del_brand = requests.delete(
            f"{BASE_URL}/api/v1/brands/{brand_id}",
            headers=headers,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp_del_brand.status_code in (204, 200), f"Delete brand failed: {resp_del_brand.text}"

        # Delete supplier
        resp_del_supplier = requests.delete(
            f"{BASE_URL}/api/v1/suppliers/{supplier_id}",
            headers=headers,
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert resp_del_supplier.status_code in (204, 200), f"Delete supplier failed: {resp_del_supplier.text}"

test_post_api_v1_inventorymovements_create_input_movement_increases_stock()