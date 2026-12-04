// Runs inside your LinkedIn tab, in your own logged-in session.
// It does what you would do by hand: scrolls the activity page, clicks
// "…see more" in each post and "Show more results" at the bottom, then reads
// the text it can see. Nothing is sent anywhere; the result is a download.
//
// LinkedIn changes its HTML now and then. If the export comes out empty,
// the selectors in SEL are the place to look.

(() => {
  if (window.__liExport) return; // injected twice: keep the first copy

  // Two kinds of markup are handled:
  //  - classic: each post is an element with data-urn="urn:li:activity:…"
  //    and readable class names (.update-components-text, …);
  //  - new (2025+): class names are random, there is no data-urn. But every
  //    post YOU wrote has a "View analytics" link with its id in the address
  //    (/analytics/post-summary/urn:li:activity:…/). Other people's posts and
  //    plain reposts don't have it, which is exactly the filter we want.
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
    // new markup
    analytics: 'a[href*="/analytics/post-summary/"]',
    cardStop: '[role="listitem"], article',
    newText: '[data-testid="expandable-text-box"], [data-testid*="expandable-text"], [data-testid*="commentary"]',
    // any spelling: /feed/update/urn:li:… or the percent-encoded urn%3Ali%3A…
    postLink: 'a[href*="/feed/update/"], a[href*="urn:li:activity:"], a[href*="urn:li:ugcPost:"]',
  };

  // "Jan reposted this", "Jan commented on this", "Jan likes this" etc.
  // Such items are someone else's post, so they are marked, not mixed in.
  const NOT_MINE = /repost|udostępni|comment|skomentow|like|lubi|reag|celebrat|support|wspier|love|insightful|funny|zabawn|ciekaw/i;
  const SEE_MORE_TAIL = /\s*(…|\.\.\.)\s*(see more|zobacz więcej|więcej|more|see less|zobacz mniej|mniej|less)\s*$/i;
  const SEE_MORE_TEXT = /^\s*((…|\.\.\.)\s*(see more|more|zobacz więcej|więcej)|see more|zobacz więcej)\s*$/i;
  const LOAD_MORE_TEXT = /show more results|load more|pokaż więcej wyników|wczytaj więcej|więcej wyników/i;
  const URN_RE = /urn:li:(activity|ugcPost|share):(\d{15,20})/;

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function urnOf(value) {
    let v = value || "";
    try { v = decodeURIComponent(v); } catch { /* keep as is */ }
    const m = URN_RE.exec(v);
    return m ? `urn:li:${m[1]}:${m[2]}` : "";
  }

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

  /** All posts on the page as {el, urn, kind}. */
  function findCards() {
    const classic = [...document.querySelectorAll(SEL.post)]
      .filter((el) => !el.parentElement?.closest(SEL.post))
      .map((el) => ({ el, urn: el.getAttribute("data-urn") || el.getAttribute("data-id"), kind: "classic" }));
    if (classic.length) return classic;

    const cards = [];
    const seen = new Set();
    const links = [...document.querySelectorAll(SEL.analytics)];
    for (const a of links) {
      const urn = urnOf(a.getAttribute("href"));
      if (!urn || seen.has(urn)) continue;
      seen.add(urn);
      // Climb to the biggest box that still holds only this one post, but
      // stop at the post's list item / article: a box above it could also
      // hold reposts, which have no analytics link. A list item that holds
      // little more than the link itself (e.g. a row of counters) is not
      // the post yet, so climbing goes on past it.
      let card = a;
      while (
        card.parentElement &&
        !card.parentElement.matches("body, main") &&
        card.parentElement.querySelectorAll(SEL.analytics).length === 1 &&
        !(card.matches(SEL.cardStop) && card.innerText.trim().length > 80)
      ) card = card.parentElement;
      cards.push({ el: card, urn, kind: "new" });
    }
    return cards;
  }

  /** The longest block of plain text in the card: that is the post. */
  function longestText(card) {
    let best = "";
    for (const el of card.querySelectorAll("span, p, div")) {
      if (el.querySelector("button, img, video, " + SEL.analytics)) continue;
      const t = el.innerText.trim();
      if (t.length > best.length) best = t;
    }
    return best;
  }

  function ownText(card, kind) {
    if (kind === "classic") {
      for (const el of card.querySelectorAll(SEL.text)) {
        const nested = el.closest(SEL.nested);
        if (nested && card.contains(nested) && nested !== card) continue;
        return el.innerText.replace(SEE_MORE_TAIL, "").trim();
      }
      return "";
    }
    const box = card.querySelector(SEL.newText); // first one = your words
    return (box ? box.innerText : longestText(card)).replace(SEE_MORE_TAIL, "").trim();
  }

  // Only "…more" buttons: the same toggle reads "show less" once a post is
  // open, and clicking it then would fold the text back.
  function seeMoreButtons(card) {
    return [...card.querySelectorAll("button")].filter((b) => {
      const label = `${b.innerText || ""} ${b.getAttribute("aria-label") || ""}`;
      if (/less|mniej/i.test(label)) return false;
      return SEE_MORE_TEXT.test(b.innerText || "") || (b.matches(SEL.seeMore) && /more|więcej/i.test(label));
    });
  }

  function readPost({ el: card, urn, kind }) {
    const header = kind === "classic" ? (card.querySelector(SEL.header)?.innerText || "").trim() : "";
    const text = ownText(card, kind);
    const article = card.querySelector(SEL.article);
    // your own words on top of someone else's post ("repost with thoughts")
    const isQuote = kind === "classic"
      ? [...card.querySelectorAll(SEL.nested)].some((n) => n !== card)
      : [...card.querySelectorAll(SEL.postLink)].some((a) => {
          // a link you put in your own text is not a quoted post
          const ownBox = card.querySelector(SEL.newText);
          if (ownBox && ownBox.contains(a)) return false;
          const other = urnOf(a.getAttribute("href"));
          return other && other.split(":").pop() !== urn.split(":").pop();
        });
    return {
      urn,
      url: `https://www.linkedin.com/feed/update/${urn}/`,
      date: dateFromUrn(urn),
      text,
      header,
      isRepost: Boolean(header && NOT_MINE.test(header)),
      isQuote,
      sharedUrl: article ? article.href.split("?")[0] : "",
      media: [...card.querySelectorAll(SEL.image)].map((i) => i.src).filter(Boolean),
    };
  }

  /** Counts only (no post text), saved when nothing was found, to fix selectors. */
  function diagnostics() {
    const count = (sel) => document.querySelectorAll(sel).length;
    const testids = {};
    for (const el of document.querySelectorAll("[data-testid]")) {
      const k = el.getAttribute("data-testid");
      testids[k] = (testids[k] || 0) + 1;
    }
    const urnAttrs = {};
    for (const el of document.querySelectorAll("*")) {
      for (const at of el.attributes) {
        if (URN_RE.test(at.value)) urnAttrs[at.name] = (urnAttrs[at.name] || 0) + 1;
      }
    }
    return {
      page: location.pathname.replace(/^\/in\/[^/]+/, "/in/…"), // no profile name
      classicPosts: count(SEL.post),
      analyticsLinks: count(SEL.analytics),
      postLinks: count(SEL.postLink),
      componentkey: count("[componentkey]"),
      sduiAnchors: count("[data-sdui-anchor-id]"),
      listitems: count('[role="listitem"]'),
      articles: count("article"),
      attributesWithUrn: urnAttrs,
      testids: Object.fromEntries(Object.entries(testids).sort((a, b) => b[1] - a[1]).slice(0, 40)),
      buttonsWithMore: [...document.querySelectorAll("button")]
        .filter((b) => /more|więcej/i.test(b.innerText || "")).length,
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
      .map((p) => `========== ${p.date.slice(0, 10)} ${p.url} ==========\n${p.text}\n`)
      .join("\n");
  }

  /** The element that actually scrolls: the page itself, or (in some
   *  layouts) a tall inner box with its own scrollbar. */
  function findScroller() {
    const page = document.scrollingElement || document.documentElement;
    if (page.scrollHeight > page.clientHeight + 50) return page;
    let best = page;
    for (const el of document.querySelectorAll("main, div, section")) {
      const st = getComputedStyle(el).overflowY;
      if ((st === "auto" || st === "scroll") && el.scrollHeight > el.clientHeight + 50 &&
          el.clientHeight > best.clientHeight * 0.5 && el.scrollHeight > (best === page ? 0 : best.scrollHeight)) {
        best = el;
      }
    }
    return best;
  }

  // Pace: one screen at a time, a few seconds of "reading" between screens,
  // and a longer break now and then. Slow on purpose: a few hundred posts
  // take 10-30 minutes, about as long as scrolling through them yourself.
  const PACE = {
    startWait: 4000,             // let the page settle before the first read
    perScreen: [3000, 7000],     // pause after each scroll, ms
    perSeeMore: [400, 1200],     // pause after each "…see more" click
    breakEvery: [12, 20],        // screens between longer breaks
    breakFor: [15000, 40000],    // the longer break, ms
    idleAtBottom: 6,             // rounds at the bottom with nothing new = done
    keepQuotes: false,           // true = also keep reposts with your own words
  };
  const between = ([min, max]) => min + Math.random() * (max - min);

  async function run(opts = {}) {
    const pace = { ...PACE, ...opts };
    const save = opts.save ?? true;
    if (window.__liExportRunning) return;
    window.__liExportRunning = true;

    const box = overlay();
    const status = box.querySelector("#li-exp-status");
    let stop = false;
    box.querySelector("#li-exp-stop").onclick = () => (stop = true);
    const show = (extra = "") => (status.textContent = `Znaleziono: ${found.size}${extra}`);

    const found = new Map(); // urn -> post
    let idle = 0;
    let screens = 0;
    let nextBreak = Math.round(between(pace.breakEvery));
    show(" (czekam, aż strona się załaduje)");
    await sleep(pace.startWait);

    while (!stop && idle < pace.idleAtBottom) {
      // expand the visible posts one by one, like reading them
      const cards = findCards();
      for (const card of cards) {
        for (const btn of seeMoreButtons(card.el)) {
          if (stop) break;
          btn.click();
          await sleep(between(pace.perSeeMore));
        }
      }

      const before = found.size;
      for (const card of findCards()) {
        const post = readPost(card);
        const old = found.get(post.urn);
        if (!old || post.text.length > old.text.length) found.set(post.urn, post);
      }

      const scroller = findScroller();
      const atBottom = scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 200;
      if (found.size > before) idle = 0;
      else if (atBottom) idle += 1;
      show(idle ? ` (koniec strony? sprawdzam ${idle}/${pace.idleAtBottom})` : "");

      if (atBottom) {
        const more = document.querySelector(SEL.loadMore) ||
          [...document.querySelectorAll("button")].find((b) => LOAD_MORE_TEXT.test(b.innerText || ""));
        more?.click();
      }
      // The page loads older posts only when you get near its end, so scroll
      // one screen down; at the end, also bring the last post into view.
      scroller.scrollBy({ top: Math.round(scroller.clientHeight * between([0.6, 0.9])), behavior: "smooth" });
      if (atBottom) cards.at(-1)?.el.scrollIntoView({ block: "end", behavior: "smooth" });
      await sleep(between(pace.perScreen));

      screens += 1;
      if (screens >= nextBreak && !stop) {
        const ms = between(pace.breakFor);
        show(` (przerwa ${Math.round(ms / 1000)} s)`);
        await sleep(ms);
        screens = 0;
        nextBreak = Math.round(between(pace.breakEvery));
      }
    }

    // only your own posts: no plain reposts, no comments or likes,
    // and (unless keepQuotes) no reposts with your own words on top
    const all = [...found.values()];
    const posts = all
      .filter((p) => p.text && !p.isRepost && (pace.keepQuotes || !p.isQuote))
      .sort((a, b) => a.date.localeCompare(b.date));
    const result = { exportedAt: new Date().toISOString(), page: location.href, posts };
    status.textContent = `Gotowe: ${posts.length} Twoich wpisów (pominięte reposty i inne: ${all.length - posts.length}).`;
    box.querySelector("#li-exp-stop").remove();
    if (save) {
      download("linkedin-posts.json", JSON.stringify(result, null, 2), "application/json");
      download("linkedin-posts.md", toMarkdown(posts), "text/markdown");
      if (!posts.length) {
        download("linkedin-debug.json", JSON.stringify(diagnostics(), null, 2), "application/json");
      }
    }
    window.__liExportRunning = false;
    return result;
  }

  window.__liExport = { run, findCards, readPost, dateFromUrn, diagnostics };
})();
