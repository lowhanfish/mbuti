"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchData } from "@/lib/api_secure";
import { useUrlStore } from "@/store/useUrlStore";
import type { Conversation, DecideProposalInterface, SendMessageInterface } from "../types";

const BASE = "/api/v1/admin/manajer";
const QUERY_KEY = ["manajer"];

/** `limit`: banyaknya pesan terakhir yang ditampilkan */
export const useResponseMessages = (limit: number) => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  const { data, isLoading, isError, isPlaceholderData, error, refetch } = useQuery({
    queryFn: () => fetchData<Conversation>(`${url}${BASE}/pesan?limit=${limit}`),
    queryKey: [...QUERY_KEY, limit],
    // Yang sudah tampil tidak hilang selagi pesan lama dimuat
    placeholderData: keepPreviousData,
    // Kabar tugas datang dari latar belakang dan dari WhatsApp
    refetchInterval: () => (queryClient.isMutating() ? false : 5000),
  });
  return { List: data?.data ?? [], hasMore: data?.has_more ?? false, loadingOlder: isPlaceholderData, isLoading, isError, error, refetch };
};

export const useSendMessage = (limit: number) => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: SendMessageInterface) => fetchData<Conversation>(`${url}${BASE}/pesan?limit=${limit}`, { method: "POST", body: { ...body } }),
    onSuccess: (data) => {
      queryClient.setQueryData([...QUERY_KEY, limit], data);
      // Persetujuan lewat kalimat juga membuat tugas
      queryClient.invalidateQueries({ queryKey: ["tugas"] });
      queryClient.invalidateQueries({ queryKey: ["tugas-rutin"] });
    },
    // Pesannya bisa sudah tersimpan walau jawabannya gagal
    onError: () => queryClient.invalidateQueries({ queryKey: QUERY_KEY }),
  });
};

export const useDecideProposal = (limit: number) => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, action }: DecideProposalInterface) =>
      fetchData<Conversation>(`${url}${BASE}/usulan/${id}/${action}?limit=${limit}`, { method: "POST" }),
    onSuccess: (data) => {
      queryClient.setQueryData([...QUERY_KEY, limit], data);
      queryClient.invalidateQueries({ queryKey: ["tugas"] });
      queryClient.invalidateQueries({ queryKey: ["tugas-rutin"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: () => queryClient.invalidateQueries({ queryKey: QUERY_KEY }),
  });
};

/** Berkas skill .md dikirim ke manajer, yang mengusulkan role-nya. */
export const useSendSkill = (limit: number) => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { filename: string; content: string; note: string }) =>
      fetchData<Conversation>(`${url}${BASE}/skill?limit=${limit}`, { method: "POST", body }),
    onSuccess: (data) => queryClient.setQueryData([...QUERY_KEY, limit], data),
    onError: () => queryClient.invalidateQueries({ queryKey: QUERY_KEY }),
  });
};
