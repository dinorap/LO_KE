#!/usr/bin/env python3
"""
Standalone Admin Management Console (locket_admin_ui.py).
Completely isolated from the customer-facing storefront (locket_storefront_ui.py).
Served on dedicated Admin port 8899 (http://<ip>:8899/) and /admin.
"""


def render_standalone_admin_html() -> bytes:
    html = """<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin Console — Quản Trị Hệ Thống Locket Gold &amp; Spotify</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #090D16;
  --surface: #111827;
  --surface-2: #1E293B;
  --border: #263449;
  --text: #F8FAFC;
  --muted: #94A3B8;
  --amber: #FFB000;
  --amber-dark: #D97706;
  --green: #10B981;
  --red: #EF4444;
  --blue: #3B82F6;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 14px;
  line-height: 1.5;
}
.adm-topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  background: rgba(17, 24, 39, 0.92);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--border);
  padding: 12px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.adm-brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.adm-badge-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(135deg, #FFB000, #F59E0B);
  color: #1A1200;
  font-weight: 900;
  display: grid;
  place-items: center;
  font-size: 16px;
}
.adm-brand h1 {
  margin: 0;
  font-size: 16px;
  font-weight: 800;
  letter-spacing: -0.01em;
}
.adm-brand span {
  font-size: 12px;
  color: var(--muted);
  display: block;
}
.adm-auth-bar {
  display: flex;
  align-items: center;
  gap: 10px;
}
.adm-wrap {
  max-width: 1320px;
  margin: 0 auto;
  padding: 24px;
}
.adm-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 14px;
  margin-bottom: 20px;
}
.adm-stat {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px 18px;
}
.adm-stat-label {
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
}
.adm-stat-val {
  font-size: 26px;
  font-weight: 800;
  margin-top: 6px;
  color: var(--amber);
}
.adm-grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  margin-bottom: 18px;
}
@media (max-width: 960px) {
  .adm-grid-2 { grid-template-columns: 1fr; }
}
.adm-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 18px;
}
.adm-card h2 {
  margin: 0 0 14px;
  font-size: 15.5px;
  font-weight: 800;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 8px;
}
.adm-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.adm-input, .adm-select, .adm-textarea {
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text);
  padding: 10px 12px;
  border-radius: 10px;
  font-family: inherit;
  font-size: 13.5px;
  flex: 1;
  min-width: 140px;
}
.adm-input:focus, .adm-select:focus, .adm-textarea:focus {
  outline: 2px solid var(--amber);
  border-color: transparent;
}
.adm-btn {
  background: var(--amber);
  color: #1A1200;
  font-family: inherit;
  font-weight: 700;
  font-size: 13.5px;
  padding: 10px 16px;
  border-radius: 10px;
  border: none;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  text-decoration: none;
  white-space: nowrap;
}
.adm-btn:hover { filter: brightness(1.06); }
.adm-btn.green { background: var(--green); color: #052E16; }
.adm-btn.red { background: var(--red); color: #FFF; }
.adm-btn.ghost { background: var(--surface-2); color: var(--text); border: 1px solid var(--border); }
.adm-table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
th, td {
  padding: 11px 10px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: middle;
}
th {
  font-size: 11.5px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  font-weight: 700;
}
.adm-tag {
  display: inline-flex;
  align-items: center;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
}
code {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  background: var(--bg);
  padding: 3px 6px;
  border-radius: 6px;
  border: 1px solid var(--border);
}
</style>
</head>
<body>
<header class="adm-topbar">
  <div class="adm-brand">
    <div class="adm-badge-icon">🛡️</div>
    <div>
      <h1>UpLocket Admin Console (Hệ Thống Quản Trị Riêng Biệt)</h1>
      <span>Kích hoạt nhanh • Tạo Key • Khóa UID DRM chống share</span>
    </div>
  </div>
  <div class="adm-auth-bar">
    <input id="adm-key" class="adm-input" type="password" value="admin123" placeholder="Mật khẩu Admin" style="max-width:190px">
    <button class="adm-btn" onclick="loadAdmin()">🔄 Làm Mới Dữ Liệu</button>
    <a class="adm-btn ghost" href="/" target="_blank">↗ Xem Trang Web</a>
  </div>
</header>

<main class="adm-wrap">
  <div id="stats-row" class="adm-stats"></div>

  <div class="adm-grid-2">
    <section class="adm-card" style="margin-bottom:0">
      <h2>⚡ 1. Kích Hoạt Nhanh Cho Khách</h2>
      <div class="adm-row">
        <input id="qa-user" class="adm-input" placeholder="Username / Link khách (VD: @ngocanh)">
        <select id="qa-plan" class="adm-select"></select>
        <button class="adm-btn green" onclick="quickActivate()">✓ Tạo Link Cài</button>
      </div>
      <div id="qa-result" style="display:none;background:var(--bg);border:1px solid var(--green);border-radius:10px;padding:12px;margin-top:10px;font-size:13px"></div>
    </section>

    <section class="adm-card" style="margin-bottom:0">
      <h2>🎟️ 2. Tạo Lô Mã Key Cho Khách &amp; CTV</h2>
      <div class="adm-row">
        <select id="vk-plan" class="adm-select"></select>
        <input id="vk-count" class="adm-input" type="number" value="10" min="1" max="200" style="max-width:95px">
        <button class="adm-btn" onclick="genVouchers()">+ Sinh Mã Key</button>
      </div>
      <textarea id="vk-output" class="adm-textarea" rows="3" readonly placeholder="Danh sách mã Key vừa tạo sẽ hiển thị tại đây..." style="width:100%;font-family:'JetBrains Mono',monospace"></textarea>
    </section>
  </div>

  <section class="adm-card">
    <h2>👥 3. Danh Sách Khách Hàng &amp; Khóa Thiết Bị Chống Share (DRM)</h2>
    <div class="adm-table-wrap">
      <table id="cust-tbl">
        <thead>
          <tr><th>Username</th><th>Gói</th><th>Dịch Vụ</th><th>Lượt Tải</th><th>Thiết Bị / UID Đã Khóa</th><th>IP</th><th>Chặn Share</th><th>Thao Tác</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <section class="adm-card">
    <h2>🌐 4. Cấu Hình Domain, Bảo Mật DRM &amp; File APK</h2>
    <div class="adm-row">
      <input id="st-domain" class="adm-input" placeholder="Domain công khai (VD: uplocket.io.vn — Để trống nếu chạy LAN)">
      <input id="st-admkey" class="adm-input" placeholder="Đổi mật khẩu Admin (Mặc định: admin123)" style="max-width:220px">
      <label style="display:flex;align-items:center;gap:8px;background:var(--bg);padding:9px 14px;border-radius:10px;border:1px solid var(--border);cursor:pointer">
        <input type="checkbox" id="st-block-pub" checked> Khóa link tải chùa (/LocketGold.mobileconfig)
      </label>
      <label style="display:flex;align-items:center;gap:8px;background:var(--bg);padding:9px 14px;border-radius:10px;border:1px solid var(--border);cursor:pointer">
        <input type="checkbox" id="st-strict-drm" checked> Khóa cứng UID chống share lậu
      </label>
    </div>
    <div class="adm-row">
      <input id="st-apk" class="adm-input" placeholder="Link APK Android ngoài">
      <button class="adm-btn" onclick="saveSettings()">💾 Lưu Cấu Hình</button>
    </div>
  </section>
</main>

<script>
let ALL_PLANS = [];
function admHeaders() {
  return {
    'Content-Type': 'application/json',
    'X-Admin-Key': document.getElementById('adm-key').value.trim()
  };
}
function svcTag(svc) {
  if (svc === 'combo') return '<span class="adm-tag" style="background:rgba(245,158,11,0.18);color:#FBBF24">🔥 Combo Locket+Spotify</span>';
  if (svc === 'spotify') return '<span class="adm-tag" style="background:rgba(16,185,129,0.18);color:#34D399">🎧 Spotify</span>';
  if (svc === 'android') return '<span class="adm-tag" style="background:rgba(59,130,246,0.18);color:#60A5FA">🤖 Android APK</span>';
  return '<span class="adm-tag" style="background:rgba(255,176,0,0.18);color:#FFB000">👑 Locket Gold</span>';
}
async function loadAdmin() {
  const r = await fetch('/api/commercial/admin_state', { headers: admHeaders() });
  const d = await r.json();
  if (!d.ok) return alert(d.msg || 'Sai mật khẩu Admin!');
  ALL_PLANS = d.db.plans || [];
  const qaSel = document.getElementById('qa-plan');
  const vkSel = document.getElementById('vk-plan');
  if (ALL_PLANS.length) {
    const curQa = qaSel.value || 'locket_1y';
    const curVk = vkSel.value || 'locket_1y';
    const opts = ALL_PLANS.map(p => `<option value="${p.id}">${p.name} (${p.max_uids} máy)</option>`).join('');
    qaSel.innerHTML = opts;
    vkSel.innerHTML = opts;
    qaSel.value = curQa;
    vkSel.value = curVk;
  }
  const custs = Object.values(d.db.customers || {});
  const vouchers = Object.values(d.db.vouchers || {});
  const totalBlocks = custs.reduce((s, c) => s + Number(c.share_blocks || 0), 0);
  document.getElementById('stats-row').innerHTML = `
    <div class="adm-stat"><div class="adm-stat-label">Khách Hàng Active</div><div class="adm-stat-val">${custs.length}</div></div>
    <div class="adm-stat"><div class="adm-stat-label">Tổng Gói Dịch Vụ</div><div class="adm-stat-val">${ALL_PLANS.length}</div></div>
    <div class="adm-stat"><div class="adm-stat-label">Key Chưa Dùng</div><div class="adm-stat-val">${vouchers.filter(v => !v.used).length}</div></div>
    <div class="adm-stat"><div class="adm-stat-label">Chặn Share Lậu</div><div class="adm-stat-val" style="color:var(--red)">${totalBlocks}</div></div>`;
  const st = d.db.settings || {};
  document.getElementById('st-domain').value = st.public_domain || '';
  document.getElementById('st-admkey').value = st.admin_key || 'admin123';
  document.getElementById('st-block-pub').checked = (st.block_public_profiles !== false);
  document.getElementById('st-strict-drm').checked = (st.strict_anti_share !== false);
  document.getElementById('st-apk').value = st.apk_url || '';

  document.querySelector('#cust-tbl tbody').innerHTML = custs.map(c => `
    <tr>
      <td><b>@${c.username}</b></td>
      <td>${c.plan_name}</td>
      <td>${svcTag(c.service)}</td>
      <td><span class="adm-tag" style="background:${c.dl_count >= c.max_downloads ? 'rgba(239,68,68,0.2)' : 'rgba(16,185,129,0.2)'};color:${c.dl_count >= c.max_downloads ? '#F87171' : '#34D399'}">${c.dl_count}/${c.max_downloads} lượt</span></td>
      <td><code>${(c.bound_uids || []).join(', ') || 'Tự khóa khi mở app'}</code> (${(c.bound_uids || []).length}/${c.max_uids || 1} máy)</td>
      <td><code>${(c.bound_ips || []).join(', ') || '-'}</code></td>
      <td style="color:${c.share_blocks > 0 ? '#F87171' : 'var(--muted)'};font-weight:700">${c.share_blocks || 0} lần</td>
      <td style="display:flex;gap:6px;flex-wrap:wrap">
        <button class="adm-btn ghost" style="padding:6px 10px;font-size:12px" onclick="resetCustomerDl('${c.username}')">🔄 Cấp Lại Link</button>
        <button class="adm-btn ${c.status === 'ACTIVE' ? 'red' : 'green'}" style="padding:6px 10px;font-size:12px" onclick="toggleCustStatus('${c.username}')">${c.status === 'ACTIVE' ? 'Khóa' : 'Mở'}</button>
      </td>
    </tr>`).join('') || '<tr><td colspan="8" style="color:var(--muted)">Chưa có khách hàng nào.</td></tr>';
}
async function quickActivate() {
  const username = document.getElementById('qa-user').value.trim();
  const plan_id = document.getElementById('qa-plan').value;
  if (!username) return alert('Nhập Username khách hàng!');
  const r = await fetch('/api/commercial/admin_action', { method: 'POST', headers: admHeaders(), body: JSON.stringify({ action: 'quick_activate', username, plan_id }) });
  const d = await r.json();
  if (!d.ok) return alert(d.msg);
  const c = d.customer;
  const ext = (c.service === 'android' || String(c.plan_id).startsWith('android')) ? '.apk' : '.mobileconfig';
  const dom = (document.getElementById('st-domain').value.trim()) || window.location.host;
  const fullUrl = `${window.location.protocol}//${dom}/dl/${c.dl_token}${ext}`;
  const box = document.getElementById('qa-result');
  box.style.display = 'block';
  box.innerHTML = `<div style="color:var(--green);font-weight:700;margin-bottom:6px">✓ Đã kích hoạt cho @${c.username} — ${c.plan_name} (${c.max_uids} máy / ${c.max_downloads} lượt tải)</div>
    <input class="adm-input" value="${fullUrl}" readonly onclick="this.select()" style="width:100%;font-family:'JetBrains Mono',monospace">`;
  loadAdmin();
}
async function genVouchers() {
  const plan_id = document.getElementById('vk-plan').value;
  const count = document.getElementById('vk-count').value;
  const r = await fetch('/api/commercial/admin_action', { method: 'POST', headers: admHeaders(), body: JSON.stringify({ action: 'gen_vouchers', plan_id, count }) });
  const d = await r.json();
  if (!d.ok) return alert(d.msg);
  document.getElementById('vk-output').value = d.vouchers.map(v => v.code).join('\\n');
  loadAdmin();
}
async function resetCustomerDl(username) {
  const r = await fetch('/api/commercial/admin_action', { method: 'POST', headers: admHeaders(), body: JSON.stringify({ action: 'reset_dl', username }) });
  const d = await r.json();
  if (d.ok) {
    const c = d.customer;
    const ext = (c.service === 'android' || String(c.plan_id).startsWith('android')) ? '.apk' : '.mobileconfig';
    const dom = (document.getElementById('st-domain').value.trim()) || window.location.host;
    const fullUrl = `${window.location.protocol}//${dom}/dl/${c.dl_token}${ext}`;
    prompt('Đã cấp lại lượt tải mới & xóa khóa thiết bị cũ cho @' + username + '. Copy link mới gửi khách:', fullUrl);
    loadAdmin();
  }
}
async function toggleCustStatus(username) {
  const r = await fetch('/api/commercial/admin_action', { method: 'POST', headers: admHeaders(), body: JSON.stringify({ action: 'toggle_status', username }) });
  const d = await r.json();
  if (d.ok) loadAdmin();
}
async function saveSettings() {
  const public_domain = document.getElementById('st-domain').value.trim();
  const admin_key = document.getElementById('st-admkey').value.trim() || 'admin123';
  const block_public_profiles = document.getElementById('st-block-pub').checked;
  const strict_anti_share = document.getElementById('st-strict-drm').checked;
  const apk_url = document.getElementById('st-apk').value.trim();
  const r = await fetch('/api/commercial/admin_action', { method: 'POST', headers: admHeaders(), body: JSON.stringify({ action: 'save_settings', public_domain, admin_key, block_public_profiles, strict_anti_share, apk_url }) });
  const d = await r.json();
  if (d.ok) {
    document.getElementById('adm-key').value = admin_key;
    alert('✓ Đã lưu cấu hình Server & Bảo mật DRM!');
    loadAdmin();
  }
}
loadAdmin();
</script>
</body>
</html>"""
    return html.encode("utf-8")
