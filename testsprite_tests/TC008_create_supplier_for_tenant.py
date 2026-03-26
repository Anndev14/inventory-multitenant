import requests
import uuid

BASE_URL = "https://localhost:5001"
TIMEOUT = 30
# Disable warnings for self-signed certs
requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)

def test_create_supplier_for_tenant():
    session = requests.Session()

    # Helper to create tenant
    def create_tenant(tenant_id, tenant_name):
        url = f"{BASE_URL}/api/v1/tenants"
        payload = {"id": tenant_id, "name": tenant_name, "isolated": False}
        resp = session.post(url, json=payload, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 201 or resp.status_code == 400, f"Create tenant failed: {resp.text}"
        if resp.status_code == 400:
            # Tenant exists, validate message or proceed
            data = resp.json()
            if "Tenant already exists" not in str(data):
                raise AssertionError(f"Unexpected 400 error creating tenant: {data}")
        return tenant_id

    # Helper to register user, returns token
    def register_user(tenant, email, username, password):
        url = f"{BASE_URL}/api/v1/user/register"
        headers = {"tenant": tenant}
        payload = {"email": email, "userName": username, "password": password}
        resp = session.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"User register failed: {resp.status_code} {resp.text}"
        data = resp.json()
        assert "token" in data and data["token"], "No token returned on registration"
        return data["token"]

    # Helper to login user, returns token
    def login_user(tenant, email, password):
        url = f"{BASE_URL}/api/v1/user/login"
        headers = {"tenant": tenant}
        payload = {"email": email, "password": password}
        resp = session.post(url, headers=headers, json=payload, timeout=TIMEOUT, verify=False)
        assert resp.status_code == 200, f"User login failed: {resp.status_code} {resp.text}"
        data = resp.json()
        assert "token" in data and data["token"], "No token returned on login"
        return data["token"]

    # Generate unique tenant IDs and user info to avoid collision
    tenant_a_id = f"tenant-a-{uuid.uuid4().hex[:8]}"
    tenant_b_id = f"tenant-b-{uuid.uuid4().hex[:8]}"
    tenant_a_name = "Tenant A"
    tenant_b_name = "Tenant B"

    # User credentials
    tenant_a_admin_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
    tenant_a_admin_user = f"adminA_{uuid.uuid4().hex[:6]}"
    tenant_b_admin_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
    tenant_b_admin_user = f"adminB_{uuid.uuid4().hex[:6]}"
    password = "Pass123!"

    # Create tenants
    create_tenant(tenant_a_id, tenant_a_name)
    create_tenant(tenant_b_id, tenant_b_name)

    # Register users for tenants (admins)
    token_a = register_user(tenant_a_id, tenant_a_admin_email, tenant_a_admin_user, password)
    token_b = register_user(tenant_b_id, tenant_b_admin_email, tenant_b_admin_user, password)

    # Verify tokens by login (optional, but ensure token valid)
    token_a = login_user(tenant_a_id, tenant_a_admin_email, password)
    token_b = login_user(tenant_b_id, tenant_b_admin_email, password)

    supplier_ids = []

    try:
        # Create supplier for tenant-a
        supplier_payload_a = {
            "name": "Supplier TenantA",
            "contactInfo": "contact@tenantA.com",
            "phone": "111-222-3333",
            "address": "123 Tenant A St"
        }
        url_suppliers = f"{BASE_URL}/api/v1/suppliers"
        headers_a = {
            "tenant": tenant_a_id,
            "Authorization": f"Bearer {token_a}"
        }
        resp_a = session.post(url_suppliers, headers=headers_a, json=supplier_payload_a, timeout=TIMEOUT, verify=False)
        assert resp_a.status_code == 201, f"Failed to create supplier for tenant-a: {resp_a.status_code} {resp_a.text}"
        supplier_a = resp_a.json()
        supplier_id_a = supplier_a.get("id") or supplier_a.get("supplierId")
        assert supplier_id_a is not None, "Supplier ID missing in response for tenant-a"
        supplier_ids.append( (tenant_a_id, token_a, supplier_id_a) )

        # Create supplier for tenant-b
        supplier_payload_b = {
            "name": "Supplier TenantB",
            "contactInfo": "contact@tenantB.com",
            "phone": "444-555-6666",
            "address": "789 Tenant B Ave"
        }
        headers_b = {
            "tenant": tenant_b_id,
            "Authorization": f"Bearer {token_b}"
        }
        resp_b = session.post(url_suppliers, headers=headers_b, json=supplier_payload_b, timeout=TIMEOUT, verify=False)
        assert resp_b.status_code == 201, f"Failed to create supplier for tenant-b: {resp_b.status_code} {resp_b.text}"
        supplier_b = resp_b.json()
        supplier_id_b = supplier_b.get("id") or supplier_b.get("supplierId")
        assert supplier_id_b is not None, "Supplier ID missing in response for tenant-b"
        supplier_ids.append( (tenant_b_id, token_b, supplier_id_b) )

        # Verify tenant isolation:
        # List suppliers for tenant-a; must include supplier_a and not supplier_b
        resp_list_a = session.get(url_suppliers, headers=headers_a, timeout=TIMEOUT, verify=False)
        assert resp_list_a.status_code == 200, f"Failed to list suppliers tenant-a: {resp_list_a.status_code} {resp_list_a.text}"
        suppliers_list_a = resp_list_a.json()
        ids_a = {s.get("id") or s.get("supplierId") for s in suppliers_list_a}
        assert supplier_id_a in ids_a, "Supplier for tenant-a not found in own tenant's list"
        assert supplier_id_b not in ids_a, "Supplier from tenant-b found in tenant-a's supplier list"

        # List suppliers for tenant-b; must include supplier_b and not supplier_a
        resp_list_b = session.get(url_suppliers, headers=headers_b, timeout=TIMEOUT, verify=False)
        assert resp_list_b.status_code == 200, f"Failed to list suppliers tenant-b: {resp_list_b.status_code} {resp_list_b.text}"
        suppliers_list_b = resp_list_b.json()
        ids_b = {s.get("id") or s.get("supplierId") for s in suppliers_list_b}
        assert supplier_id_b in ids_b, "Supplier for tenant-b not found in own tenant's list"
        assert supplier_id_a not in ids_b, "Supplier from tenant-a found in tenant-b's supplier list"

    finally:
        # Cleanup: delete created suppliers
        for t_id, tk, s_id in supplier_ids:
            del_headers = {
                "tenant": t_id,
                "Authorization": f"Bearer {tk}"
            }
            del_url = f"{BASE_URL}/api/v1/suppliers/{s_id}"
            try:
                del_resp = session.delete(del_url, headers=del_headers, timeout=TIMEOUT, verify=False)
                # Expect 204 No Content or 200 success
                assert del_resp.status_code in (200, 204), f"Failed to delete supplier {s_id} for tenant {t_id}: {del_resp.status_code} {del_resp.text}"
            except Exception:
                pass  # Ignore exceptions during cleanup

        # Cleanup: delete tenants - but TenantsController has no auth, so no token headers needed
        for t_id in [tenant_a_id, tenant_b_id]:
            try:
                del_tenant_url = f"{BASE_URL}/api/v1/tenants/{t_id}"
                del_tenant_resp = session.delete(del_tenant_url, timeout=TIMEOUT, verify=False)
                assert del_tenant_resp.status_code == 200, f"Failed to delete tenant {t_id}: {del_tenant_resp.status_code} {del_tenant_resp.text}"
            except Exception:
                pass

test_create_supplier_for_tenant()