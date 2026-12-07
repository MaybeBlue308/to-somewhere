const META = JSON.parse(document.getElementById('source-meta').textContent);
const DATA = JSON.parse(document.getElementById('source-payload').textContent);
const REL = JSON.parse(document.getElementById('source-relations').textContent);
const $ = id => document.getElementById(id);
const defs = new Map(META.flatMap(doc => doc.codes.map(code => [code.id, {doc, code}])));
const pdfUrls = {};
let active = null, currentPage = 1, mode = 'image', imageObserver = null, pageObserver = null;

function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
function normalize(s) { return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g,'d').toLowerCase().replace(/\s+/g,' ').trim(); }
function pdfUrl(doc) {
  if (!pdfUrls[doc.id]) {
    const bin = atob(DATA[doc.id].pdf), bytes = new Uint8Array(bin.length);
    for (let i=0; i<bin.length; i++) bytes[i] = bin.charCodeAt(i);
    pdfUrls[doc.id] = URL.createObjectURL(new Blob([bytes], {type:'application/pdf'}));
  }
  return pdfUrls[doc.id];
}
function closeSide() { $('sidebar').classList.remove('open'); $('sidebarOverlay').classList.remove('open'); }
const NAV_ORDER = {spec: ['UR', 'SR', 'AD', 'DD'], test: ['AT', 'ST', 'IT', 'UT']};
function orderedDocs(group) {
  const order = NAV_ORDER[group];
  const rank = doc => { const index = order.indexOf(doc.symbol); return index < 0 ? order.length : index; };
  return META.filter(doc => doc.group === group).sort((a, b) => rank(a) - rank(b));
}
function sidebar() {
  $('navLinks').innerHTML = '<button class="nav-link" data-home="1"><span class="nav-prefix">⌂</span><span class="nav-doc-title">Tổng quan</span></button>' +
    ['spec','test'].map(group => { const docs = orderedDocs(group); return '<div class="nav-section"><div class="nav-heading">'+group.toUpperCase()+'<span class="count">'+docs.length+'</span></div>'+docs.map(d=>'<button class="nav-link" data-doc="'+d.id+'"><span class="nav-prefix">'+escapeHtml(d.symbol)+'</span><span><span class="nav-doc-title">'+escapeHtml(d.short)+'</span><span class="nav-caption">'+d.pages+' trang</span></span></button>').join('')+'</div>'; }).join('');
  $('navLinks').addEventListener('click', e => { const btn=e.target.closest('button'); if (!btn) return; if (btn.dataset.home) showHome(); if (btn.dataset.doc) showDoc(btn.dataset.doc); closeSide(); });
}
function markSidebar() { document.querySelectorAll('#navLinks .nav-link').forEach(b=>b.classList.toggle('active', active ? b.dataset.doc===active.id : !!b.dataset.home)); }
function buildOverview() {
  $('docTotal').textContent=META.length;
  $('pageTotal').textContent=META.reduce((n,d)=>n+d.pages,0);
  $('codeTotal').textContent=defs.size;
  $('relationTotal').textContent=REL.length;
  for (const group of ['test','spec']) {
    const docs=META.filter(d=>d.group===group);
    $(group+'Count').textContent=docs.length+' tài liệu';
    $(group+'Cards').innerHTML=docs.map(d=>'<button class="doc-card" data-doc="'+d.id+'"><span><b>'+escapeHtml(d.short)+'</b><small>'+escapeHtml(d.filename)+' · '+d.pages+' trang · '+d.codes.length+' ID</small></span><span class="doc-arrow">›</span></button>').join('');
  }
  $('overview').addEventListener('click', e=>{ const b=e.target.closest('[data-doc]'); if (b && !b.dataset.code) showDoc(b.dataset.doc); });
  renderTrace();
}
function showHome() {
  active=null; $('overview').classList.remove('hide'); $('docview').classList.add('hide');
  $('crumb').innerHTML='<strong>Tổng quan</strong>'; markSidebar(); closeSide();
  history.replaceState(null,'','#home'); window.scrollTo(0,0);
}
function relationButton(id, relation) {
  const target=defs.get(id);
  if (!target) return '<span class="trace-status">'+escapeHtml(id)+' (chưa tìm thấy)</span>';
  return '<button data-code="'+escapeHtml(id)+'" title="'+escapeHtml(relation)+' · '+escapeHtml(target.doc.short)+' trang '+target.code.page+'">'+escapeHtml(id)+'</button>';
}
function renderTrace() {
  const query=normalize($('traceFilter').value), group=$('traceGroup').value;
  const rows=[...defs.values()].filter(({doc,code})=>(group==='all'||doc.group===group)&&normalize(code.id+' '+code.title+' '+doc.short).includes(query));
  $('traceCount').textContent=rows.length+' ID';
  $('traceRows').innerHTML=rows.map(({doc,code})=>{
    const outgoing=REL.filter(r=>r.source===code.id), incoming=REL.filter(r=>r.target===code.id);
    return '<tr><td data-label="ID nguồn"><div class="trace-cell-content"><button data-code="'+escapeHtml(code.id)+'">'+escapeHtml(code.id)+'</button><br>'+escapeHtml(code.title)+'</div></td><td data-label="Tài liệu / trang"><div class="trace-cell-content">'+escapeHtml(doc.short)+' · '+code.page+'</div></td><td data-label="Liên kết đến"><div class="trace-cell-content">'+(outgoing.map(r=>relationButton(r.target,r.kind)).join('')||'—')+'</div></td><td data-label="Được tham chiếu bởi"><div class="trace-cell-content">'+(incoming.map(r=>relationButton(r.source,r.kind)).join('')||'—')+'</div></td></tr>';
  }).join('') || '<tr><td colspan="4">Không có ID phù hợp.</td></tr>';
}
function showCodeTrace(id) {
  const node=defs.get(id), panel=$('traceLinks');
  if (!node) { panel.classList.add('hide'); return; }
  const outgoing=REL.filter(r=>r.source===id), incoming=REL.filter(r=>r.target===id);
  panel.classList.remove('hide');
  panel.innerHTML='<b>'+escapeHtml(id)+' · '+escapeHtml(node.code.title)+'</b><p>Liên kết đến: '+(outgoing.map(r=>relationButton(r.target,r.kind)).join('')||'—')+'</p><p>Được tham chiếu bởi: '+(incoming.map(r=>relationButton(r.source,r.kind)).join('')||'—')+'</p>';
  if (window.renderHierarchyContext) window.renderHierarchyContext(id,panel);
}
function openCode(id) {
  const node=defs.get(id); if (!node) return;
  showDoc(node.doc.id,node.code.page);
  showCodeTrace(id);
  setTimeout(()=>jumpPage(node.code.page),80);
}
function updateMetadata(doc) {
  $('crumb').innerHTML='<span>'+doc.group.toUpperCase()+'</span> &nbsp;/&nbsp; <strong>'+escapeHtml(doc.short)+'</strong>';
  $('docGroup').textContent=doc.group.toUpperCase()+' / '+doc.symbol;
  $('docTitle').textContent=doc.title;
  $('docSubtitle').textContent=doc.filename;
  $('docMeta').innerHTML='<span>'+escapeHtml(doc.source)+'</span><span>'+doc.pages+' trang</span><span>'+doc.codes.length+' ID</span>';
  $('pageCounterTotal').textContent=doc.pages;
  $('pageSelect').innerHTML=Array.from({length:doc.pages},(_,i)=>'<option value="'+(i+1)+'">Trang '+(i+1)+'</option>').join('');
  $('tocLinks').innerHTML=doc.toc.map(entry=>'<button class="toc-link" data-page="'+entry[1]+'"><span>'+escapeHtml(entry[0])+'</span><span class="pno">'+entry[1]+'</span></button>').join('') || '<span style="font-size:11px;color:#8da0b7">Không thấy mục lục trong PDF</span>';
  $('codeLinks').innerHTML=doc.codes.map(c=>'<button class="code-link" data-code="'+escapeHtml(c.id)+'">'+escapeHtml(c.id)+'</button>').join('') || '<span style="font-size:11px;color:#8da0b7">Không thấy ID định nghĩa</span>';
  $('traceLinks').classList.add('hide');
}
function showDoc(id,page=1) {
  const doc=META.find(d=>d.id===id); if (!doc) return;
  active=doc; currentPage=Math.min(Math.max(1,Number(page)||1),doc.pages);
  $('overview').classList.add('hide'); $('docview').classList.remove('hide');
  updateMetadata(doc); markSidebar(); selectMode('image',false);
  history.replaceState(null,'','#'+doc.id+'-p'+currentPage); window.scrollTo(0,0);
}
function selectMode(next,keepPage=true) {
  if (!active) return;
  mode=next; document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('selected',b.dataset.mode===mode));
  $('pagesView').classList.toggle('hide',mode!=='image');
  $('textView').classList.toggle('hide',mode!=='text');
  $('nativeView').classList.toggle('hide',mode!=='pdf');
  if (imageObserver) imageObserver.disconnect(); if (pageObserver) pageObserver.disconnect();
  if (mode==='image') renderImages();
  if (mode==='text') renderText();
  if (mode==='pdf') $('pdfFrame').src=pdfUrl(active)+'#page='+currentPage+'&toolbar=1&navpanes=0';
  $('pageSelect').value=currentPage;
  if (keepPage && mode!=='pdf') setTimeout(()=>jumpPage(currentPage),50);
}
function renderImages() {
  const root=$('pagesView'), images=DATA[active.id].images;
  root.innerHTML=images.map((_,i)=>'<div class="paper-wrap" data-page="'+(i+1)+'" id="paper-'+(i+1)+'"><div class="page-label"><span>TRANG '+(i+1)+' / '+active.pages+'</span><span>'+escapeHtml(active.short)+'</span></div><div class="paper"><div class="loading">Đang tải trang '+(i+1)+'…</div><img alt="'+escapeHtml(active.short)+' trang '+(i+1)+'" loading="lazy" data-page="'+i+'"></div></div>').join('');
  imageObserver=new IntersectionObserver(entries=>{ for (const e of entries) { if (!e.isIntersecting) continue; const img=e.target, i=+img.dataset.page; img.src='data:image/jpeg;base64,'+images[i]; img.onload=()=>img.parentElement.querySelector('.loading')?.remove(); imageObserver.unobserve(img); } },{rootMargin:'650px 0px'});
  root.querySelectorAll('img[data-page]').forEach(img=>imageObserver.observe(img));
  pageObserver=new IntersectionObserver(entries=>{ const visible=entries.filter(x=>x.isIntersecting).sort((a,b)=>b.intersectionRatio-a.intersectionRatio); if (visible.length && mode==='image') { currentPage=+visible[0].target.dataset.page; $('pageSelect').value=currentPage; } },{rootMargin:'-120px 0px -52% 0px',threshold:[0,.1,.4]});
  root.querySelectorAll('.paper-wrap').forEach(el=>pageObserver.observe(el));
}
function renderText() {
  $('textView').innerHTML=DATA[active.id].texts.map((text,i)=>'<section class="textpage" id="textpage-'+(i+1)+'"><div class="page-label">TRANG '+(i+1)+' / '+active.pages+'</div><pre>'+escapeHtml(text)+'</pre></section>').join('');
}
function jumpPage(page) {
  if (!active) return; page=Number(page); if (page<1||page>active.pages) return;
  currentPage=page; $('pageSelect').value=page;
  history.replaceState(null,'','#'+active.id+'-p'+page);
  if (mode==='pdf') { $('pdfFrame').src=pdfUrl(active)+'#page='+page+'&toolbar=1&navpanes=0'; return; }
  const el=$(mode==='text'?'textpage-'+page:'paper-'+page);
  if (el) window.scrollTo({top:el.getBoundingClientRect().top+window.scrollY-(window.innerWidth<881?134:169),behavior:'smooth'});
}
function searchDocs(query) {
  query=query.trim(); if (query.length<2) { $('searchResults').classList.remove('open'); return; }
  const q=normalize(query), hits=[];
  for (const doc of META) for (let i=0;i<doc.pages;i++) {
    const flat=DATA[doc.id].texts[i].replace(/\s+/g,' ').trim();
    if (normalize(flat).includes(q) || normalize(doc.short+' '+doc.filename).includes(q)) hits.push({doc,page:i+1,text:flat.slice(0,130)});
  }
  $('searchResults').classList.add('open');
  $('searchResults').innerHTML=hits.length?'<div class="search-empty">'+hits.length+' trang phù hợp</div>'+hits.slice(0,55).map(h=>'<button class="search-hit" data-doc="'+h.doc.id+'" data-page="'+h.page+'"><strong>'+escapeHtml(h.doc.short)+' · Trang '+h.page+'</strong><small>'+h.doc.group.toUpperCase()+'</small><span>'+escapeHtml(h.text)+'…</span></button>').join(''):'<div class="search-empty">Không tìm thấy nội dung phù hợp.</div>';
}
function init() {
  sidebar(); buildOverview();
  $('traceFilter').addEventListener('input',renderTrace); $('traceGroup').addEventListener('change',renderTrace);
  document.addEventListener('click',e=>{ const b=e.target.closest('[data-code]'); if (b) { e.preventDefault(); openCode(b.dataset.code); } });
  $('tocLinks').addEventListener('click',e=>{ const b=e.target.closest('[data-page]'); if (b) jumpPage(b.dataset.page); });
  $('pageSelect').addEventListener('change',e=>jumpPage(e.target.value));
  document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>selectMode(b.dataset.mode)));
  $('downloadBtn').addEventListener('click',()=>{ if (!active) return; const a=document.createElement('a'); a.href=pdfUrl(active); a.download=active.filename; document.body.appendChild(a); a.click(); a.remove(); });
  $('printBtn').addEventListener('click',()=>window.print()); $('homeLink').addEventListener('click',showHome);
  $('searchInput').addEventListener('input',e=>searchDocs(e.target.value));
  $('searchResults').addEventListener('click',e=>{ const b=e.target.closest('[data-doc]'); if (!b) return; showDoc(b.dataset.doc,+b.dataset.page); $('searchInput').value=''; $('searchResults').classList.remove('open'); setTimeout(()=>jumpPage(+b.dataset.page),100); });
  document.addEventListener('click',e=>{ if (!e.target.closest('.searchbox')) $('searchResults').classList.remove('open'); });
  document.addEventListener('keydown',e=>{ if ((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k') { e.preventDefault(); $('searchInput').focus(); $('searchInput').select(); } if (e.key==='Escape') { $('searchResults').classList.remove('open'); closeSide(); } });
  $('menuToggle').addEventListener('click',()=>{ $('sidebar').classList.toggle('open'); $('sidebarOverlay').classList.toggle('open'); }); $('sidebarOverlay').addEventListener('click',closeSide);
  const hash=location.hash.match(/^#(doc-[a-f0-9]+)-p(\d+)$/);
  const treeHash=location.hash.match(/^#tree-([A-Z0-9_]+)$/);
  if (treeHash) window.initialTreeRoot=treeHash[1];
  if (hash && META.some(d=>d.id===hash[1])) { showDoc(hash[1],+hash[2]); setTimeout(()=>jumpPage(+hash[2]),100); } else showHome();
}
init();
