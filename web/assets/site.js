(() => {
  const banner = document.querySelector("#header-slides");
  const toggle = document.querySelector("#banner-toggle");
  if (banner && toggle) {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    let running = !reduced.matches;
    function showState() {
      banner.classList.toggle("is-paused", !running);
      toggle.textContent = running ? "画像の切り替えを停止" : "画像の切り替えを再開";
    }
    banner.classList.add("is-running");
    toggle.hidden = false;
    showState();
    toggle.addEventListener("click", () => {
      running = !running;
      banner.classList.toggle("motion-opt-in", running && reduced.matches);
      showState();
    });
    reduced.addEventListener("change", event => {
      running = !event.matches;
      banner.classList.remove("motion-opt-in");
      showState();
    });
  }

  const feedback = document.querySelector("#send-feedback");
  const article = document.querySelector(".reader article");
  const status = document.querySelector("#selection-status");
  if (!feedback || !article || !status) return;

  const original = new URL(feedback.href);
  document.addEventListener("selectionchange", () => {
    const selection = window.getSelection();
    if (!selection?.anchorNode || !selection.focusNode) return;
    if (!article.contains(selection.anchorNode) || !article.contains(selection.focusNode)) return;

    const quote = selection.toString().replace(/\s+/g, " ").trim();
    const target = new URL(original);
    if (quote) {
      const context = new URL(location.href);
      const start = selection.getRangeAt(0).startContainer;
      const element = start.nodeType === Node.ELEMENT_NODE ? start : start.parentElement;
      const previous = [...article.querySelectorAll("h2[id], h3[id], h4[id]")].filter(heading =>
        heading === element || heading.contains(element) ||
        (heading.compareDocumentPosition(element) & Node.DOCUMENT_POSITION_FOLLOWING)
      ).at(-1);
      if (previous) context.hash = previous.id;
      const body = original.searchParams.get("body") || "";
      target.searchParams.set("body", body + "\n選択箇所：\n> " + quote.slice(0, 280) + "\n\n参照先：" + context.href);
      status.textContent = "選択した本文をGitHubの投稿下書きに添えます。";
    } else {
      status.textContent = "";
    }
    feedback.href = target.href;
  });
})();
