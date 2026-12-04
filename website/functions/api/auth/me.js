// Returns the current admin profile (with role) or 401.
// A blog editor removed from the writer list gets 401 here (within ~1 min).

import { verifyJwt, json, unauthorized, isBlogEditor } from "../../_utils.js";

export const onRequestGet = async ({ request, env }) => {
  const payload = await verifyJwt(request, env);
  if (!payload) return unauthorized();
  const role = payload.role || "admin";
  if (role === "blog") {
    let member;
    try {
      member = await isBlogEditor(payload.email, env);
    } catch {
      return json({ ok: false, error: "Could not check access. Try again in a minute." }, { status: 503 });
    }
    if (!member) return unauthorized("access removed");
  }
  if (role !== "admin" && role !== "blog") return unauthorized();
  return json({ ok: true, email: payload.email, name: payload.name, role });
};
