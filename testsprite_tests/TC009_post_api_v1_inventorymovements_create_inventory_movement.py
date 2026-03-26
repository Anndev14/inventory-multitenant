import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30

def test_post_api_v1_inventorymovements_create_inventory_movement():
    tenant_id = "tenant_tc009"
    password = "Test@1234"
    user_email = "tc009user@example.com"
    user_name = "tc009user"
    token = None

    category_id = None
    brand_id = None
    supplier_id = None
    product_id = None

    # Helper function to create tenant
    def create_tenant():
        url = f"{BASE_URL}/tenants"
        body = {
            "id": tenant_id,
            "name": "Tenant TC009",
            "isolated": True
        }
        resp = requests.post(url, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201
        return resp.json()

    # Helper function to delete tenant
    def delete_tenant():
        url = f"{BASE_URL}/tenants/{tenant_id}"
        requests.delete(url, timeout=TIMEOUT, verify=False)

    # Helper function to register user
    def register_user():
        url = f"{BASE_URL}/user/register"
        headers = {"tenant": tenant_id}
        body = {
            "email": user_email,
            "userName": user_name,
            "password": password
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200
        return resp.json()["token"]

    # Helper function to create category
    def create_category(auth_token):
        url = f"{BASE_URL}/categories"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        body = {
            "categoryName": "TC009 Category",
            "categoryDescription": "Category for TC009"
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201
        json_data = resp.json()
        category_id = json_data.get("id") or json_data.get("Id")
        assert category_id is not None
        return category_id

    # Helper function to create brand
    def create_brand(auth_token):
        url = f"{BASE_URL}/brands"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        body = {
            "brandName": "TC009 Brand",
            "brandDescription": "Brand for TC009"
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201
        json_data = resp.json()
        brand_id = json_data.get("id") or json_data.get("Id")
        assert brand_id is not None
        return brand_id

    # Helper function to create supplier
    def create_supplier(auth_token):
        url = f"{BASE_URL}/suppliers"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        body = {
            "name": "TC009 Supplier",
            "contactInfo": "contact@tc009supplier.com",
            "phone": "1234567890",
            "address": "123 TC009 Supplier St."
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201
        json_data = resp.json()
        supplier_id = json_data.get("id") or json_data.get("Id")
        assert supplier_id is not None
        return supplier_id

    # Helper function to create product with quantity=10
    def create_product(auth_token, category_id, brand_id, supplier_id):
        url = f"{BASE_URL}/products"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        body = {
            "name": "TC009 Product",
            "description": "Product for TC009 testing",
            "sku": "TC009SKU",
            "quantity": 10,
            "unitPrice": 12.5,
            "isActive": True,
            "imageUrl": "http://example.com/image.jpg",
            "categoryId": category_id,
            "brandId": brand_id,
            "supplierId": supplier_id
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201
        json_data = resp.json()
        product_id = json_data.get("id") or json_data.get("Id")
        assert product_id is not None
        return product_id

    # Helper function to delete product
    def delete_product(auth_token, product_id):
        url = f"{BASE_URL}/products/{product_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)

    # Helper function to delete category
    def delete_category(auth_token, category_id):
        url = f"{BASE_URL}/categories/{category_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)

    # Helper function to delete brand
    def delete_brand(auth_token, brand_id):
        url = f"{BASE_URL}/brands/{brand_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)

    # Helper function to delete supplier
    def delete_supplier(auth_token, supplier_id):
        url = f"{BASE_URL}/suppliers/{supplier_id}"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        requests.delete(url, headers=headers, timeout=TIMEOUT, verify=False)

    # Helper function to create inventory movement
    def create_inventory_movement(auth_token, product_id, quantity, movement_type, comment):
        url = f"{BASE_URL}/inventorymovements"
        headers = {"tenant": tenant_id, "Authorization": f"Bearer {auth_token}"}
        body = {
            "productId": product_id,
            "quantity": quantity,
            "movementType": movement_type,
            "comment": comment
        }
        resp = requests.post(url, headers=headers, json=body, timeout=TIMEOUT, verify=False)
        return resp

    # Setup tenant and user
    try:
        create_tenant()
        token = register_user()

        # Create dependencies for product
        category_id = create_category(token)
        brand_id = create_brand(token)
        supplier_id = create_supplier(token)
        product_id = create_product(token, category_id, brand_id, supplier_id)

        # Test 201 created inventory movement (Input)
        resp = create_inventory_movement(token, product_id, 5, "Input", "restock")
        assert resp.status_code == 201
        movement_response = resp.json()
        # Check keys with case insensitive access
        def get_key(d, key):
            for k in d:
                if k.lower() == key.lower():
                    return d[k]
            return None
        assert get_key(movement_response, "productId") == product_id
        assert get_key(movement_response, "quantity") == 5
        assert get_key(movement_response, "movementType") == "Input"
        assert get_key(movement_response, "id") is not None

        # Test 400 response for insufficient stock (Output > current stock)
        # Current stock is 10 + 5 = 15, try to output 20 (more than stock)
        resp_400 = create_inventory_movement(token, product_id, 20, "Output", "sale exceeding stock")
        assert resp_400.status_code == 400

        # Test 400 response for invalid product (non-existent productId)
        resp_invalid_product = create_inventory_movement(token, 9999999, 1, "Input", "invalid product")
        assert resp_invalid_product.status_code == 400

    finally:
        # Cleanup
        if token:
            try:
                if product_id is not None:
                    delete_product(token, product_id)
            except Exception:
                pass
            try:
                if category_id is not None:
                    delete_category(token, category_id)
            except Exception:
                pass
            try:
                if brand_id is not None:
                    delete_brand(token, brand_id)
            except Exception:
                pass
            try:
                if supplier_id is not None:
                    delete_supplier(token, supplier_id)
            except Exception:
                pass
        try:
            delete_tenant()
        except Exception:
            pass

test_post_api_v1_inventorymovements_create_inventory_movement()