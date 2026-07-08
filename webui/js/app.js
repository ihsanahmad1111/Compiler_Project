import { compileMarkdown } from "./api.js";
import { getEditorContent, initEditor, scrollEditorToLine, setEditorContent } from "./editor.js";
import { nextSlide, previousSlide, renderPreview } from "./preview.js";

const compileButton = document.querySelector("#compile");
const loadExampleButton = document.querySelector("#load-example");
const downloadButton = document.querySelector("#download-deck");
const errorBanner = document.querySelector("#error");
const loader = document.querySelector("#loader");
const statusPill = document.querySelector("#compile-status");
const divider = document.querySelector("#divider");
const viewerPrevButton = document.querySelector("#viewer-prev");
const viewerNextButton = document.querySelector("#viewer-next");

let lastCompiled = null;

const PPTX_GLOBALS = ["pptxgen", "PptxGenJS", "PPTXGenJS", "pptx"];

function getPptxConstructor() {
  for (const key of PPTX_GLOBALS) {
    if (window[key]) {
      return window[key];
    }
  }
  return null;
}

function updateDownloadButtonState() {
  const exporterReady = Boolean(getPptxConstructor());
  downloadButton.disabled = !lastCompiled || !exporterReady;
  downloadButton.title = lastCompiled
    ? exporterReady
      ? "Download the generated presentation as a .pptx PowerPoint file"
      : "PowerPoint exporter is still loading. Please wait a moment."
    : "Download the generated presentation after compiling.";
}

function waitForPptxLibrary(timeoutMs = 5000) {
  return new Promise((resolve) => {
    if (getPptxConstructor()) {
      resolve(true);
      return;
    }

    const start = Date.now();
    const interval = setInterval(() => {
      if (getPptxConstructor()) {
        clearInterval(interval);
        resolve(true);
        return;
      }

      if (Date.now() - start >= timeoutMs) {
        clearInterval(interval);
        resolve(false);
      }
    }, 100);
  });
}

function setLoading(isLoading) {
  loader.hidden = !isLoading;
  compileButton.disabled = isLoading;
  compileButton.classList.toggle("is-loading", isLoading);
  if (isLoading) {
    statusPill.textContent = "Compiling";
    statusPill.classList.remove("is-error", "is-success");
  }
}

function showError(error) {
  const line = error.line ? `Line ${error.line}` : "Line unavailable";
  errorBanner.replaceChildren();
  const title = document.createElement("strong");
  title.textContent = `${error.stage || "compile"} error`;
  const detail = document.createElement("span");
  detail.textContent = `${line}: ${error.message}`;
  errorBanner.append(title, detail);
  errorBanner.hidden = false;
  statusPill.textContent = "Error";
  statusPill.classList.add("is-error");
  scrollEditorToLine(error.line);
}

function clearError() {
  errorBanner.hidden = true;
  errorBanner.textContent = "";
}

async function compileCurrentDocument() {
  clearError();
  setLoading(true);
  try {
    const result = await compileMarkdown(getEditorContent());
    lastCompiled = result;
    renderPreview(result.html, result.css, result.js);
    updateDownloadButtonState();
    statusPill.textContent = "Compiled";
    statusPill.classList.add("is-success");
  } catch (error) {
    showError(error);
  } finally {
    setLoading(false);
  }
}

async function loadExample() {
  clearError();
  const response = await fetch("/examples/demo1.mdp");
  if (!response.ok) {
    showError({
      stage: "example",
      message: `Unable to load examples/demo1.mdp: ${response.statusText}`,
      line: null
    });
    return;
  }
  setEditorContent(await response.text());
  await compileCurrentDocument();
}

async function downloadDeck() {
  if (!lastCompiled) return;

  const exporterReady = await waitForPptxLibrary();
  if (!exporterReady) {
    showError({
      stage: "download",
      message: "PowerPoint exporter is still loading. Please reload the page or check your network.",
      line: null,
    });
    return;
  }

  const PPTXConstructor = getPptxConstructor();
  if (!PPTXConstructor) {
    showError({
      stage: "download",
      message: "PowerPoint exporter could not be initialized. Please reload the page and try again.",
      line: null,
    });
    return;
  }

  const pptx = new PPTXConstructor();
  pptx.layout = "LAYOUT_WIDE";
  pptx.author = "MarkPresent";
  pptx.subject = "Generated MarkPresent slide deck";
  pptx.title = "MarkPresent Deck";
  pptx.company = "MarkPresent";

  const doc = new DOMParser().parseFromString(lastCompiled.html, "text/html");
  const sections = Array.from(doc.querySelectorAll("section.slide"));

  if (!sections.length) {
    const slide = pptx.addSlide();
    slide.background = { color: "F5F7FB" };
    slide.addText("MarkPresent Deck", {
      x: 0.7,
      y: 0.6,
      w: 12,
      h: 0.6,
      fontFace: "Aptos Display",
      fontSize: 34,
      bold: true,
      color: "162033"
    });
  }

  sections.forEach((section) => {
    const slide = pptx.addSlide();
    slide.background = { color: "F5F7FB" };
    slide.addShape(pptx.ShapeType.rect, {
      x: 0.45,
      y: 0.35,
      w: 12.45,
      h: 6.55,
      fill: { color: "FFFFFF" },
      line: { color: "D8DEE9", transparency: 10 },
      radius: 0.12
    });

    const title = section.querySelector("h1, h2, h3")?.textContent?.trim() || "Untitled Slide";
    slide.addText(title, {
      x: 0.85,
      y: 0.72,
      w: 11.6,
      h: 0.7,
      fontFace: "Aptos Display",
      fontSize: 30,
      bold: true,
      color: "162033",
      margin: 0
    });

    const bulletItems = Array.from(section.querySelectorAll("li"))
      .map((item) => item.childNodes[0]?.textContent?.trim())
      .filter(Boolean);

    if (bulletItems.length) {
      slide.addText(
        bulletItems.map((text) => ({ text, options: { bullet: { type: "bullet" } } })),
        {
          x: 1.05,
          y: 1.62,
          w: 7.25,
          h: 3.5,
          fontFace: "Aptos",
          fontSize: 18,
          color: "162033",
          breakLine: false,
          fit: "shrink",
          paraSpaceAfterPt: 8
        }
      );
    }

    const code = section.querySelector("pre code")?.textContent?.trim();
    if (code) {
      slide.addShape(pptx.ShapeType.roundRect, {
        x: 1.05,
        y: bulletItems.length ? 5.0 : 1.7,
        w: 10.9,
        h: bulletItems.length ? 1.2 : 3.6,
        fill: { color: "111827" },
        line: { color: "111827" },
        radius: 0.12
      });
      slide.addText(code, {
        x: 1.25,
        y: bulletItems.length ? 5.18 : 1.92,
        w: 10.5,
        h: bulletItems.length ? 0.82 : 3.1,
        fontFace: "Cascadia Mono",
        fontSize: 12,
        color: "F8FAFC",
        fit: "shrink",
        margin: 0
      });
    }
  });

  await pptx.writeFile({ fileName: "markpresent_deck.pptx" });
}

function initResizeDivider() {
  let dragging = false;

  divider.addEventListener("pointerdown", (event) => {
    dragging = true;
    divider.classList.add("is-dragging");
    divider.setPointerCapture(event.pointerId);
  });

  divider.addEventListener("pointermove", (event) => {
    if (!dragging || window.matchMedia("(max-width: 980px)").matches) return;
    const width = Math.min(68, Math.max(28, (event.clientX / window.innerWidth) * 100));
    document.documentElement.style.setProperty("--editor-width", `${width}%`);
  });

  divider.addEventListener("pointerup", (event) => {
    dragging = false;
    divider.classList.remove("is-dragging");
    divider.releasePointerCapture(event.pointerId);
  });
}

initEditor();
initResizeDivider();
window.addEventListener("load", updateDownloadButtonState);
updateDownloadButtonState();
compileButton.addEventListener("click", compileCurrentDocument);
loadExampleButton.addEventListener("click", loadExample);
downloadButton.addEventListener("click", downloadDeck);
viewerPrevButton.addEventListener("click", previousSlide);
viewerNextButton.addEventListener("click", nextSlide);
compileCurrentDocument();
