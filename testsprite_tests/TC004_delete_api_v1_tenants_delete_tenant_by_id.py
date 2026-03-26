import requests
import uuid

BASE_URL = "https://localhost:5001/api/v1"
TIMEOUT = 30
VERIFY_SSL = False  # Ignore SSL certificate errors as instructed

def test_delete_api_v1_tenants_delete_tenant_by_id():
    tenant_id = f"testtenant-{uuid.uuid4()}"
    tenant_name = "Test Tenant for Deletion"
    created_tenant_id = None

    # Step 1: Create tenant to delete
    try:
        create_resp = requests.post(
            f"{BASE_URL}/tenants",
            json={"id": tenant_id, "name": tenant_name, "isolated": True},
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert create_resp.status_code == 201, f"Expected 201 creating tenant, got {create_resp.status_code}"
        created_tenant_id = tenant_id

        # Step 2: Delete the created tenant - expect 200
        delete_resp = requests.delete(
            f"{BASE_URL}/tenants/{created_tenant_id}",
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert delete_resp.status_code == 200, f"Expected 200 deleting tenant, got {delete_resp.status_code}"

        # Step 3: Attempt to delete the same tenant again - expect 400 Not found
        delete_again_resp = requests.delete(
            f"{BASE_URL}/tenants/{created_tenant_id}",
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert delete_again_resp.status_code == 400, f"Expected 400 deleting non-existent tenant, got {delete_again_resp.status_code}"

        # Step 4: Delete a clearly non-existent tenant id - expect 400
        nonexistent_tenant_id = f"nonexistent-{uuid.uuid4()}"
        del_nonexistent_resp = requests.delete(
            f"{BASE_URL}/tenants/{nonexistent_tenant_id}",
            timeout=TIMEOUT,
            verify=VERIFY_SSL
        )
        assert del_nonexistent_resp.status_code == 400, f"Expected 400 deleting unknown tenant, got {del_nonexistent_resp.status_code}"

    finally:
        # Cleanup: In case tenant was not deleted due to failure in test, try to delete it
        if created_tenant_id:
            try:
                requests.delete(
                    f"{BASE_URL}/tenants/{created_tenant_id}",
                    timeout=TIMEOUT,
                    verify=VERIFY_SSL
                )
            except Exception:
                pass


test_delete_api_v1_tenants_delete_tenant_by_id()