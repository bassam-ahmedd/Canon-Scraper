const MIN_DIFF = 1; // SAR
const rows = $input.all().map(i => i.json);
const today = $now.setZone('Asia/Riyadh').toFormat('yyyy-MM-dd');
const fresh = rows.filter(r => String(r['Last Updated'] || '').startsWith(today));
if (!fresh.length) throw new Error('Canon sheet has no data for ' + today + ' - check the GitHub Actions run');

const num = v => { const n = parseFloat(String(v ?? '').replace(/,/g, '')); return isNaN(n) ? null : n; };
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const link = (url, text) => String(url).startsWith('http') ? `<a href="${esc(url)}">${esc(text)}</a>` : esc(text);

const theyHigher = [], weHigher = [];
for (const r of fresh) {
  const ours = num(r['Our Price (SAR)']);
  if (ours === null || r['Our Stock'] !== 'In stock') continue;
  const comps = ['Jarir', 'AbdulWahed']
    .map(s => ({ store: s, price: num(r[s + ' Price']), stock: r[s + ' Stock'], compUrl: r[s + ' Link'] }))
    .filter(c => c.price !== null && c.stock === 'In stock');
  const base = { name: r['Product Name'], url: r['Our Link'], ours };
  for (const c of comps) if (c.price - ours >= MIN_DIFF) theyHigher.push({ ...base, ...c, diff: c.price - ours });
  const low = [...comps].sort((a, b) => a.price - b.price)[0];
  if (low && ours - low.price >= MIN_DIFF) weHigher.push({ ...base, ...low, diff: ours - low.price });
}

const td = 'style="border:1px solid #ddd;padding:6px 10px;text-align:left"';
function table(title, list) {
  if (!list.length) return `<h3>${title} (0)</h3><p>None today.</p>`;
  list.sort((a, b) => b.diff - a.diff);
  const head = ['Product', 'Our price', 'Store', 'Their price', 'Difference', 'Link'].map(h => `<th ${td}>${h}</th>`).join('');
  const body = list.map(x => '<tr>' + [link(x.url, x.name), x.ours.toFixed(2), esc(x.store), x.price.toFixed(2), x.diff.toFixed(2), link(x.compUrl, 'View')]
    .map(v => `<td ${td}>${v}</td>`).join('') + '</tr>').join('');
  return `<h3>${title} (${list.length})</h3><table style="border-collapse:collapse;font-size:13px"><tr>${head}</tr>${body}</table>`;
}

return [{ json: {
  hasResults: theyHigher.length + weHigher.length > 0,
  subject: `Canon KSA Price Alert - ${today}`,
  html: `<div style="font-family:Arial,sans-serif"><p>Prices in SAR. In-stock items only.</p>`
    + table('Competitor price higher than ours', theyHigher)
    + table('Our price higher than cheapest competitor', weHigher) + '</div>'
} }];
