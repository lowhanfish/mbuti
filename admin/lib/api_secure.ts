import { errorMessageFrom, requestServer, sendRequest } from "@/lib/transport";
import { useUrlStore } from "@/store/useUrlStore";

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(^|;\\s*)(${name})=([^;]*)`));
  return match ? decodeURIComponent(match[3]) : null;
}

/** Sama dengan `CSRF_COOKIE` di backend. */
const CSRF_COOKIE = "mbuti_csrf";

let refreshPromise: Promise<void> | null = null;

export interface FetchOption extends Omit<RequestInit, "body"> {
  body?: BodyInit | Record<string, unknown> | unknown[] | null;
}

const PUBLIC_PATHS = ["/", "/login"];

/** Permintaan ber-sesi: cookie HttpOnly, token CSRF, dan refresh otomatis sekali saat 401. */
export const fetchData = async <T>(
  url: string,
  option: FetchOption = {},
  shouldRetry = true
): Promise<T> => {
  const { method, headers, body: rawBody, ...otherOption } = option;
  const httpMethod = (method ?? "GET").toUpperCase();
  const isFormData = typeof FormData !== "undefined" && rawBody instanceof FormData;

  const headerObj: Record<string, string> = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...((headers as Record<string, string>) ?? {}),
  };

  if (typeof window !== "undefined" && ["POST", "PUT", "PATCH", "DELETE"].includes(httpMethod)) {
    const csrfToken = getCookie(CSRF_COOKIE);
    if (csrfToken && !headerObj["X-CSRF-Token"]) {
      headerObj["X-CSRF-Token"] = csrfToken;
    }
  }

  const body =
    isFormData || typeof rawBody === "string" || rawBody == null
      ? (rawBody as BodyInit | null | undefined)
      : JSON.stringify(rawBody);

  const result = await sendRequest(url, {
    ...otherOption,
    body,
    method: httpMethod,
    headers: headerObj,
  });

  if (result.status === 401 && shouldRetry) {
    if (typeof window !== "undefined" && PUBLIC_PATHS.includes(window.location.pathname)) {
      throw new Error("Sesi belum terautentikasi.");
    }
    await refreshSession();
    return fetchData<T>(url, option, false);
  }

  if (!result.ok) {
    throw new Error(errorMessageFrom(result.data, result.status));
  }
  return result.data as T;
};

/** Unduh berkas dari backend, dengan perpanjangan sesi seperti permintaan lain. */
export const downloadFile = async (url: string, fileName: string, shouldRetry = true): Promise<void> => {
  const res = await requestServer(url, { method: "GET" });
  if (res.status === 401 && shouldRetry) {
    await refreshSession();
    return downloadFile(url, fileName, false);
  }
  if (!res.ok) {
    throw new Error(errorMessageFrom(await res.json().catch(() => null), res.status));
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await res.blob());
  link.download = fileName;
  link.click();
  // Beri waktu peramban memulai unduhan sebelum alamat sementaranya dilepas
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
};

const refreshSession = async (): Promise<void> => {
  // Satu permintaan refresh dipakai bersama oleh banyak 401 yang datang bersamaan
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const refreshUrl = useUrlStore.getState().URL.REFRESH;
      const csrfToken = getCookie(CSRF_COOKIE);
      const result = await sendRequest(refreshUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(csrfToken ? { "X-CSRF-Token": csrfToken } : {}) },
      });
      if (!result.ok) {
        if (typeof window !== "undefined" && window.location.pathname !== "/login") {
          window.location.replace("/login");
        }
        throw new Error("Sesi login telah berakhir. Silakan masuk kembali.");
      }
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
};
