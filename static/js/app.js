const STORAGE_KEY = "tinylinks_owned_links_v1";
const form = document.querySelector("#shorten-form");
const urlInput = document.querySelector("#url");
const aliasInput = document.querySelector("#alias");
const expiryInput = document.querySelector("#expiry");
const submitBtn = document.querySelector("#submit-btn");
const message = document.querySelector("#form-message");
const result = document.querySelector("#result");
const shortLink = document.querySelector("#short-link");
const copyBtn = document.querySelector("#copy-btn");
const qrBtn = document.querySelector("#qr-btn");
const qrArea = document.querySelector("#qr-area");
const qrImage = document.querySelector("#qr-image");
const qrDownload = document.querySelector("#qr-download");
const linksList = document.querySelector("#links-list");
const savedCount = document.querySelector("#saved-count");

function ownedLinks() {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"); }
  catch { return []; }
}
function saveLinks(links) { localStorage.setItem(STORAGE_KEY, JSON.stringify(links)); }
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[c]));
}
function showMessage(text, error = true) {
  message.textContent = text;
  message.className = "form-message " + (error ? "error" : "success");
}
function renderLinks() {
  const links = ownedLinks();
  savedCount.textContent = links.length + (links.length === 1 ? " link saved" : " links saved");
  if (!links.length) {
    linksList.innerHTML = '<div class="empty-state"><div class="empty-icon">↗</div><strong>No links yet</strong><p>Your short links will appear here.</p></div>';
    return;
  }
  linksList.innerHTML = links.map(link => `
    <article class="link-item" data-code="${escapeHtml(link.code)}">
      <div class="link-main"><a class="link-short" href="${escapeHtml(link.short_url)}" target="_blank" rel="noopener">${escapeHtml(link.short_url)}</a>
      <p class="link-original">${escapeHtml(link.original_url)}</p></div>
      <div class="link-stats"><strong class="click-count">—</strong><span>clicks</span></div>
      <div class="link-buttons"><button class="icon-btn copy-item" type="button">Copy</button><button class="icon-btn delete-item" type="button">Delete</button></div>
    </article>`).join("");
  links.forEach(async link => {
    try {
      const response = await fetch("/api/links/" + encodeURIComponent(link.code));
      if (!response.ok) return;
      const data = await response.json();
      const item = linksList.querySelector('[data-code="' + CSS.escape(link.code) + '"]');
      if (item) item.querySelector(".click-count").textContent = data.click_count;
    } catch {}
  });
}
form.addEventListener("submit", async event => {
  event.preventDefault();
  result.hidden = true;
  submitBtn.disabled = true;
  submitBtn.textContent = "Creating link…";
  try {
    const response = await fetch("/api/links", {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({url:urlInput.value.trim(), alias:aliasInput.value.trim(), expiry_days:expiryInput.value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not create your link.");
    const links = ownedLinks().filter(item => item.code !== data.code);
    links.unshift({code:data.code, short_url:data.short_url, original_url:data.original_url, owner_token:data.owner_token});
    saveLinks(links);
    shortLink.href = data.short_url;
    shortLink.textContent = data.short_url;
    document.querySelector("#expiry-note").textContent = data.expires_at ? "This link has an expiry date." : "This link does not expire.";
    qrImage.src = "/api/links/" + encodeURIComponent(data.code) + "/qr";
    qrDownload.href = qrImage.src;
    qrArea.hidden = true;
    result.hidden = false;
    showMessage("Link created successfully.", false);
    form.reset();
    renderLinks();
  } catch (error) { showMessage(error.message); }
  finally { submitBtn.disabled = false; submitBtn.innerHTML = 'Shorten URL <span>↗</span>'; }
});
copyBtn.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(shortLink.href); copyBtn.textContent = "Copied!"; }
  catch { showMessage("Copy isn't available here. Select and copy the link manually."); }
  setTimeout(() => copyBtn.textContent = "Copy", 1400);
});
qrBtn.addEventListener("click", () => {
  qrArea.hidden = !qrArea.hidden;
  qrBtn.textContent = qrArea.hidden ? "Show QR code" : "Hide QR code";
});
linksList.addEventListener("click", async event => {
  const item = event.target.closest(".link-item");
  if (!item) return;
  const link = ownedLinks().find(entry => entry.code === item.dataset.code);
  if (!link) return;
  if (event.target.closest(".copy-item")) {
    try { await navigator.clipboard.writeText(link.short_url); event.target.textContent = "Copied"; }
    catch { alert("Copy this link: " + link.short_url); }
  }
  if (event.target.closest(".delete-item")) {
    if (!confirm("Delete " + link.short_url + "? This cannot be undone.")) return;
    try {
      const response = await fetch("/api/links/" + encodeURIComponent(link.code), {
        method:"DELETE", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({owner_token:link.owner_token})
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not delete link.");
      saveLinks(ownedLinks().filter(entry => entry.code !== link.code));
      renderLinks();
    } catch (error) { alert(error.message); }
  }
});
document.querySelector("#domain-prefix").textContent = location.host + "/";
renderLinks();
