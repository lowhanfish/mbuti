"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchData } from "@/lib/api_secure";
import { swallAlert } from "@/lib/show_swall";
import { useUrlStore } from "@/store/useUrlStore";
import type { ApiResponse } from "@/types/global";
import type { GatewayStatus, MessageItem, NumberItem, RequestItem, SimulatedResult, Summary } from "../types";

const BASE = "/api/v1/admin/whatsapp";
const KEY = ["whatsapp"];

export const useResponseWhatsapp = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryFn: () => fetchData<ApiResponse<Summary>>(`${url}${BASE}`),
    queryKey: [...KEY, "ringkasan"],
    refetchOnMount: "always",
  });
  return { Summary: data?.data, isLoading, isError, error, refetch };
};

export const useResponseRequests = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data } = useQuery({
    queryFn: () => fetchData<ApiResponse<RequestItem[]>>(`${url}${BASE}/permintaan?status=all`),
    queryKey: [...KEY, "permintaan"],
    refetchOnMount: "always",
  });
  return { Requests: data?.data ?? [] };
};

export const useResponseMessages = (enabled: boolean) => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data } = useQuery({
    queryFn: () => fetchData<ApiResponse<MessageItem[]>>(`${url}${BASE}/pesan`),
    queryKey: [...KEY, "pesan"],
    enabled,
    refetchOnMount: "always",
  });
  return { Messages: data?.data ?? [] };
};

/** Diperbarui tiap 3 detik selama belum tertaut (QR WhatsApp berganti kira-kira tiap 20 detik). */
export const useResponseGateway = (enabled: boolean) => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data, isLoading } = useQuery({
    queryFn: () => fetchData<ApiResponse<GatewayStatus>>(`${url}${BASE}/gateway`),
    queryKey: [...KEY, "gateway"],
    enabled,
    refetchInterval: (query) => (query.state.data?.data?.state === "connected" ? 30_000 : 3_000),
    refetchOnMount: "always",
  });
  return { Gateway: data?.data, isLoading };
};

const useRefresh = () => {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: KEY });
};

const onError = (err: Error) => swallAlert(err.message, "error");

export const useAddNumber = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: { phone: string; label: string }) =>
      fetchData<ApiResponse<NumberItem>>(`${url}${BASE}/nomor`, { method: "POST", body }),
    onSuccess: () => {
      refresh();
      swallAlert("kode verifikasi dikirim ke nomor itu", "success");
    },
    onError,
  });
};

export const useVerifyNumber = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (v: { id: string; code: string }) =>
      fetchData<ApiResponse<NumberItem>>(`${url}${BASE}/nomor/${v.id}/verifikasi`, { method: "POST", body: { code: v.code } }),
    onSuccess: () => {
      refresh();
      swallAlert("nomor terverifikasi", "success");
    },
    onError,
  });
};

export const useResendCode = () => {
  const url = useUrlStore((state) => state.URL.APP);
  return useMutation({
    mutationFn: (id: string) => fetchData<ApiResponse<null>>(`${url}${BASE}/nomor/${id}/kirim-ulang`, { method: "POST", body: {} }),
    onSuccess: () => swallAlert("kode baru dikirim", "success"),
    onError,
  });
};

export const useDeleteNumber = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (id: string) => fetchData<ApiResponse<null>>(`${url}${BASE}/nomor/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      refresh();
      swallAlert("nomor dihapus", "success");
    },
    onError,
  });
};

export const useUpdateRoleRule = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (v: { roleId: string; number_id: string | null; owner_gate: boolean }) =>
      fetchData<ApiResponse<null>>(`${url}${BASE}/role/${v.roleId}`, { method: "PUT", body: { number_id: v.number_id, owner_gate: v.owner_gate } }),
    onSuccess: () => {
      refresh();
      swallAlert("aturan WhatsApp role tersimpan", "success");
    },
    onError,
  });
};

export const useSimulateIncoming = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: { phone: string; text: string; reply_to_ref?: string }) =>
      fetchData<ApiResponse<SimulatedResult>>(`${url}${BASE}/tiruan/masuk`, { method: "POST", body }),
    onSuccess: () => refresh(),
    onError,
  });
};
