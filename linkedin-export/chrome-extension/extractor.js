// Runs inside your LinkedIn tab, in your own logged-in session.
// It does what you would do by hand: scrolls the activity page, clicks
// "…see more" in each post and "Show more results" at the bottom, then reads
// the text it can see. Nothing is sent anywhere; the result is a download.
//
// LinkedIn changes its HTML now and then. If the export comes out empty,
// the selectors in SEL are the place to look.

(() => {
  if (window.__liExport) return; // injected twice: keep the first copy

  const SEL = {
    post: '[data-urn^="urn:li:activity:"], [data-id^="urn:li:activity:"]',
    text: [
      ".update-components-text",
      ".feed-shared-update-v2__description",
      ".feed-shared-inline-show-more-text",
      ".feed-shared-text",
    ].join(","),
    // a post you quoted (reposted with your own words) sits in here
    nested: ".update-components-mini-update-v2, .feed-shared-update-v2__content, .update-components-update-v2__commentary ~ div [data-urn]",
    seeMore: [
      "button.feed-shared-inline-show-more-text__see-more-less-toggle",
      "button.see-more",
      'button[aria-label*="see more" i]',
      'button[aria-label*="więcej" i]',
    ].join(","),
    loadMore: "button.scaffold-finite-scroll__load-button",
    header: ".update-components-header, .feed-shared-header",
    article: ".update-components-article a[href], .feed-shared-article a[href]",
    image: "img.update-components-image__image, .update-components-image img",
  };

  // "Jan reposted this", "Jan commented on this", "Jan likes this" etc.
  // Such items are someone else's post, so they are marked, not mixed in.
  const NOT_MINE = /repost|udostępni|comment|skomentow|like|lubi|reag|celebrat|support|wspier|love|insightful|funny|zabawn|ciekaw/i;
  const SEE_MORE_TAIL = /\s*(…|\.\.\.)\s*(see more|więcej|zobacz więcej|more)\s*$/i;

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const jitter = (min, max) => sleep(min + Math.random() * (max - min));

  /** Post ids hold their creation time: top bits = milliseconds since 1970. */
  function dateFromUrn(urn) {
    const m = /(\d{15,20})/.exec(urn || "");
    if (!m) return "";
    try {
      return new Date(Number(BigInt(m[1]) >> 22n)).toISOString();
    } catch {
      return "";
    }
  }

  function ownText(postEl) {
    for (const el of postEl.querySelectorAll(SEL.text)) {
      const nested = el.closest(SEL.nested);
      if (nested && postEl.contains(nested) && nested !== postEl) continue;
      return el.innerText.replace(SEE_MORE_TAIL, "").trim();
    }
    return "";
  }

  function readPost(postEl) {
    const urn = postEl.getAttribute("data-urn") || postEl.getAttribute("data-id");
    const header = (postEl.querySelector(SEL.header)?.innerText || "").trim();
    const text = ownText(postEl);
    const article = postEl.querySelector(SEL.article);
    return {
      urn,
      url: `https://www.linkedin.com/feed/update/${urn}/`,
      date: dateFromUrn(urn),
      text,
      header,
      isRepost: Boolean(header && NOT_MINE.test(header)),
      sharedUrl: article ? article.href.split("?")[0] : "",
      media: [...postEl.querySelectorAll(SEL.image)].map((i) => i.src).filter(Boolean),
    };
  }

  function overlay() {
    const box = document.createElement("div");
    box.style.cssText =
      "position:fixed;z-index:99999;right:16px;bottom:16px;padding:12px 14px;" +
      "background:#fff;color:#000;border:2px solid #0a66c2;border-radius:8px;" +
      "font:14px system-ui,sans-serif;box-shadow:0 4px 16px #0003;max-width:280px";
    box.innerHTML =
      '<b>Eksport wpisów</b><div id="li-exp-status">Start…</div>' +
      '<button id="li-exp-stop" style="margin-top:8px">Zatrzymaj i zapisz</button>';
    document.body.appendChild(box);
    return box;
  }

  function download(name, content, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([content], { type }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  function toMarkdown(posts) {
    return posts
      .filter((p) => !p.isRepost && p.text)
      .map((p) => `========== ${p.date.slice(0, 10)} ${p.url} ==========\n${p.text}\n`)
      .join("\n");
  }

  async function run(opts = {}) {
    const idleRoundsToStop = opts.idleRounds ?? 6; // rounds with nothing new
    const save = opts.save ?? true;
    if (window.__liExportRunning) return;
    window.__liExportRunning = true;

    const box = overlay();
    const status = box.querySelector("#li-exp-status");
    let stop = false;
    box.querySelector("#li-exp-stop").onclick = () => (stop = true);

    const found = new Map(); // urn -> post
    let idle = 0;
    while (!stop && idle < idleRoundsToStop) {
      for (const btn of document.querySelectorAll(SEL.seeMore)) {
        if (btn.closest(SEL.post) && /more|więcej/i.test(btn.innerText + btn.getAttribute("aria-label"))) {
          btn.click();
        }
      }
      await sleep(300);

      const before = found.size;
      for (const el of document.querySelectorAll(SEL.post)) {
        // the same urn can appear on a nested element; keep the outermost
        if (el.parentElement?.closest(SEL.post)) continue;
        const post = readPost(el);
        const old = found.get(post.urn);
        if (!old || post.text.length > old.text.length) found.set(post.urn, post);
      }
      idle = found.size > before ? 0 : idle + 1;
      status.textContent = `Znaleziono: ${found.size}` + (idle ? ` (czekam na kolejne… ${idle}/${idleRoundsToStop})` : "");

      document.querySelector(SEL.loadMore)?.click();
      window.scrollTo(0, document.documentElement.scrollHeight);
      await jitter(opts.minDelay ?? 1500, opts.maxDelay ?? 3000); // be gentle with LinkedIn
    }

    const posts = [...found.values()].sort((a, b) => a.date.localeCompare(b.date));
    const result = { exportedAt: new Date().toISOString(), page: location.href, posts };
    const own = posts.filter((p) => !p.isRepost && p.text).length;
    status.textContent = `Gotowe: ${posts.length} elementów, w tym ${own} Twoich wpisów.`;
    box.querySelector("#li-exp-stop").remove();
    if (save) {
      download("linkedin-posts.json", JSON.stringify(result, null, 2), "application/json");
      download("linkedin-posts.md", toMarkdown(posts), "text/markdown");
    }
    window.__liExportRunning = false;
    return result;
  }

  window.__liExport = { run, readPost, dateFromUrn };
})();
