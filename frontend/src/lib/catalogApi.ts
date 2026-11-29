/** Server-side catalog API base (Django). */
export function catalogApiBase(): string {
  const fromEnv = process.env.CATALOG_API_URL || process.env.API_PROXY_TARGET || "http://127.0.0.1:8001";
  const root = fromEnv.replace(/\/$/, "");
  if (root.includes("/api/v1")) return root;
  return `${root}/api/v1`;
}
