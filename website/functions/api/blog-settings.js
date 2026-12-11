// GET /api/blog-settings — current blog-settings.json + sha
// PUT /api/blog-settings — update blog-settings.json; open PR (admin/* auto-merges)

import {
  badRequest,
  ghGet,
  json,
  openPrWithFiles,
  serverError,
} from "../_utils.js";

const PATH = "assets/data/blog-settings.json";

export const onRequestGet = async ({ env }) => {
  try {
    const file = await ghGet(PATH, env);
    // No file yet means the build default: Key takeaways on.
    if (!file) return json({ keyTakeaways: { enabled: true }, sha: null });
    let data;
    try { data = JSON.parse(file.content); } catch { data = {}; }
    const enabled = !(data && data.keyTakeaways && data.keyTakeaways.enabled === false);
    return json({ ...data, keyTakeaways: { ...(data.keyTakeaways || {}), enabled }, sha: file.sha });
  } catch (e) {
    return serverError(`failed to load blog settings: ${e.message}`);
  }
};

export const onRequestPut = async ({ request, env, data }) => {
  let body;
  try { body = await request.json(); } catch { return badRequest("invalid JSON"); }
  const enabled = body && body.keyTakeaways && body.keyTakeaways.enabled;
  if (typeof enabled !== "boolean") {
    return badRequest("keyTakeaways.enabled must be true or false");
  }

  const clean = { keyTakeaways: { enabled } };
  const word = enabled ? "on" : "off";

  try {
    const pr = await openPrWithFiles({
      branchPrefix: "admin/blog-settings",
      files: [{ path: PATH, content: JSON.stringify(clean, null, 2) + "\n" }],
      message: `content: turn blog Key takeaways ${word}`,
      prTitle: `content: turn blog Key takeaways ${word}`,
      prSummary:
        `Sets \`keyTakeaways.enabled\` to \`${enabled}\` in \`${PATH}\`.\n\n` +
        (enabled
          ? "Every blog post with an opening Q&A (or an AI Summary section) shows a Key takeaways box beside the article after the next deploy."
          : "No blog post shows a Key takeaways box after the next deploy."),
      email: data?.admin?.email,
    }, env);
    return json({ ok: true, pr });
  } catch (e) {
    return serverError(`failed to update blog settings: ${e.message}`);
  }
};
