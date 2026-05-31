import { API_V1_PREFIX } from "@projiverse/shared";

import {
  ApiClientError,
  type ApiErrorResponse,
  type ApiResponse,
  isApiErrorResponse,
} from "@/lib/api/types";
import { getApiBaseUrl } from "@/lib/api-client";

export function getApiV1Url(path: string): string {
  const base = getApiBaseUrl();
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${base}${API_V1_PREFIX}${normalized}`;
}

async function parseResponse<T>(response: Response): Promise<T> {
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    if (isApiErrorResponse(body)) {
      throw new ApiClientError(body.error.message, {
        code: body.error.code,
        status: response.status,
        details: body.error.details,
      });
    }
    throw new ApiClientError(
      `Request failed (${response.status})`,
      { code: "HTTP_ERROR", status: response.status },
    );
  }

  return body as T;
}

export async function apiGetJson<TResponse>(
  path: string,
  init?: RequestInit,
): Promise<ApiResponse<TResponse>> {
  const response = await fetch(getApiV1Url(path), {
    method: "GET",
    cache: "no-store",
    ...init,
  });
  return parseResponse<ApiResponse<TResponse>>(response);
}

export async function apiPostJson<TResponse, TBody = unknown>(
  path: string,
  body?: TBody,
  init?: RequestInit,
): Promise<ApiResponse<TResponse>> {
  const response = await fetch(getApiV1Url(path), {
    method: "POST",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return parseResponse<ApiResponse<TResponse>>(response);
}

export async function apiUploadMultipart<TResponse>(
  path: string,
  formData: FormData,
  onProgress?: (percent: number) => void,
): Promise<ApiResponse<TResponse>> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", getApiV1Url(path));

    xhr.upload.addEventListener("progress", (event) => {
      if (!onProgress || !event.lengthComputable) return;
      onProgress(Math.round((event.loaded / event.total) * 100));
    });

    xhr.addEventListener("load", () => {
      let body: unknown = null;
      try {
        body = JSON.parse(xhr.responseText);
      } catch {
        body = null;
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(body as ApiResponse<TResponse>);
        return;
      }

      if (isApiErrorResponse(body)) {
        reject(
          new ApiClientError(body.error.message, {
            code: body.error.code,
            status: xhr.status,
            details: body.error.details,
          }),
        );
        return;
      }

      reject(
        new ApiClientError(`Upload failed (${xhr.status})`, {
          code: "HTTP_ERROR",
          status: xhr.status,
        }),
      );
    });

    xhr.addEventListener("error", () => {
      reject(
        new ApiClientError(
          "Network error during upload. Check your connection and try again.",
          { code: "NETWORK_ERROR", status: 0 },
        ),
      );
    });

    xhr.send(formData);
  });
}

export type { ApiErrorResponse, ApiResponse };
