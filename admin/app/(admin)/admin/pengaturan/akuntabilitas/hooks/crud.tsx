"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchData } from "@/lib/api_secure";
import { swallAlert } from "@/lib/show_swall";
import { useUrlStore } from "@/store/useUrlStore";
import type { ApiResponse } from "@/types/global";
import type { DownloadItem, RecordItem, Responsibility } from "../types";

const BASE = "/api/v1/admin/akuntabilitas";

export const useResponseRecords = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryFn: () => fetchData<ApiResponse<RecordItem[]>>(`${url}${BASE}/persetujuan`),
    queryKey: ["akuntabilitas", "persetujuan"],
    refetchOnMount: "always",
  });
  return { Records: data?.data ?? [], isLoading, isError, error, refetch };
};

export const useResponseDownloads = (enabled: boolean) => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data, isLoading } = useQuery({
    queryFn: () => fetchData<ApiResponse<DownloadItem[]>>(`${url}${BASE}/unduhan`),
    queryKey: ["akuntabilitas", "unduhan"],
    enabled,
    refetchOnMount: "always",
  });
  return { Downloads: data?.data ?? [], isLoading };
};

export const useResponseResponsibility = (roleId: string) => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data } = useQuery({
    queryFn: () => fetchData<ApiResponse<Responsibility>>(`${url}${BASE}/role/${roleId}/tanggung-jawab`),
    queryKey: ["akuntabilitas", "tanggung-jawab", roleId],
    enabled: Boolean(roleId),
  });
  return { Responsibility: data?.data };
};

export const useAcceptResponsibility = (roleId: string) => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => fetchData<ApiResponse<Responsibility>>(`${url}${BASE}/role/${roleId}/tanggung-jawab`, { method: "POST", body: {} }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["akuntabilitas", "tanggung-jawab", roleId] }),
    onError: (err: Error) => swallAlert(err.message, "error"),
  });
};
