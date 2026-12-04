// Returns the current admin profile (with role) or 401.
// A blog editor removed from the KV list gets 401 here at once.

import { verifyJwt, json, unauthorized, isBlogEditor } from "../../_utils.js";

export const onRequestGet = async ({ request, env }) => {
  const payload = await verifyJwt(request, env);
  if (!payload) return unauthorized();
  const role = payload.role || "admin";
  if (role === "blog" && !(await isBlogEditor(payload.email, env))) return unauthorized("access removed");
  if (role !== "admin" && role !== "blog") return unauthorized();
  return json({ ok: true, email: payload.email, name: payload.name, role });
};
