export async function compileMarkdown(markdownText) {
  let response;
  try {
    response = await fetch("http://localhost:8000/compile", {
      method: "POST",
      headers: {
        "Content-Type": "text/plain; charset=utf-8"
      },
      body: markdownText
    });
  } catch (error) {
    throw {
      stage: "network",
      message: error.message || "Unable to reach compiler server at http://localhost:8000/compile",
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
