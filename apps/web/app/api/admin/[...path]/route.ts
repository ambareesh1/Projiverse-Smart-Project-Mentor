import { NextRequest, NextResponse } from "next/server";

const API_BASE =
  process.env.API_INTERNAL_BASE_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://localhost:8000";

const ADMIN_KEY = process.env.ADMIN_API_KEY;

async function proxyAdmin(request: NextRequest, pathSegments: string[]) {
  if (!ADMIN_KEY) {
    return NextResponse.json(
      {
        success: false,
        error: {
          code: "ADMIN_NOT_CONFIGURED",
          message: "Admin API key is not configured on the web server.",
        },
      },
      { status: 503 },
    );
  }

  const path = pathSegments.join("/");
  const search = request.nextUrl.search;
  const target = `${API_BASE.replace(/\/$/, "")}/api/v1/admin/${path}${search}`;

  const headers = new Headers();
  headers.set("X-Admin-Key", ADMIN_KEY);
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("Content-Type", contentType);

  const init: RequestInit = {
    method: request.method,
    headers,
    cache: "no-store",
  };

  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.text();
  }

  const upstream = await fetch(target, init);
  const body = await upstream.text();

  return new NextResponse(body, {
    status: upstream.status,
    headers: {
      "Content-Type": upstream.headers.get("content-type") ?? "application/json",
    },
  });
}

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxyAdmin(request, path);
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxyAdmin(request, path);
}

export async function PATCH(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxyAdmin(request, path);
}

export async function DELETE(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxyAdmin(request, path);
}
