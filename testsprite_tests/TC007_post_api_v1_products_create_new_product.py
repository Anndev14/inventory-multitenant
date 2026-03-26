import requests
import uuid
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30


def test_post_api_v1_products_create_new_product():
    tenant_id = f"tenant-{uuid.uuid4()}"
    admin_email = f"admin_{uuid.uuid4().hex}@example.com"
    admin_username = f"adminuser_{uuid.uuid4().hex}"
    admin_password = "Test@1234"

    headers = {"Content-Type": "application/json"}

    # Step 1: Create tenant (no auth required)
    tenant_payload = {
        "id": tenant_id,
        "name": f"Tenant {tenant_id}",
        "isolated": False
    }
    r = requests.post(f"{BASE_URL}/tenants", json=tenant_payload, headers=headers, timeout=TIMEOUT, verify=False)
    assert r.status_code == 201, f"Failed to create tenant: {r.text}"

    # Step 2: Register admin user for tenant to get auth token
    register_headers = {"tenant": tenant_id, "Content-Type": "application/json"}
    register_payload = {
        "email": admin_email,
        "userName": admin_username,
        "password": admin_password
    }
    r = requests.post(f"{BASE_URL}/user/register", json=register_payload, headers=register_headers, timeout=TIMEOUT, verify=False)
    assert r.status_code == 200, f"Failed to register user: {r.text}"
    token = r.json().get("token")
    assert token, "No token received on user registration"

    auth_headers = {
        "tenant": tenant_id,
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    # Utility function to create category, brand, supplier
    def create_category():
        category_data = {
            "categoryName": f"Category {uuid.uuid4().hex[:6]}",
            "categoryDescription": "Test category description"
        }
        resp = requests.post(f"{BASE_URL}/categories", json=category_data, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create category: {resp.text}"
        return resp.json()["id"]

    def create_brand():
        brand_data = {
            "brandName": f"Brand {uuid.uuid4().hex[:6]}",
            "brandDescription": "Test brand description"
        }
        resp = requests.post(f"{BASE_URL}/brands", json=brand_data, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create brand: {resp.text}"
        return resp.json()["id"]

    def create_supplier():
        supplier_data = {
            "name": f"Supplier {uuid.uuid4().hex[:6]}",
            "contactInfo": "contact@example.com",
            "phone": "+1234567890",
            "address": "123 Supplier St."
        }
        resp = requests.post(f"{BASE_URL}/suppliers", json=supplier_data, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create supplier: {resp.text}"
        return resp.json()["id"]

    category_id = create_category()
    brand_id = create_brand()
    supplier_id = create_supplier()

    product_id = None
    try:
        # Step 3: Create valid product referencing existing ids
        product_data_valid = {
            "name": "Test Product",
            "description": "A product created for test",
            "sku": f"SKU-{uuid.uuid4().hex[:8]}",
            "quantity": 100,
            "unitPrice": 19.99,
            "isActive": True,
            "imageUrl": "http://example.com/image.jpg",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }
        resp = requests.post(f"{BASE_URL}/products", json=product_data_valid, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201, f"Failed to create product with valid references: {resp.text}"
        product = resp.json()
        product_id = product.get("id")
        assert product_id is not None, "Product ID not returned in creation response"

        # Step 4: Create product with invalid categoryId - expect 400
        invalid_product_cat = product_data_valid.copy()
        invalid_product_cat["categoryId"] = 999999999  # Assume invalid/non-existent category id
        resp = requests.post(f"{BASE_URL}/products", json=invalid_product_cat, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 400, f"Expected 400 for invalid categoryId, got {resp.status_code}: {resp.text}"

        # Step 5: Create product with invalid brandId - expect 400
        invalid_product_brand = product_data_valid.copy()
        invalid_product_brand["brandId"] = 999999999  # invalid brand id
        resp = requests.post(f"{BASE_URL}/products", json=invalid_product_brand, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 400, f"Expected 400 for invalid brandId, got {resp.status_code}: {resp.text}"

        # Step 6: Create product with invalid supplierId - expect 400
        invalid_product_supplier = product_data_valid.copy()
        invalid_product_supplier["supplierId"] = 999999999  # invalid supplier id
        resp = requests.post(f"{BASE_URL}/products", json=invalid_product_supplier, headers=auth_headers, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 400, f"Expected 400 for invalid supplierId, got {resp.status_code}: {resp.text}"

    finally:
        # Cleanup products, category, brand, supplier and tenant

        def safe_delete_product(p_id):
            if p_id is None:
                return
            r_del = requests.delete(f"{BASE_URL}/products/{p_id}", headers=auth_headers, timeout=TIMEOUT, verify=False)
            # 204 No content expected; ignore 404 if already deleted
            if r_del.status_code not in [204, 404]:
                raise AssertionError(f"Failed to delete product {p_id}: {r_del.status_code} {r_del.text}")

        def safe_delete_category(c_id):
            r_del = requests.delete(f"{BASE_URL}/categories/{c_id}", headers=auth_headers, timeout=TIMEOUT, verify=False)
            if r_del.status_code not in [204, 404]:
                raise AssertionError(f"Failed to delete category {c_id}: {r_del.status_code} {r_del.text}")

        def safe_delete_brand(b_id):
            r_del = requests.delete(f"{BASE_URL}/brands/{b_id}", headers=auth_headers, timeout=TIMEOUT, verify=False)
            if r_del.status_code not in [204, 404]:
                raise AssertionError(f"Failed to delete brand {b_id}: {r_del.status_code} {r_del.text}")

        def safe_delete_supplier(s_id):
            r_del = requests.delete(f"{BASE_URL}/suppliers/{s_id}", headers=auth_headers, timeout=TIMEOUT, verify=False)
            if r_del.status_code not in [204, 404]:
                raise AssertionError(f"Failed to delete supplier {s_id}: {r_del.status_code} {r_del.text}")

        try:
            safe_delete_product(product_id)
        except Exception as e:
            print(f"Error cleaning product: {e}")
        try:
            safe_delete_category(category_id)
        except Exception as e:
            print(f"Error cleaning category: {e}")
        try:
            safe_delete_brand(brand_id)
        except Exception as e:
            print(f"Error cleaning brand: {e}")
        try:
            safe_delete_supplier(supplier_id)
        except Exception as e:
            print(f"Error cleaning supplier: {e}")

        # Delete tenant (no auth required)
        try:
            r_del_tenant = requests.delete(f"{BASE_URL}/tenants/{tenant_id}", headers={"Content-Type": "application/json"}, timeout=TIMEOUT, verify=False)
            if r_del_tenant.status_code not in [200, 400]:
                raise AssertionError(f"Failed to delete tenant {tenant_id}: {r_del_tenant.status_code} {r_del_tenant.text}")
        except Exception as e:
            print(f"Error cleaning tenant: {e}")


test_post_api_v1_products_create_new_product()