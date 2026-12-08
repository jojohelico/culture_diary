// Loaded with `defer` right after htmx. No inline scripts anywhere: the CSP is script-src 'self'.
(function () {
  "use strict";

  // Keep htmx compatible with the strict Content-Security-Policy.
  htmx.config.includeIndicatorStyles = false; // would inject an inline <style>; see assets/app.css
  htmx.config.allowEval = false; // no hx-on / js: expressions
  htmx.config.allowScriptTags = false; // never execute <script> from swapped content

  // Validation errors come back as 422 with the re-rendered form fragment.
  // htmx does not swap 4xx responses by default, so allow it for 422 only.
  document.addEventListener("htmx:beforeSwap", function (event) {
    if (event.detail.xhr.status === 422) {
      event.detail.shouldSwap = true;
      event.detail.isError = false;
    }
  });
})();
