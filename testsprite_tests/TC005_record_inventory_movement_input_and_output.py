import requests
import urllib3
import uuid

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
TIMEOUT = 30

def test_record_inventory_movement_input_and_output():
    tenant_a_id = f"tenant-a-{uuid.uuid4().hex[:8]}"
    tenant_b_id = f"tenant-b-{uuid.uuid4().hex[:8]}"
    tenant_ids = [tenant_a_id, tenant_b_id]

    headers_no_auth_a = {'tenant': tenant_a_id}
    headers_no_auth_b = {'tenant': tenant_b_id}
    created_tenant_ids = []
    created_user_emails = []

    def create_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants"
        body = {"id": tenant_id, "name": f"Tenant {tenant_id}", "isolated": True}
        resp = requests.post(url, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create tenant {tenant_id}: {resp.text}"
        created_tenant_ids.append(tenant_id)

    def register_user(tenant_id, email, username, password):
        url = f"{BASE_URL}/api/v1/user/register"
        headers = {'tenant': tenant_id}
        body = {"email": email, "userName": username, "password": password}
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"User registration failed for {email}: {resp.text}"
        created_user_emails.append((tenant_id, email))
        return resp.json()['token']

    def login_user(tenant_id, email, password):
        url = f"{BASE_URL}/api/v1/user/login"
        headers = {'tenant': tenant_id}
        body = {"email": email, "password": password}
        resp = requests.post(url, json=body, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"User login failed for {email}: {resp.text}"
        return resp.json()['token']

    def create_category(tenant_id, token):
        url = f"{BASE_URL}/api/v1/categories"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        body = {
            "categoryName": "Hardware",
            "categoryDescription": "Hardware items"
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create category: {resp.text}"
        return resp.json()['id']

    def create_brand(tenant_id, token):
        url = f"{BASE_URL}/api/v1/brands"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        body = {
            "brandName": "Acme",
            "brandDescription": "Acme Co"
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create brand: {resp.text}"
        return resp.json()['id']

    def create_supplier(tenant_id, token):
        url = f"{BASE_URL}/api/v1/suppliers"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        body = {
            "name": "Supplier A",
            "contactInfo": "supplier@example.com",
            "phone": "1234567890",
            "address": "123 St"
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create supplier: {resp.text}"
        return resp.json()['id']

    def create_product(tenant_id, token, category_id, brand_id, supplier_id):
        url = f"{BASE_URL}/api/v1/products"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        body = {
            "name": "Gizmo",
            "description": "A gizmo",
            "sku": f"GZ-{uuid.uuid4().hex[:6]}",
            "quantity": 5,
            "unitPrice": 9.99,
            "isActive": True,
            "imageUrl": "https://example.com/image.png",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create product: {resp.text}"
        return resp.json()['id']

    def get_product_quantity(tenant_id, token, product_id):
        url = f"{BASE_URL}/api/v1/products/{product_id}"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"Failed to get product: {resp.text}"
        return resp.json()['quantity']

    def post_inventory_movement(tenant_id, token, product_id, quantity, movement_type, comment):
        url = f"{BASE_URL}/api/v1/inventorymovements"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        body = {
            "productId": product_id,
            "quantity": quantity,
            "movementType": movement_type,
            "comment": comment
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        return resp

    def delete_product(tenant_id, token, product_id):
        url = f"{BASE_URL}/api/v1/products/{product_id}"
        headers = {'tenant': tenant_id, 'Authorization': f'Bearer {token}'}
        resp = requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 204, f"Failed to delete product: {resp.text}"

    def delete_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        resp = requests.delete(url, timeout=TIMEOUT, verify=False)
        # TenantsController currently has no authorization, should return 200 or 204 success
        assert resp.status_code == 200 or resp.status_code == 204

    # Start of test flow
    try:
        # 1) Create two tenants
        for tid in tenant_ids:
            create_tenant(tid)

        # 2) Register an admin user for each tenant
        tenant_a_email = f"admin@{tenant_a_id}.com"
        tenant_b_email = f"admin@{tenant_b_id}.com"
        tenant_a_password = tenant_b_password = "Pass123!"
        token_a = register_user(tenant_a_id, tenant_a_email, "adminA", tenant_a_password)
        token_b = register_user(tenant_b_id, tenant_b_email, "adminB", tenant_b_password)

        # 3) Login each user to get token (redundant but per instructions)
        token_a = login_user(tenant_a_id, tenant_a_email, tenant_a_password)
        token_b = login_user(tenant_b_id, tenant_b_email, tenant_b_password)

        # For this test, we will use tenant_a's context.
        headers_a = {'tenant': tenant_a_id, 'Authorization': f'Bearer {token_a}'}
        headers_a_no_auth = {'tenant': tenant_a_id}  # for 401 test

        # 4) Create category, brand, supplier for tenant_a
        category_id = create_category(tenant_a_id, token_a)
        brand_id = create_brand(tenant_a_id, token_a)
        supplier_id = create_supplier(tenant_a_id, token_a)

        # 5) Create a product with 5 quantity
        product_id = create_product(tenant_a_id, token_a, category_id, brand_id, supplier_id)

        try:
            # 6) Record an Input movement of 10 units (increase stock from 5 to 15)
            resp = post_inventory_movement(tenant_a_id, token_a, product_id, 10, "Input", "Initial stock")
            assert resp.status_code == 201, f"Failed Input inventory movement: {resp.text}"

            qty_after_input = get_product_quantity(tenant_a_id, token_a, product_id)
            assert qty_after_input == 15, f"Quantity after Input expected 15 but got {qty_after_input}"

            # 7) Record an Output movement of 3 units (decrease stock from 15 to 12)
            resp = post_inventory_movement(tenant_a_id, token_a, product_id, 3, "Output", "Sale")
            assert resp.status_code == 201, f"Failed Output inventory movement: {resp.text}"

            qty_after_output = get_product_quantity(tenant_a_id, token_a, product_id)
            assert qty_after_output == 12, f"Quantity after Output expected 12 but got {qty_after_output}"

            # 8) Record an Output movement exceeding available stock (e.g. 9999 units) -> expect 400
            resp = post_inventory_movement(tenant_a_id, token_a, product_id, 9999, "Output", "Invalid")
            assert resp.status_code == 400, f"Expected 400 for insufficient stock but got {resp.status_code}"

            # 9) POST inventory movement without Authorization header -> expect 401 Unauthorized
            url_movements = f"{BASE_URL}/api/v1/inventorymovements"
            resp_no_auth = requests.post(url_movements, headers=headers_a_no_auth, json={
                "productId": product_id,
                "quantity": 1,
                "movementType": "Input",
                "comment": "No auth"
            }, timeout=TIMEOUT, verify=False)
            assert resp_no_auth.status_code == 401, f"Expected 401 Unauthorized but got {resp_no_auth.status_code}"

        finally:
            # Clean up product
            delete_product(tenant_a_id, token_a, product_id)

    finally:
        # Clean up tenants
        for tid in tenant_ids:
            try:
                delete_tenant(tid)
            except Exception:
                pass

test_record_inventory_movement_input_and_output()