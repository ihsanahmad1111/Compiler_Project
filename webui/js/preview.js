function injectIntoHtml(html, css, js) {
  let documentHtml = html
    .replace(/<link[^>]+href=["']style\.css["'][^>]*>/i, "")
    .replace(/<script[^>]+src=["']script\.js["'][^>]*><\/script>/i, "");

  const styleTag = `<style>${css}</style>`;
  const scriptTag = `<script>${js.replace(/<\/script>/gi, "<\\/script>")}<\/script>`;
  const commandProxy = `<script>window.__pendingMarkPresentDeckCommands=[];window.addEventListener('message',function(event){if(!event.data||!event.data.markPresentCommand)return;var command=event.data.markPresentCommand;var invoke=function(){return window.MarkPresentDeck&&typeof window.MarkPresentDeck[command]==='function'?(window.MarkPresentDeck[command](),true):false;};if(!invoke()){window.__pendingMarkPresentDeckCommands.push(command);}});function flushPending(){if(!window.__pendingMarkPresentDeckCommands.length||!window.MarkPresentDeck)return;var pending=window.__pendingMarkPresentDeckCommands.slice();window.__pendingMarkPresentDeckCommands=[];for(var i=0;i<pending.length;i++){var cmd=pending[i];if(typeof window.MarkPresentDeck?.[cmd]==='function'){window.MarkPresentDeck[cmd]();}}}window.addEventListener('load',flushPending);var __previewCmdInterval=setInterval(function(){if(window.MarkPresentDeck){flushPending();clearInterval(__previewCmdInterval);}},100);var __previewStyle=document.createElement('style');__previewStyle.textContent='html,body{height:100%!important;overflow:auto!important;} .markpresent-deck{height:auto!important;min-height:auto!important;overflow:auto!important;}';document.head.appendChild(__previewStyle);<\/script>`;

  if (documentHtml.includes("</head>")) {
    documentHtml = documentHtml.replace("</head>", `${styleTag}</head>`);
  } else {
    documentHtml = `${styleTag}${documentHtml}`;
  }

  if (documentHtml.includes("</body>")) {
    documentHtml = documentHtml.replace("</body>", `${commandProxy}${scriptTag}</body>`);
  } else {
    documentHtml = `${documentHtml}${commandProxy}${scriptTag}`;
  }

  return documentHtml;
}

const pendingViewerCommands = [];

export function renderPreview(html, css, js) {
  const iframe = document.querySelector("#preview");
  iframe.classList.remove("preview-fade-in");
  iframe.onload = () => {
    while (pendingViewerCommands.length) {
      const command = pendingViewerCommands.shift();
      iframe.contentWindow?.postMessage({ markPresentCommand: command }, "*");
    }
  };
  iframe.srcdoc = injectIntoHtml(html, css, js);

  requestAnimationFrame(() => {
    iframe.classList.add("preview-fade-in");
  });
}

function sendViewerCommand(command) {
  const iframe = document.querySelector("#preview");
  const targetWindow = iframe.contentWindow;
  if (targetWindow) {
    targetWindow.postMessage({ markPresentCommand: command }, "*");
    return;
  }

  pendingViewerCommands.push(command);
}

export function nextSlide() {
  sendViewerCommand("next");
}

export function previousSlide() {
  sendViewerCommand("prev");
}
