import requests

BASE_URL = "http://localhost:5001"
TIMEOUT = 30

def test_get_api_v1_user_allusers_admin_access():
    tenant_a = "tenant_a"
    tenant_b = "tenant_b"

    # Helper functions
    def create_tenant(tenant_id, name, isolated=False):
        url = f"{BASE_URL}/api/v1/tenants"
        body = {"id": tenant_id, "name": name, "isolated": isolated}
        return requests.post(url, json=body, timeout=TIMEOUT)

    def delete_tenant(tenant_id):
        url = f"{BASE_URL}/api/v1/tenants/{tenant_id}"
        return requests.delete(url, timeout=TIMEOUT)

    def register_user(tenant, userName, email, password):
        url = f"{BASE_URL}/api/v1/user/register"
        headers = {"tenant": tenant}
        body = {
            "userName": userName,
            "email": email,
            "password": password
        }
        return requests.post(url, headers=headers, json=body, timeout=TIMEOUT)

    def login_user(tenant, email, password):
        url = f"{BASE_URL}/api/v1/user/login"
        headers = {"tenant": tenant}
        body = {
            "email": email,
            "password": password
        }
        return requests.post(url, headers=headers, json=body, timeout=TIMEOUT)

    def get_all_users(tenant, token):
        url = f"{BASE_URL}/api/v1/user/allusers"
        headers = {
            "tenant": tenant,
            "Authorization": f"Bearer {token}"
        }
        return requests.get(url, headers=headers, timeout=TIMEOUT)

    # Create tenants
    try:
        r = create_tenant(tenant_a, "Tenant A", isolated=False)
        assert r.status_code in [201, 400], f"Unexpected status creating tenant_a: {r.status_code}"
        r = create_tenant(tenant_b, "Tenant B", isolated=False)
        assert r.status_code in [201, 400], f"Unexpected status creating tenant_b: {r.status_code}"

        # Register admin users for both tenants
        pw_admin_a = "AdminA@1234!"
        r = register_user(tenant_a, "adminA", "adminA@test.com", pw_admin_a)
        assert r.status_code == 200, f"Failed to register admin user for tenant_a: {r.text}"
        admin_a_token = r.json().get("token")
        assert admin_a_token, "No token returned for tenant_a admin"

        pw_admin_b = "AdminB@1234!"
        r = register_user(tenant_b, "adminB", "adminB@test.com", pw_admin_b)
        assert r.status_code == 200, f"Failed to register admin user for tenant_b: {r.text}"
        admin_b_token = r.json().get("token")
        assert admin_b_token, "No token returned for tenant_b admin"

        # Login to confirm tokens again (optional but verifying tokens)
        r = login_user(tenant_a, "adminA@test.com", pw_admin_a)
        assert r.status_code == 200, f"Failed to login tenant_a admin: {r.text}"
        admin_a_token = r.json().get("token")
        assert admin_a_token, "No token returned on login for tenant_a admin"

        r = login_user(tenant_b, "adminB@test.com", pw_admin_b)
        assert r.status_code == 200, f"Failed to login tenant_b admin: {r.text}"
        admin_b_token = r.json().get("token")
        assert admin_b_token, "No token returned on login for tenant_b admin"

        # Register a normal user in tenant_a (non-admin)
        r = register_user(tenant_a, "userA", "userA@test.com", "UserA@1234!")
        assert r.status_code == 200, f"Failed to register user for tenant_a: {r.text}"

        # Register a normal user in tenant_b (non-admin)
        r = register_user(tenant_b, "userB", "userB@test.com", "UserB@1234!")
        assert r.status_code == 200, f"Failed to register user for tenant_b: {r.text}"

        # Admin from tenant_a requests all users for tenant_a
        r = get_all_users(tenant_a, admin_a_token)
        assert r.status_code == 200, f"Tenant_a admin failed to get all users: {r.text}"
        users_a = r.json()
        assert isinstance(users_a, list), "Response is not a list"
        # Check that tenant_a users exist and contain the admin and normal user
        emails_a = {u.get("email") for u in users_a}
        assert "adminA@test.com" in emails_a, "Admin user missing in tenant_a users"
        assert "userA@test.com" in emails_a, "Normal user missing in tenant_a users"

        # Admin from tenant_b requests all users for tenant_b
        r = get_all_users(tenant_b, admin_b_token)
        assert r.status_code == 200, f"Tenant_b admin failed to get all users: {r.text}"
        users_b = r.json()
        assert isinstance(users_b, list), "Response is not a list"
        emails_b = {u.get("email") for u in users_b}
        assert "adminB@test.com" in emails_b, "Admin user missing in tenant_b users"
        assert "userB@test.com" in emails_b, "Normal user missing in tenant_b users"

        # Verify tenant isolation: users of tenant_b should NOT see tenant_a users
        for user in users_b:
            assert user.get("email") not in emails_a, "Tenant_b users list includes tenant_a user"

        # Also verify tenant_a users do NOT see tenant_b's users mixed in wrong tenant
        for user in users_a:
            assert user.get("email") not in emails_b, "Tenant_a users list includes tenant_b user"

    finally:
        # Clean up tenants (which deletes all users)
        delete_tenant(tenant_a)
        delete_tenant(tenant_b)

test_get_api_v1_user_allusers_admin_access()