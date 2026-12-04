// Admin-only management of the blog-writer list (config/blog-editors.json,
// encrypted, read from main).
//   GET    /api/team/blog-editors          -> { ok, editors }
//   POST   /api/team/blog-editors {email}  -> add
//   DELETE /api/team/blog-editors {email}  -> remove (or ?email=)
// Writes open an admin/* PR that auto-merges after checks, so a change
// applies in about a minute. The middleware already 403s role "blog"; the
// check here is a second guard.

import {
  json,
  badRequest,
  forbidden,
  serverError,
  normalizeEmail,
  isValidEmail,
  isStaffEmail,
  isAdminEmail,
  loadBlogEditors,
  saveBlogEditors,
  STAFF_DOMAIN,
} from "../../_utils.js";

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
  try {
    return json({ ok: true, editors: await loadBlogEditors(env, { fresh: true }) });
  } catch (e) {
    return serverError(`Could not read the writer list: ${e.message}`);
  }
};

export const onRequestPost = async ({ request, env, data }) => {
  if (!isAdmin(data)) return forbidden();
  const email = await readEmail(request);
  if (!isValidEmail(email)) return badRequest("Enter a valid email address.");
  if (!isStaffEmail(email)) return badRequest(`Only @${STAFF_DOMAIN} staff accounts can be blog writers.`);
  if (isAdminEmail(email, env)) return badRequest("That email is already a full admin.");
  try {
    const list = await loadBlogEditors(env, { fresh: true });
    if (list.includes(email)) return badRequest("That email is already on the list.");
    const { editors } = await saveBlogEditors([...list, email], env, data?.admin?.email);
    return json({ ok: true, editors }, { status: 201 });
  } catch (e) {
    return serverError(`Could not update the writer list: ${e.message}`);
  }
};

export const onRequestDelete = async ({ request, env, data }) => {
  if (!isAdmin(data)) return forbidden();
  const email = await readEmail(request);
  if (!email) return badRequest("email is required");
  try {
    const list = await loadBlogEditors(env, { fresh: true });
    if (!list.includes(email)) return badRequest("That email is not on the list.");
    const { editors } = await saveBlogEditors(list.filter((e) => e !== email), env, data?.admin?.email);
    return json({ ok: true, editors });
  } catch (e) {
    return serverError(`Could not update the writer list: ${e.message}`);
  }
};
