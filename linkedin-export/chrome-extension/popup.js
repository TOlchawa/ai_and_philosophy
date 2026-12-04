// The popup only starts things. The work runs in the page (extractor.js),
// because a popup closes as soon as you click anywhere else.

const POSTS_PAGE = "https://www.linkedin.com/in/me/recent-activity/shares/";
const msg = (text) => (document.getElementById("msg").textContent = text);

document.getElementById("open").addEventListener("click", () => {
  chrome.tabs.create({ url: POSTS_PAGE });
  window.close();
});

document.getElementById("start").addEventListener("click", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !/^https:\/\/www\.linkedin\.com\//.test(tab.url || "")) {
    msg("Najpierw otwórz LinkedIn (krok 1).");
    return;
  }
  if (!/recent-activity/.test(tab.url)) {
    msg("To nie jest strona aktywności. Wejdź w profil → Aktywność → Pokaż wszystkie.");
    return;
  }
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["extractor.js"] });
  await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => { window.__liExport.run(); }, // do not wait: it takes minutes
  });
  window.close();
});
