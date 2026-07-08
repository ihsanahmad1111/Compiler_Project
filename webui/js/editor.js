let editor = null;

function defineMarkPresentMode() {
  if (!window.CodeMirror || window.CodeMirror.modes.markpresent) {
    return;
  }

  window.CodeMirror.defineMode("markpresent", (config) => {
    const markdown = window.CodeMirror.getMode(config, "markdown");
    const overlay = {
      token(stream) {
        if (stream.sol()) {
          if (stream.match("---slide---")) return "mp-slide";
          if (stream.match("??note")) return "mp-note";
          if (stream.match(/::layout(?::[^:]+)?::/)) return "mp-layout";
        }
        while (stream.next() != null && !stream.sol()) {
          if (stream.eol()) break;
        }
        return null;
      }
    };
    return window.CodeMirror.overlayMode(markdown, overlay);
  });
}

export function initEditor() {
  const textarea = document.querySelector("#source");
  if (!window.CodeMirror) {
    editor = {
      getValue: () => textarea.value,
      setValue: (value) => {
        textarea.value = value;
      },
      scrollToLine: () => undefined
    };
    return editor;
  }

  defineMarkPresentMode();
  editor = window.CodeMirror.fromTextArea(textarea, {
    mode: "markpresent",
    lineNumbers: true,
    lineWrapping: true,
    tabSize: 2,
    indentUnit: 2
  });
  return editor;
}

export function getEditorContent() {
  return editor ? editor.getValue() : document.querySelector("#source").value;
}

export function setEditorContent(value) {
  if (editor && editor.setValue) {
    editor.setValue(value);
  } else {
    document.querySelector("#source").value = value;
  }
}

export function scrollEditorToLine(line) {
  if (!line || !editor) return;
  if (editor.scrollIntoView) {
    editor.scrollIntoView({ line: Math.max(0, line - 1), ch: 0 }, 80);
  }
  if (editor.setCursor) {
    editor.setCursor(Math.max(0, line - 1), 0);
    editor.focus();
  }
}
