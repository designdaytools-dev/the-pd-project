import http from "node:http";
import https from "node:https";
import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

const BACKEND_ORIGIN = (
  process.env.BACKEND_INTERNAL_URL || "http://localhost:8000"
).replace(/\/+$/, "");

const FORWARD_HEADERS = [
  "host",
  "cookie",
  "accept",
  "content-type",
  "x-csrftoken",
  "accept-language",
] as const;

function requestUpstream(
  target: URL,
  method: string,
  headers: Record<string, string>,
  body: Buffer | undefined,
): Promise<{
  status: number;
  headers: http.IncomingHttpHeaders;
  body: Buffer;
}> {
  return new Promise((resolve, reject) => {
    const transport = target.protocol === "https:" ? https : http;
    const req = transport.request(
      {
        protocol: target.protocol,
        hostname: target.hostname,
        port: target.port,
        path: `${target.pathname}${target.search}`,
        method,
        headers,
      },
      (res) => {
        const chunks: Buffer[] = [];
        res.on("data", (chunk: Buffer) => chunks.push(chunk));
        res.on("end", () =>
          resolve({
            status: res.statusCode ?? 502,
            headers: res.headers,
            body: Buffer.concat(chunks),
          }),
        );
      },
    );
    req.on("error", reject);
    if (body && body.length > 0) req.write(body);
    req.end();
  });
}

async function proxyToBackend(request: NextRequest): Promise<NextResponse> {
  const target = new URL(
    `${request.nextUrl.pathname}${request.nextUrl.search}`,
    BACKEND_ORIGIN,
  );
  const headers: Record<string, string> = {};
  for (const name of FORWARD_HEADERS) {
    const value = request.headers.get(name);
    if (value) headers[name] = value;
  }

  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  const body = hasBody ? Buffer.from(await request.arrayBuffer()) : undefined;

  try {
    const upstream = await requestUpstream(target, request.method, headers, body);
    const responseHeaders = new Headers();
    if (typeof upstream.headers["content-type"] === "string") {
      responseHeaders.set("content-type", upstream.headers["content-type"]);
    }
    if (typeof upstream.headers.location === "string") {
      responseHeaders.set("location", upstream.headers.location);
    }
    const setCookies = upstream.headers["set-cookie"];
    if (Array.isArray(setCookies)) {
      for (const cookie of setCookies) {
        responseHeaders.append("set-cookie", cookie);
      }
    }

    return new NextResponse(new Uint8Array(upstream.body), {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch {
    return NextResponse.json(
      { code: "backend_unavailable", detail: "Unable to reach the school server." },
      { status: 502 },
    );
  }
}

export const GET = proxyToBackend;
export const POST = proxyToBackend;
export const PUT = proxyToBackend;
export const PATCH = proxyToBackend;
export const DELETE = proxyToBackend;
