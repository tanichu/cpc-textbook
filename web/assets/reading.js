(() => {
  const key = "cpc-textbook:reading-bookmarks:v1";
  const chapterPath = /^chapters\/(?:0[1-9]|1[0-9]|2[01])\.html$/;

  function bookmarks() {
    try {
      const saved = JSON.parse(localStorage.getItem(key) || "[]");
      return Array.isArray(saved)
        ? saved.filter(item => item && chapterPath.test(item.path) &&
            typeof item.section === "string" && typeof item.anchor === "string" && Number.isFinite(item.savedAt))
        : [];
    } catch {
      return [];
    }
  }

  function href(mark) {
    return mark.path + (mark.anchor ? "#" + encodeURIComponent(mark.anchor) : "");
  }

  const chapter = document.querySelector("main article");
  if (chapter) {
    const button = document.querySelector("#save-reading-position");
    const message = document.querySelector("#save-reading-status");
    const path = "chapters/" + location.pathname.split("/").at(-1);
    const headings = [...chapter.querySelectorAll("h2[id], h3[id], h4[id]")];
    button?.addEventListener("click", () => {
      let current = null;
      for (const heading of headings) {
        if (heading.getBoundingClientRect().top > 150) break;
        current = heading;
      }
      const mark = {
        path,
        anchor: current?.id || "",
        section: current?.textContent.trim() || "章の冒頭",
        savedAt: Date.now()
      };
      try {
        localStorage.setItem(key, JSON.stringify([mark, ...bookmarks().filter(item => item.path !== path)]));
        message.textContent = "しおりを保存しました。";
      } catch {
        message.textContent = "このブラウザでは、しおりを保存できませんでした。";
      }
    });
    return;
  }

  const entries = bookmarks().sort((left, right) => right.savedAt - left.savedAt);
  const resume = document.querySelector("#resume-reading");
  for (const mark of entries) {
    const id = "ch" + mark.path.slice(9, 11);
    const row = document.getElementById(id);
    if (!row) continue;
    const actions = row.querySelector(".actions");
    const name = row.querySelector("strong")?.textContent || "";
    const link = document.createElement("a");
    link.className = "button";
    link.href = href(mark);
    link.textContent = "続きから";
    actions?.prepend(link);
    if (resume?.hidden) {
      resume.querySelector("a").href = href(mark);
      resume.querySelector("p").textContent = name + " · " + mark.section;
      resume.hidden = false;
    }
  }
})();
