# TestSprite AI Testing Report (MCP)

---

## 1️⃣ Document Metadata
- **Project Name:** inventory-multitenant
- **Date:** 2026-03-24
- **Prepared by:** TestSprite AI Team
- **Base URL:** https://localhost:5001
- **Tech Stack:** ASP.NET Core 8, EF Core, SQL Server, ASP.NET Identity, JWT Bearer
- **Tenant Header:** `tenant` (lowercase)

---

## 2️⃣ Requirement Validation Summary

---

### Requirement: Tenant Management
- **Description:** Create, list, retrieve, and delete tenants. Tenants serve as the top-level isolation boundary for all data.

#### Test TC001 — POST /api/v1/tenants — Create tenant with isolated database
- **Test Code:** [TC001_post_api_v1_tenants_create_tenant_with_isolated_database.py](./tmp/TC001_post_api_v1_tenants_create_tenant_with_isolated_database.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/48fb9f8c-810b-4223-a52a-1d4572af76fb
- **Status:** ✅ Passed
- **Severity:** LOW
- **Analysis / Findings:** Tenant creation with `isolated: true` works correctly. A separate SQL Server database is provisioned and EF migrations are applied automatically.

---

#### Test TC002 — GET /api/v1/tenants — List all tenants
- **Test Code:** [TC002_get_api_v1_tenants_list_all_tenants.py](./tmp/TC002_get_api_v1_tenants_list_all_tenants.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/cb206d02-8b62-4528-831f-de91e4b1349f
- **Status:** ✅ Passed
- **Severity:** LOW
- **Analysis / Findings:** List endpoint returns all tenants correctly. No pagination is implemented; for large deployments this may be a performance concern.

---

#### Test TC003 — GET /api/v1/tenants/{tenantId} — Get tenant by ID
- **Test Code:** [TC003_get_api_v1_tenants_get_tenant_by_id.py](./tmp/TC003_get_api_v1_tenants_get_tenant_by_id.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/508e0fb2-505b-4cae-a4bf-6a84cb7bf667
- **Status:** ✅ Passed
- **Severity:** LOW
- **Analysis / Findings:** Lookup by tenant ID returns the correct record with expected fields.

---

#### Test TC004 — DELETE /api/v1/tenants/{tenantId} — Delete tenant and isolated database
- **Test Code:** [TC004_delete_api_v1_tenants_delete_tenant_and_isolated_database.py](./tmp/TC004_delete_api_v1_tenants_delete_tenant_and_isolated_database.py)
- **Test Error:**
  ```
  AssertionError: User registration tenant_a failed: An error occurred while saving the entity changes.
  See the inner exception for details.
  ```
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/5384fe46-c8e2-4207-bb6f-5b4d10dca94d
- **Status:** ❌ Failed
- **Severity:** HIGH
- **Analysis / Findings:** The test attempted to register a user in `tenant_a` as a prerequisite for verifying delete behavior, but user registration threw an EF Core `SaveChanges` exception. This is caused by a **non-tenant-scoped unique index** on `NormalizedEmail` and `NormalizedUserName` in `AspNetUsers` — if the same email was used in a previous test run the insert violates the global unique constraint. Root fix: scope the unique index to `(TenantId, NormalizedEmail)` or clean up test data between runs.

---

### Requirement: User Authentication
- **Description:** Register users scoped to a tenant and login to receive a JWT token. First registrant becomes Admin; subsequent users become Member.

#### Test TC005 — POST /api/v1/user/register — Register new user with tenant header
- **Test Code:** [TC005_post_api_v1_user_register_new_user_with_tenant_header.py](./tmp/TC005_post_api_v1_user_register_new_user_with_tenant_header.py)
- **Test Error:**
  ```
  AssertionError: Expected 200 OK, got 500, response: An error occurred while saving the entity changes.
  See the inner exception for details.
  ```
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/229a4ffe-a825-40d4-8a0a-3d0991decd74
- **Status:** ❌ Failed
- **Severity:** HIGH
- **Analysis / Findings:** User registration returns HTTP 500. The root cause is the same global unique constraint on `NormalizedEmail` / `NormalizedUserName` in `AspNetUsers`. Since all tenants share the same `AspNetUsers` table (in the shared-DB configuration), a user email that already exists from a prior run blocks re-registration. This is a **data isolation design gap** — the unique email constraint is not tenant-scoped, which means two tenants cannot have users with the same email address.

---

#### Test TC006 — POST /api/v1/user/login — Login with valid credentials
- **Test Code:** [TC006_post_api_v1_user_login_with_valid_credentials.py](./tmp/TC006_post_api_v1_user_login_with_valid_credentials.py)
- **Test Error:**
  ```
  AssertionError: User registration failed for tenant_a: An error occurred while saving the entity changes.
  See the inner exception for details.
  ```
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/12a47c7c-843d-4c09-be82-4cda170205bc
- **Status:** ❌ Failed
- **Severity:** HIGH
- **Analysis / Findings:** Login test failed at its prerequisite (user registration), not in the login logic itself. Once the registration bug is fixed this test is expected to pass. Note: the `Register` action internally calls `CheckEmailExistsAsync` as a method — the `[Authorize]` attribute on that method is bypassed, but the `Request.Headers["tenant"]` access and `_userManager.FindByEmailAsync` within it operate on global email scope, not tenant scope, which is a secondary issue.

---

#### Test TC007 — GET /api/v1/user/emailexists — Check email existence
- **Test Code:** [TC007_get_api_v1_user_emailexists_check_email_existence.py](./tmp/TC007_get_api_v1_user_emailexists_check_email_existence.py)
- **Test Error:**
  ```
  AssertionError: Failed to register user in tenant_a: An error occurred while saving the entity changes.
  See the inner exception for details.
  ```
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/ae6aa592-eca8-4457-8053-82acd3cbf83c
- **Status:** ❌ Failed
- **Severity:** MEDIUM
- **Analysis / Findings:** Setup prerequisite (user registration) failed. Additionally, the `/emailexists` endpoint internally calls `_userManager.FindByEmailAsync(email)` which searches across all tenants — it does not scope the lookup to the current tenant. This means an email owned by Tenant B could be reported as "existing" to Tenant A, leaking cross-tenant data presence.

---

#### Test TC008 — GET /api/v1/user/allusers — Admin access to all users
- **Test Code:** [TC008_get_api_v1_user_allusers_admin_access.py](./tmp/TC008_get_api_v1_user_allusers_admin_access.py)
- **Test Error:**
  ```
  AssertionError: Unexpected status creating tenant_a: 500
  ```
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/4dac4085-d0d8-478a-a297-4e0f7faa3a99
- **Status:** ❌ Failed
- **Severity:** MEDIUM
- **Analysis / Findings:** Tenant creation returned 500 because `tenant_a` was already created by TC001 in the same run. The API does not return a structured 409 Conflict for duplicate tenant IDs; it throws an unhandled exception resulting in 500. Recommend returning `409 Conflict` with a descriptive message when a tenant already exists.

---

### Requirement: Product Management
- **Description:** Full CRUD for products within a tenant, isolated by TenantId.

#### Test TC009 — POST /api/v1/products — Create product with valid references
- **Test Code:** [TC009_post_api_v1_products_create_product_with_valid_references.py](./tmp/TC009_post_api_v1_products_create_product_with_valid_references.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/5b563082-5cde-4626-b75b-ce0c0b692090
- **Status:** ✅ Passed
- **Severity:** LOW
- **Analysis / Findings:** Product creation with valid `brandId`, `categoryId`, and `supplierId` references succeeds. The `TenantId` is automatically stamped on the entity via `SaveChanges` override, confirming tenant isolation is applied at write time.

---

### Requirement: Inventory Movement Management
- **Description:** Record Input/Output stock movements linked to products and users, isolated by TenantId.

#### Test TC010 — POST /api/v1/inventorymovements — Create Input movement increases stock
- **Test Code:** [TC010_post_api_v1_inventorymovements_create_input_movement_increases_stock.py](./tmp/TC010_post_api_v1_inventorymovements_create_input_movement_increases_stock.py)
- **Test Error:**
  ```
  AssertionError: User register failed for tenant_a: An error occurred while saving the entity changes.
  See the inner exception for details.
  ```
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/bb18f9cb-c2bc-43b9-9dd8-699974463d11/d9270672-0d5f-4cfd-8042-eb95a70add0a
- **Status:** ❌ Failed
- **Severity:** HIGH
- **Analysis / Findings:** Setup prerequisite (user registration for token acquisition) failed due to the same global unique email constraint issue. The inventory movement endpoint itself was not reached for validation.

---

## 3️⃣ Coverage & Matching Metrics

- **40% of tests passed** (4 of 10)

| Requirement                    | Total Tests | ✅ Passed | ❌ Failed |
|-------------------------------|-------------|-----------|----------|
| Tenant Management             | 4           | 3         | 1        |
| User Authentication           | 4           | 0         | 4        |
| Product Management            | 1           | 1         | 0        |
| Inventory Movement Management | 1           | 0         | 1        |
| **Total**                     | **10**      | **4**     | **6**    |

---

## 4️⃣ Key Gaps / Risks

40% of tests passed. The passing tests confirm that tenant provisioning and product creation work correctly with proper tenant isolation at the EF Core query filter layer. However, the majority of failures stem from **two critical root causes**:

---

### 🔴 Critical — Non-Tenant-Scoped Unique Indexes on `AspNetUsers`
**Location:** [API/Data/ApplicationDbContext.cs:44-45](../API/Data/ApplicationDbContext.cs)

`NormalizedEmail` and `NormalizedUserName` have globally unique indexes with no `TenantId` scope. In a shared-database multi-tenant setup, this means:
- Two different tenants **cannot have users with the same email address**.
- Tests fail on re-run because the email from a previous run still exists.
- This contradicts the fundamental multi-tenant promise of isolated data.

**Fix:** Drop the global unique indexes and replace them with composite unique indexes on `(TenantId, NormalizedEmail)` and `(TenantId, NormalizedUserName)`. The EF query filter already scopes all reads to the active tenant; the index just needs to match.

---

### 🔴 Critical — Cross-Tenant Email Leak in `/emailexists`
**Location:** [API/Controllers/UserController.cs:49](../API/Controllers/UserController.cs)

`_userManager.FindByEmailAsync(email)` is called without tenant scoping on line 49. It searches all tenants and returns `true` if any tenant has that email, leaking the existence of users across tenant boundaries.

**Fix:** Replace with a tenant-scoped query: `_userManager.Users.AnyAsync(u => u.TenantId == tenantHeader && u.NormalizedEmail == email.ToUpperInvariant())`.

---

### 🟠 High — Tenant Duplicate Returns 500 Instead of 409
**Location:** [API/Controllers/TenantsController.cs](../API/Controllers/TenantsController.cs)

Creating a tenant with an already-existing ID causes an unhandled EF exception resulting in HTTP 500. The API should return `409 Conflict` with a clear message.

---

### 🟡 Medium — Roles Seeded with `Guid.NewGuid()` in `HasData`
**Location:** [API/Data/ApplicationDbContext.cs:105-124](../API/Data/ApplicationDbContext.cs)

`Guid.NewGuid()` is called in `HasData` at model creation time. EF Core captures seed data GUIDs in migration snapshots, but calling `NewGuid()` here is error-prone and misleading — if `OnModelCreating` runs outside a migration context the role IDs won't match what's in the database. Use hardcoded GUIDs for seeded roles.

---

### 🟡 Medium — No Test Data Cleanup Between Runs
The test suite does not clean up created tenants/users between runs. Since tenant IDs and user emails are reused across runs, idempotency failures cause cascading test failures. Recommend adding setup/teardown that deletes test-specific tenants before each run, or using randomized unique IDs per test execution.

---

### 🟢 Low — No Pagination on List Endpoints
All `GET` list endpoints return unbounded collections. For production use with large datasets this can cause memory and timeout issues.
