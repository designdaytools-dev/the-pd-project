"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  commitRosterImport,
  createRosterMember,
  fetchRosterMembers,
  fetchRosterOptions,
  previewRosterImport,
  updateRosterMember,
  type RosterMemberCreatePayload,
  type RosterMemberUpdatePayload,
} from "../api/roster-api";

export const ROSTER_MEMBERS_QUERY_KEY = ["roster", "members"] as const;
export const ROSTER_OPTIONS_QUERY_KEY = ["roster", "options"] as const;

export function useRosterMembers(pageSize = 200) {
  return useQuery({
    queryKey: [...ROSTER_MEMBERS_QUERY_KEY, pageSize],
    queryFn: () => fetchRosterMembers({ page: 1, pageSize }),
    staleTime: 30_000,
  });
}

export function useRosterOptions(enabled = true) {
  return useQuery({
    queryKey: ROSTER_OPTIONS_QUERY_KEY,
    queryFn: fetchRosterOptions,
    enabled,
    staleTime: 60_000,
  });
}

export function useCreateRosterMember() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RosterMemberCreatePayload) =>
      createRosterMember(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ROSTER_MEMBERS_QUERY_KEY });
      void queryClient.invalidateQueries({ queryKey: ROSTER_OPTIONS_QUERY_KEY });
    },
  });
}

export function useUpdateRosterMember() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      memberId,
      payload,
    }: {
      memberId: string;
      payload: RosterMemberUpdatePayload;
    }) => updateRosterMember(memberId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ROSTER_MEMBERS_QUERY_KEY });
      void queryClient.invalidateQueries({ queryKey: ROSTER_OPTIONS_QUERY_KEY });
    },
  });
}

export function useRosterImportPreview() {
  return useMutation({
    mutationFn: (file: File) => previewRosterImport(file),
  });
}

export function useRosterImportCommit() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => commitRosterImport(file),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ROSTER_MEMBERS_QUERY_KEY });
      void queryClient.invalidateQueries({ queryKey: ROSTER_OPTIONS_QUERY_KEY });
    },
  });
}
