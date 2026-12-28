import { apiClient } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type AccessCodeListResponse = components["schemas"]["AccessCodeListOut"];
export type AccessCodeItem = components["schemas"]["AccessCodeItemOut"];
export type AccessCodeGenerateResponse =
  components["schemas"]["AccessCodeGenerateOut"];
export type GeneratedAccessCodeItem =
  components["schemas"]["GeneratedAccessCodeOut"];

export type RolesListResponse = components["schemas"]["RolesListOut"];
export type RoleItem = components["schemas"]["RoleItemOut"];
export type RoleWritePayload = components["schemas"]["RoleWriteIn"];

export type SchoolAdminSettingsResponse =
  components["schemas"]["SchoolAdminSettingsOut"];
export type SchoolAdminSettingsUpdatePayload =
  components["schemas"]["SchoolAdminSettingsUpdateIn"];
export type AcademicTermCreatePayload =
  components["schemas"]["AcademicTermCreateIn"];
export type AcademicTermUpdatePayload =
  components["schemas"]["AcademicTermUpdateIn"];

export class SchoolAdminApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "SchoolAdminApiError";
    this.status = status;
  }
}

export async function fetchAccessCodes(): Promise<AccessCodeListResponse> {
  const { data, response } = await apiClient.GET("/api/v1/accounts/access-codes");
  if (!response.ok || !data) {
    throw new SchoolAdminApiError("Unable to load access codes.", response.status);
  }
  return data;
}

export async function generateAccessCodes(payload: {
  member_ids?: string[] | null;
  ttl_hours: number;
}): Promise<AccessCodeGenerateResponse> {
  const { data, response } = await apiClient.POST(
    "/api/v1/accounts/access-codes/generate",
    { body: payload },
  );
  if (!response.ok || !data) {
    throw new SchoolAdminApiError(
      "Unable to generate backup access codes.",
      response.status,
    );
  }
  return data;
}

export async function revokeAccessCode(codeId: string): Promise<void> {
  const { response } = await apiClient.DELETE(
    "/api/v1/accounts/access-codes/{code_id}",
    { params: { path: { code_id: codeId } } },
  );
  if (!response.ok) {
    throw new SchoolAdminApiError("Unable to revoke access code.", response.status);
  }
}

export async function fetchSchoolRoles(): Promise<RolesListResponse> {
  const { data, response } = await apiClient.GET("/api/v1/rbac/roles");
  if (!response.ok || !data) {
    throw new SchoolAdminApiError("Unable to load school roles.", response.status);
  }
  return data;
}

export async function createSchoolRole(
  payload: RoleWritePayload,
): Promise<RoleItem> {
  const { data, response } = await apiClient.POST("/api/v1/rbac/roles", {
    body: payload,
  });
  if (!response.ok || !data) {
    throw new SchoolAdminApiError("Unable to create role.", response.status);
  }
  return data;
}

export async function updateSchoolRole(
  roleId: string,
  payload: RoleWritePayload,
): Promise<RoleItem> {
  const { data, response } = await apiClient.PATCH(
    "/api/v1/rbac/roles/{role_id}",
    {
      params: { path: { role_id: roleId } },
      body: payload,
    },
  );
  if (!response.ok || !data) {
    throw new SchoolAdminApiError("Unable to update role.", response.status);
  }
  return data;
}

export async function deleteSchoolRole(roleId: string): Promise<void> {
  const { response } = await apiClient.DELETE("/api/v1/rbac/roles/{role_id}", {
    params: { path: { role_id: roleId } },
  });
  if (!response.ok) {
    throw new SchoolAdminApiError(
      "Unable to delete role. Ensure no staff members are assigned to it.",
      response.status,
    );
  }
}

export async function fetchSchoolAdminSettings(): Promise<SchoolAdminSettingsResponse> {
  const { data, response } = await apiClient.GET("/api/v1/schools/admin/settings");
  if (!response.ok || !data) {
    throw new SchoolAdminApiError(
      "Unable to load school settings.",
      response.status,
    );
  }
  return data;
}

export async function updateSchoolAdminSettings(
  payload: SchoolAdminSettingsUpdatePayload,
): Promise<SchoolAdminSettingsResponse> {
  const { data, response } = await apiClient.PATCH(
    "/api/v1/schools/admin/settings",
    { body: payload },
  );
  if (!response.ok || !data) {
    throw new SchoolAdminApiError(
      "Unable to save school settings.",
      response.status,
    );
  }
  return data;
}

export async function createDivision(name: string): Promise<void> {
  const { response } = await apiClient.POST("/api/v1/schools/admin/divisions", {
    body: { name },
  });
  if (!response.ok) {
    throw new SchoolAdminApiError("Unable to create division.", response.status);
  }
}

export async function deleteDivision(divisionId: string): Promise<void> {
  const { response } = await apiClient.DELETE(
    "/api/v1/schools/admin/divisions/{division_id}",
    { params: { path: { division_id: divisionId } } },
  );
  if (!response.ok) {
    throw new SchoolAdminApiError("Unable to delete division.", response.status);
  }
}

export async function createDepartment(name: string): Promise<void> {
  const { response } = await apiClient.POST(
    "/api/v1/schools/admin/departments",
    { body: { name } },
  );
  if (!response.ok) {
    throw new SchoolAdminApiError(
      "Unable to create department.",
      response.status,
    );
  }
}

export async function deleteDepartment(departmentId: string): Promise<void> {
  const { response } = await apiClient.DELETE(
    "/api/v1/schools/admin/departments/{department_id}",
    { params: { path: { department_id: departmentId } } },
  );
  if (!response.ok) {
    throw new SchoolAdminApiError(
      "Unable to delete department.",
      response.status,
    );
  }
}

export async function createAcademicTerm(
  payload: AcademicTermCreatePayload,
): Promise<void> {
  const { response } = await apiClient.POST("/api/v1/schools/admin/terms", {
    body: payload,
  });
  if (!response.ok) {
    throw new SchoolAdminApiError("Unable to create term.", response.status);
  }
}

export async function updateAcademicTerm(
  termId: string,
  payload: AcademicTermUpdatePayload,
): Promise<void> {
  const { response } = await apiClient.PATCH(
    "/api/v1/schools/admin/terms/{term_id}",
    {
      params: { path: { term_id: termId } },
      body: payload,
    },
  );
  if (!response.ok) {
    throw new SchoolAdminApiError("Unable to update term.", response.status);
  }
}

export async function deleteAcademicTerm(termId: string): Promise<void> {
  const { response } = await apiClient.DELETE(
    "/api/v1/schools/admin/terms/{term_id}",
    { params: { path: { term_id: termId } } },
  );
  if (!response.ok) {
    throw new SchoolAdminApiError("Unable to delete term.", response.status);
  }
}
