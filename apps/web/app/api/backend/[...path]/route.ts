import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

const API_BASE_URL =
  process.env.API_INTERNAL_BASE_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://localhost:8000";

const COOKIE_PATH = "/api/backend";
const REFRESH_MAX_AGE = 30 * 24 * 60 * 60;

function cookieOptions(maxAge: number) {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax" as const,
    path: COOKIE_PATH,
    maxAge,
  };
}

function clearAuthCookies(response: NextResponse) {
  response.cookies.set("op_access", "", cookieOptions(0));
  response.cookies.set("op_refresh", "", cookieOptions(0));
}

function setAuthCookies(
  response: NextResponse,
  accessToken: string,
  refreshToken: string,
  expiresIn: number,
) {
  response.cookies.set("op_access", accessToken, cookieOptions(expiresIn));
  response.cookies.set("op_refresh", refreshToken, cookieOptions(REFRESH_MAX_AGE));
}

async function callBackend(
  url: string,
  method: string,
  body: ArrayBuffer | string | undefined,
  accessToken?: string,
): Promise<Response> {
  const headers = new Headers({ Accept: "application/json" });
  if (body !== undefined) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  return fetch(url, {
    method,
    headers,
    body,
    cache: "no-store",
    redirect: "manual",
  });
}

function backendUrl(path: string[], search: string): string {
  const safePath = path.map((part) => encodeURIComponent(part)).join("/");
  return `${API_BASE_URL.replace(/\/$/, "")}/v1/${safePath}${search}`;
}

export async function proxyRequest(
  request: NextRequest,
  context: RouteContext,
): Promise<NextResponse> {
  const { path } = await context.params;
  const joinedPath = path.join("/");
  const url = backendUrl(path, request.nextUrl.search);
  const method = request.method;
  const currentAccess = request.cookies.get("op_access")?.value;
  const refreshToken = request.cookies.get("op_refresh")?.value;

  let body: ArrayBuffer | string | undefined;
  if (method !== "GET" && method !== "HEAD") {
    body = joinedPath === "auth/logout"
      ? JSON.stringify({ refresh_token: refreshToken ?? "" })
      : await request.arrayBuffer();
  }

  if (joinedPath === "auth/logout") {
    let upstream: Response | null = null;
    if (refreshToken) {
      upstream = await callBackend(url, method, body);
    }
    const response = upstream
      ? new NextResponse(await upstream.arrayBuffer(), {
          status: upstream.status,
          headers: {
            "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
            "Cache-Control": "no-store",
          },
        })
      : NextResponse.json({ message: "Çıkış yapıldı." });
    clearAuthCookies(response);
    return response;
  }

  let upstream = await callBackend(url, method, body, currentAccess);

  if (
    upstream.status === 401 &&
    currentAccess &&
    refreshToken &&
    joinedPath !== "auth/login" &&
    joinedPath !== "auth/refresh"
  ) {
    const refreshResponse = await callBackend(
      `${API_BASE_URL.replace(/\/$/, "")}/v1/auth/refresh`,
      "POST",
      JSON.stringify({ refresh_token: refreshToken }),
    );
    if (refreshResponse.ok) {
      const tokens = (await refreshResponse.json()) as {
        access_token: string;
        refresh_token: string;
        expires_in: number;
      };
      upstream = await callBackend(url, method, body, tokens.access_token);
      const response = new NextResponse(await upstream.arrayBuffer(), {
        status: upstream.status,
        headers: {
          "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
          "Cache-Control": "no-store",
        },
      });
      setAuthCookies(
        response,
        tokens.access_token,
        tokens.refresh_token,
        tokens.expires_in,
      );
      return response;
    }
    const response = new NextResponse(await upstream.arrayBuffer(), {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
        "Cache-Control": "no-store",
      },
    });
    clearAuthCookies(response);
    return response;
  }

  if (joinedPath === "auth/login" && upstream.ok) {
    const tokens = (await upstream.json()) as {
      access_token: string;
      refresh_token: string;
      expires_in: number;
    };
    const response = NextResponse.json(
      { authenticated: true },
      { status: upstream.status, headers: { "Cache-Control": "no-store" } },
    );
    setAuthCookies(
      response,
      tokens.access_token,
      tokens.refresh_token,
      tokens.expires_in,
    );
    return response;
  }

  return new NextResponse(await upstream.arrayBuffer(), {
    status: upstream.status,
    headers: {
      "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
      "Cache-Control": "no-store",
    },
  });
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest;
export const DELETE = proxyRequest;
