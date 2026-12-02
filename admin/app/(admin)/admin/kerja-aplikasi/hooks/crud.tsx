"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchData } from "@/lib/api_secure";
import { swallAlert } from "@/lib/show_swall";
import { useUrlStore } from "@/store/useUrlStore";
import type { ApiResponse } from "@/types/global";
import { isActiveRun, type AnswerRequest, type AppAccounts, type AppNote, type AppPath, type RunDetail } from "../types";

const QUERY_KEY = "kerja-aplikasi";
const LIVE_MS = 2000;

const useApi = () => {
  const url = useUrlStore((state) => state.URL.APP);
  return `${url}/api/v1/admin`;
};

export const useResponseAppAccounts = (roleId: string) => {
  const api = useApi();
  const { data } = useQuery({
    queryFn: () => fetchData<ApiResponse<AppAccounts>>(`${api}/role/${roleId}/akun-aplikasi`),
    queryKey: [QUERY_KEY, "accounts", roleId],
    enabled: Boolean(roleId),
  });
  return { Accounts: data?.data };
};

export const useResponseDetailRun = (id: string) => {
  const api = useApi();
  const { data, isLoading, isError, error } = useQuery({
    queryFn: () => fetchData<ApiResponse<RunDetail>>(`${api}/kerja-aplikasi/${id}`),
    queryKey: [QUERY_KEY, "run", id],
    enabled: Boolean(id),
    refetchInterval: (query) => (query.state.data && isActiveRun(query.state.data.data.status) ? LIVE_MS : false),
  });
  return { Run: data?.data, isLoading, isError, error };
};

const useAction = <TBody, TData = null>(request: (api: string, body: TBody) => [string, Record<string, unknown>?, string?], done: string) => {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: TBody) => {
      const [url, payload, method] = request(api, body);
      return fetchData<ApiResponse<TData>>(url, { method: method ?? "POST", body: payload });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEY] });
      if (done) swallAlert(done, "success");
    },
    onError: (err: Error) => swallAlert(`gagal: ${err.message}`, "error"),
  });
};

export const useDecideRun = (id: string) =>
  useAction<"approved" | "rejected", RunDetail>((api, decision) => [`${api}/kerja-aplikasi/${id}/putuskan`, { decision }], "");

export const useSubmitOtp = (id: string) =>
  useAction<string, RunDetail>((api, code) => [`${api}/kerja-aplikasi/${id}/otp`, { code }], "");

export const useStopRun = (id: string) => useAction<void, RunDetail>((api) => [`${api}/kerja-aplikasi/${id}/hentikan`], "putaran dihentikan");

/** Jawaban bisa dikirim dari halaman putaran, detail tugas, atau Persetujuan */
export const useAnswerRun = (id: string) => {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: AnswerRequest) => fetchData<ApiResponse<RunDetail>>(`${api}/kerja-aplikasi/${id}/jawab`, { method: "POST", body: { ...body } }),
    onSuccess: () => {
      for (const queryKey of [[QUERY_KEY], ["tugas"], ["persetujuan"], ["dashboard"]]) queryClient.invalidateQueries({ queryKey });
    },
    onError: (err: Error) => swallAlert(`gagal: ${err.message}`, "error"),
  });
};

export const useResponseNotes = (roleId: string, enabled: boolean) => {
  const api = useApi();
  const { data, isLoading } = useQuery({
    queryFn: () => fetchData<ApiResponse<AppNote[]>>(`${api}/role/${roleId}/catatan-aplikasi`),
    queryKey: [QUERY_KEY, "notes", roleId],
    enabled: enabled && Boolean(roleId),
  });
  return { Notes: data?.data, isLoading };
};

export const useUpdateNote = () =>
  useAction<{ id: string; text: string }, AppNote>((api, body) => [`${api}/catatan-aplikasi/${body.id}`, { text: body.text }, "PUT"], "catatan disimpan");

export const useDeleteNote = () => useAction<string>((api, id) => [`${api}/catatan-aplikasi/${id}/hapus`], "catatan dihapus");

export const useResponsePaths = (roleId: string, enabled: boolean) => {
  const api = useApi();
  const { data } = useQuery({
    queryFn: () => fetchData<ApiResponse<AppPath[]>>(`${api}/role/${roleId}/jalan-pintas`),
    queryKey: [QUERY_KEY, "paths", roleId],
    enabled: enabled && Boolean(roleId),
  });
  return { Paths: data?.data };
};

export const useDeletePath = () => useAction<string>((api, id) => [`${api}/jalan-pintas/${id}/hapus`], "jalan pintas dihapus");
