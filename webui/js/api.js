export async function compileMarkdown(markdownText) {
  const compileUrl = new URL("/compile", window.location.origin).toString();
  let response;
  try {
    response = await fetch(compileUrl, {
      method: "POST",
      headers: {
        "Content-Type": "text/plain; charset=utf-8"
      },
      body: markdownText
    });
  } catch (error) {
    throw {
      stage: "network",
      message:
        error.message ||
        `Unable to reach compiler server at ${compileUrl}. Make sure the backend is running and you opened the UI from the server URL.`,
      line: null
    };
  }

  const payload = await response.json().catch(() => ({}));
  if (response.ok) {
    return payload;
  }

  const detail = payload.detail || {};
  throw {
    stage: detail.stage || "request",
    message: detail.message || response.statusText,
    line: detail.line || null
  };
}
