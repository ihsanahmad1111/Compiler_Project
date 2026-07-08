function injectIntoHtml(html, css, js) {
  let documentHtml = html
    .replace(/<link[^>]+href=["']style\.css["'][^>]*>/i, "")
    .replace(/<script[^>]+src=["']script\.js["'][^>]*><\/script>/i, "");

  const styleTag = `<style>${css}</style>`;
  const scriptTag = `<script>${js.replace(/<\/script>/gi, "<\\/script>")}<\/script>`;

  if (documentHtml.includes("</head>")) {
    documentHtml = documentHtml.replace("</head>", `${styleTag}</head>`);
  } else {
    documentHtml = `${styleTag}${documentHtml}`;
  }

  if (documentHtml.includes("</body>")) {
    documentHtml = documentHtml.replace("</body>", `${scriptTag}</body>`);
  } else {
    documentHtml = `${documentHtml}${scriptTag}`;
  }

  return documentHtml;
}

export function renderPreview(html, css, js) {
  const iframe = document.querySelector("#preview");
  iframe.classList.remove("preview-fade-in");
  iframe.srcdoc = injectIntoHtml(html, css, js);

  requestAnimationFrame(() => {
    iframe.classList.add("preview-fade-in");
  });
}

function sendViewerCommand(command) {
  const iframe = document.querySelector("#preview");
  const viewer = iframe.contentWindow && iframe.contentWindow.MarkPresentDeck;
  if (viewer && typeof viewer[command] === "function") {
    viewer[command]();
    return;
  }

  const key = command === "next" ? "ArrowRight" : "ArrowLeft";
  iframe.contentWindow?.dispatchEvent(new KeyboardEvent("keydown", { key }));
}

export function nextSlide() {
  sendViewerCommand("next");
}

export function previousSlide() {
  sendViewerCommand("prev");
}
