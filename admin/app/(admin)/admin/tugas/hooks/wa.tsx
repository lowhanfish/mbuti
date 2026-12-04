"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchData } from "@/lib/api_secure";
import { useUrlStore } from "@/store/useUrlStore";
import type { ApiResponse } from "@/types/global";
import type { WaTalk } from "../types";

/** Diskusi WhatsApp per pekerjaan pada tugas ini; dibaca ulang tiap 15 detik selama dibuka */
export const useResponseWaTalks = (taskId: string, open: boolean) => {
  const url = useUrlStore((state) => state.URL.APP);
  const { data, isLoading } = useQuery({
    queryFn: () => fetchData<ApiResponse<WaTalk[]>>(`${url}/api/v1/admin/tugas/${taskId}/diskusi-wa`),
    queryKey: ["tugas", "diskusi-wa", taskId],
    refetchInterval: open ? 15_000 : false,
  });
  return { Talks: data?.data ?? [], isLoading };
};
