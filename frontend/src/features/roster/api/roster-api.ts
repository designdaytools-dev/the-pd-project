import { apiClient } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type RosterMembersResponse = components["schemas"]["RosterMembersOut"];
export type RosterImportPreviewResponse =
  components["schemas"]["RosterImportPreviewOut"];
export type RosterImportCommitResponse =
  components["schemas"]["RosterImportCommitOut"];
export type RosterOptionsResponse = components["schemas"]["RosterOptionsOut"];
export type RosterMemberCreatePayload =
  components["schemas"]["RosterMemberCreateIn"];
export type RosterMemberUpdatePayload =
  components["schemas"]["RosterMemberUpdateIn"];
export type RosterMemberSingleResponse =
  components["schemas"]["RosterMemberSingleOut"];

export class RosterApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "RosterApiError";
    this.status = status;
  }
}

function buildImportFormData(file: File): FormData {
  const formData = new FormData();
  formData.append("file", file);
  return formData;
}

export async function fetchRosterMembers(params: {
  page?: number;
  pageSize?: number;
  search?: string;
}): Promise<RosterMembersResponse> {
  const { data, response } = await apiClient.GET(
    "/api/v1/roster/members",
    {
      params: {
        query: {
          page: params.page ?? 1,
          page_size: params.pageSize ?? 50,
          search: params.search?.trim() || undefined,
        },
      },
    },
  );
  if (!response.ok || !data) {
    throw new RosterApiError(
      "Unable to load staff roster.",
      response.status,
    );
  }
  return data;
}

export async function previewRosterImport(
  file: File,
): Promise<RosterImportPreviewResponse> {
  const { data, response } = await apiClient.POST(
    "/api/v1/roster/import/preview",
    {
      body: { file: file.name },
      bodySerializer: () => buildImportFormData(file),
    },
  );
  if (!response.ok || !data) {
    throw new RosterApiError(
      "Unable to preview the uploaded roster file. Check that it is a valid CSV or XLSX file.",
      response.status,
    );
  }
  return data;
}

export async function commitRosterImport(
  file: File,
): Promise<RosterImportCommitResponse> {
  const { data, response } = await apiClient.POST(
    "/api/v1/roster/import/commit",
    {
      body: { file: file.name },
      bodySerializer: () => buildImportFormData(file),
    },
  );
  if (!response.ok || !data) {
    throw new RosterApiError(
      "Unable to commit the roster import.",
      response.status,
    );
  }
  return data;
}

export async function fetchRosterOptions(): Promise<RosterOptionsResponse> {
  const { data, response } = await apiClient.GET("/api/v1/roster/options");
  if (!response.ok || !data) {
    throw new RosterApiError("Unable to load roster options.", response.status);
  }
  return data;
}

export async function createRosterMember(
  payload: RosterMemberCreatePayload,
): Promise<RosterMemberSingleResponse> {
  const { data, response } = await apiClient.POST("/api/v1/roster/members", {
    body: payload,
  });
  if (!response.ok || !data) {
    throw new RosterApiError(
      "Unable to create staff member. Check the email and required fields.",
      response.status,
    );
  }
  return data;
}

export async function updateRosterMember(
  memberId: string,
  payload: RosterMemberUpdatePayload,
): Promise<RosterMemberSingleResponse> {
  const { data, response } = await apiClient.PATCH(
    "/api/v1/roster/members/{member_id}",
    {
      params: { path: { member_id: memberId } },
      body: payload,
    },
  );
  if (!response.ok || !data) {
    throw new RosterApiError("Unable to update staff member.", response.status);
  }
  return data;
}
