"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchData } from "@/lib/api_secure";
import { useUrlStore } from "@/store/useUrlStore";
import type { ApiResponse } from "@/types/global";
import type { DecideProposalInterface, ManagerMessage, SendMessageInterface } from "../types";

const BASE = "/api/v1/admin/manajer";
const QUERY_KEY = ["manajer"];

type Conversation = ApiResponse<ManagerMessage[]>;

export const useResponseMessages = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryFn: () => fetchData<Conversation>(`${url}${BASE}/pesan`),
    queryKey: QUERY_KEY,
    // Kabar tugas datang dari latar belakang dan dari WhatsApp
    refetchInterval: () => (queryClient.isMutating() ? false : 5000),
  });
  return { List: data?.data ?? [], isLoading, isError, error, refetch };
};

export const useSendMessage = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: SendMessageInterface) => fetchData<Conversation>(`${url}${BASE}/pesan`, { method: "POST", body: { ...body } }),
    onSuccess: (data) => {
      queryClient.setQueryData(QUERY_KEY, data);
      // Persetujuan lewat kalimat juga membuat tugas
      queryClient.invalidateQueries({ queryKey: ["tugas"] });
      queryClient.invalidateQueries({ queryKey: ["tugas-rutin"] });
    },
    // Pesannya bisa sudah tersimpan walau jawabannya gagal
    onError: () => queryClient.invalidateQueries({ queryKey: QUERY_KEY }),
  });
};

export const useDecideProposal = () => {
  const url = useUrlStore((state) => state.URL.APP);
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, action }: DecideProposalInterface) =>
      fetchData<Conversation>(`${url}${BASE}/usulan/${id}/${action}`, { method: "POST" }),
    onSuccess: (data) => {
      queryClient.setQueryData(QUERY_KEY, data);
      queryClient.invalidateQueries({ queryKey: ["tugas"] });
      queryClient.invalidateQueries({ queryKey: ["tugas-rutin"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: () => queryClient.invalidateQueries({ queryKey: QUERY_KEY }),
  });
};
