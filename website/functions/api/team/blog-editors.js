// Admin-only management of the blog-editor list (KV key "blog_editors").
//   GET    /api/team/blog-editors          -> { ok, connected, editors }
//   POST   /api/team/blog-editors {email}  -> add
//   DELETE /api/team/blog-editors {email}  -> remove (or ?email=)
// The middleware already 403s role "blog"; the check here is a second guard.

import {
  json,
  badRequest,
  forbidden,
  normalizeEmail,
  isValidEmail,
  isAdminEmail,
  loadBlogEditors,
  saveBlogEditors,
} from "../../_utils.js";

const NOT_CONNECTED = "Storage not connected yet. Bind a KV namespace as ADMIN_KV to the Pages project.";

function isAdmin(data) {
  return (data?.admin?.role || "admin") === "admin";
}

async function readEmail(request) {
  const q = new URL(request.url).searchParams.get("email");
  if (q) return normalizeEmail(q);
  try {
    const body = await request.json();
    return normalizeEmail(body && body.email);
  } catch {
    return "";
  }
}

export const onRequestGet = async ({ env, data }) => {
  if (!isAdmin(data)) return forbidden();
  if (!env.ADMIN_KV) return json({ ok: true, connected: false, editors: [] });
  return json({ ok: true, connected: true, editors: await loadBlogEditors(env) });
};

export const onRequestPost = async ({ request, env, data }) => {
  if (!isAdmin(data)) return forbidden();
  if (!env.ADMIN_KV) return json({ ok: false, error: NOT_CONNECTED }, { status: 503 });
  const email = await readEmail(request);
  if (!isValidEmail(email)) return badRequest("Enter a valid email address.");
  if (isAdminEmail(email, env)) return badRequest("That email is already a full admin.");
  const list = await loadBlogEditors(env);
  if (list.includes(email)) return badRequest("That email is already on the list.");
  const editors = await saveBlogEditors([...list, email], env);
  return json({ ok: true, connected: true, editors }, { status: 201 });
};

export const onRequestDelete = async ({ request, env, data }) => {
  if (!isAdmin(data)) return forbidden();
  if (!env.ADMIN_KV) return json({ ok: false, error: NOT_CONNECTED }, { status: 503 });
  const email = await readEmail(request);
  if (!email) return badRequest("email is required");
  const list = await loadBlogEditors(env);
  if (!list.includes(email)) return badRequest("That email is not on the list.");
  const editors = await saveBlogEditors(list.filter((e) => e !== email), env);
  return json({ ok: true, connected: true, editors });
};
