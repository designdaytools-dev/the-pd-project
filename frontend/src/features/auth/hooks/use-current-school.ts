import { useQuery } from "@tanstack/react-query";
import {
  fetchCurrentSchool,
  type SchoolPortal,
} from "../api/school-portal-api";
import {
  classifyPortalError,
  type PortalErrorKind,
} from "../model/login-config";

export const currentSchoolQueryKey = ["auth", "current-school"] as const;

export interface CurrentSchoolState {
  school: SchoolPortal | null;
  isLoading: boolean;
  errorKind: PortalErrorKind | null;
  refetch: () => void;
}

export function useCurrentSchool(): CurrentSchoolState {
  const query = useQuery({
    queryKey: currentSchoolQueryKey,
    queryFn: fetchCurrentSchool,
    retry: (failureCount, error) =>
      classifyPortalError(error) !== "school_not_found" && failureCount < 1,
  });

  return {
    school: query.data ?? null,
    isLoading: query.isLoading,
    errorKind: query.isError ? classifyPortalError(query.error) : null,
    refetch: () => {
      void query.refetch();
    },
  };
}
