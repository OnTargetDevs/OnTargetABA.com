// Verifies the admin JWT on every /api/* request except /api/auth/*.
// Attaches the decoded payload to context.data.admin for downstream handlers.
// Role "blog" is limited to the post routes in blogMayCall and is re-checked
// against the KV list on every request, so removal takes effect at once.

import {
  verifyJwt,
  unauthorized,
  forbidden,
  blogMayCall,
  isBlogEditor,
  clearAdminCookie,
} from "./_utils.js";

export const onRequest = async (context) => {
  const url = new URL(context.request.url);
  const path = url.pathname;

  // Auth endpoints don't require an existing session (they create it).
  // /OAuth/Callback is the path Google was whitelisted with — case-sensitive.
  if (path.startsWith("/api/auth/") || path === "/OAuth/Callback") {
    return context.next();
  }

  // Everything else under /api/ requires a valid session.
  if (path.startsWith("/api/")) {
    const admin = await verifyJwt(context.request, context.env);
    if (!admin) return unauthorized();
    // Tokens issued before roles existed were admin-only.
    const role = admin.role || "admin";
    if (role !== "admin") {
      if (role !== "blog") return forbidden();
      if (!blogMayCall(context.request.method, path)) return forbidden();
      if (!(await isBlogEditor(admin.email, context.env))) {
        const res = unauthorized("access removed");
        res.headers.append("set-cookie", clearAdminCookie());
        return res;
      }
    }
    context.data = { ...(context.data || {}), admin: { ...admin, role } };
    return context.next();
  }

  return context.next();
};
