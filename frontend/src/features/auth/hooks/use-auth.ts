"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  fetchCurrentSession,
  loginWithAccessCode,
  logoutCurrentSession,
  type AuthSession,
} from "../api/auth-api";

export const AUTH_SESSION_QUERY_KEY = ["auth", "me"] as const;

export function useAuthSession() {
  return useQuery<AuthSession | null>({
    queryKey: AUTH_SESSION_QUERY_KEY,
    queryFn: fetchCurrentSession,
    retry: false,
    staleTime: 60_000,
  });
}

export function useAccessCodeLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (code: string) => loginWithAccessCode(code),
    onSuccess: (session) => {
      queryClient.setQueryData(AUTH_SESSION_QUERY_KEY, session);
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: logoutCurrentSession,
    onSuccess: () => {
      queryClient.clear();
    },
  });
}
