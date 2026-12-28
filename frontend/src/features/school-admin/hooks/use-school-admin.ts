"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createAcademicTerm,
  createDepartment,
  createDivision,
  createSchoolRole,
  deleteAcademicTerm,
  deleteDepartment,
  deleteDivision,
  deleteSchoolRole,
  fetchAccessCodes,
  fetchSchoolAdminSettings,
  fetchSchoolRoles,
  generateAccessCodes,
  revokeAccessCode,
  updateAcademicTerm,
  updateSchoolAdminSettings,
  updateSchoolRole,
  type AcademicTermCreatePayload,
  type AcademicTermUpdatePayload,
  type RoleWritePayload,
  type SchoolAdminSettingsUpdatePayload,
} from "../api/school-admin-api";

export const ACCESS_CODES_KEY = ["school-admin", "access-codes"] as const;
export const SCHOOL_ROLES_KEY = ["school-admin", "roles"] as const;
export const SCHOOL_SETTINGS_KEY = ["school-admin", "settings"] as const;

export function useAccessCodes() {
  return useQuery({
    queryKey: ACCESS_CODES_KEY,
    queryFn: fetchAccessCodes,
    staleTime: 15_000,
  });
}

export function useGenerateAccessCodes() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: generateAccessCodes,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ACCESS_CODES_KEY });
    },
  });
}

export function useRevokeAccessCode() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: revokeAccessCode,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ACCESS_CODES_KEY });
    },
  });
}

export function useSchoolRoles() {
  return useQuery({
    queryKey: SCHOOL_ROLES_KEY,
    queryFn: fetchSchoolRoles,
    staleTime: 30_000,
  });
}

export function useCreateSchoolRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RoleWritePayload) => createSchoolRole(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: SCHOOL_ROLES_KEY });
    },
  });
}

export function useUpdateSchoolRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      roleId,
      payload,
    }: {
      roleId: string;
      payload: RoleWritePayload;
    }) => updateSchoolRole(roleId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: SCHOOL_ROLES_KEY });
    },
  });
}

export function useDeleteSchoolRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteSchoolRole,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: SCHOOL_ROLES_KEY });
    },
  });
}

export function useSchoolAdminSettings() {
  return useQuery({
    queryKey: SCHOOL_SETTINGS_KEY,
    queryFn: fetchSchoolAdminSettings,
    staleTime: 30_000,
  });
}

export function useUpdateSchoolAdminSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: SchoolAdminSettingsUpdatePayload) =>
      updateSchoolAdminSettings(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: SCHOOL_SETTINGS_KEY });
    },
  });
}

export function useOrgStructureMutations() {
  const queryClient = useQueryClient();
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: SCHOOL_SETTINGS_KEY });
  };

  return {
    addDivision: useMutation({ mutationFn: createDivision, onSuccess: invalidate }),
    removeDivision: useMutation({ mutationFn: deleteDivision, onSuccess: invalidate }),
    addDepartment: useMutation({ mutationFn: createDepartment, onSuccess: invalidate }),
    removeDepartment: useMutation({ mutationFn: deleteDepartment, onSuccess: invalidate }),
    addTerm: useMutation({
      mutationFn: (payload: AcademicTermCreatePayload) =>
        createAcademicTerm(payload),
      onSuccess: invalidate,
    }),
    editTerm: useMutation({
      mutationFn: ({
        termId,
        payload,
      }: {
        termId: string;
        payload: AcademicTermUpdatePayload;
      }) => updateAcademicTerm(termId, payload),
      onSuccess: invalidate,
    }),
    removeTerm: useMutation({ mutationFn: deleteAcademicTerm, onSuccess: invalidate }),
  };
}
