/* The PDF relations point from a child to its parent. This view reverses them
   to show the requirement breakdown from UR down to DD. */
(() => {
  const down = {
    UR: {child: 'SR', kind: 'derives'},
    SR: {child: 'AD', kind: 'satisfies'},
    AD: {child: 'DD', kind: 'refines'},
  };
  const testStage = {UR: 'AT', SR: 'ST', AD: 'IT', DD: 'UT'};
  const name = {
    UR: 'User Requirement', SR: 'System Requirement', AD: 'Software Spec',
    DD: 'Software Detail Design', AT: 'Acceptance Test', ST: 'System Test',
    IT: 'Integration Test', UT: 'Unit Test',
  };
  const up = {
    SR: ['UR', 'derives'], AD: ['SR', 'satisfies'], DD: ['AD', 'refines'],
    AT: ['UR', 'verifies'], ST: ['SR', 'verifies'],
    IT: ['AD', 'verifies'], UT: ['DD', 'verifies'],
  };

  function stageOf(id) {
    const publicMatch = id.match(/^UBOOT-(UR|SR|SWS|SDD|AT|ST|IT|UT)(?:-|_)/);
    if (publicMatch) return ({SWS: 'AD', SDD: 'DD'}[publicMatch[1]] || publicMatch[1]);
    return id.match(/^(UR|SR|AD|DD|AT|ST|IT|UT)(?:-|_)/)?.[1] || defs.get(id)?.doc.symbol || '';
  }
  function sourcesFor(parent, kind, expectedStage) {
    return [...new Set(REL.filter(r =>
      r.target === parent && r.kind === kind && defs.has(r.source) &&
      stageOf(r.source) === expectedStage
    ).map(r => r.source))].sort();
  }
  function childrenFor(id) {
    const rule = down[stageOf(id)];
    return rule ? sourcesFor(id, rule.kind, rule.child) : [];
  }
  function testsFor(id) {
    const test = testStage[stageOf(id)];
    return test ? sourcesFor(id, 'verifies', test) : [];
  }
  function parentsFor(id) {
    const rule = up[stageOf(id)];
    return rule ? [...new Set(REL.filter(r =>
      r.source === id && r.kind === rule[1] && defs.has(r.target) &&
      stageOf(r.target) === rule[0]
    ).map(r => r.target))].sort() : [];
  }
  function rootsFor(id, seen = new Set()) {
    if (seen.has(id)) return [];
    if (stageOf(id) === 'UR') return [id];
    seen.add(id);
    return [...new Set(parentsFor(id).flatMap(parent => rootsFor(parent, new Set(seen))))].sort();
  }
  function codeButton(id) {
    return '<button type="button" data-code="' + escapeHtml(id) + '">' + escapeHtml(id) + '</button>';
  }
  function coverageBadge(label, linked, total) {
    return '<span' + (linked < total ? ' class="gap"' : '') + '>' +
      escapeHtml(label) + ': ' + linked + '/' + total + '</span>';
  }
  function renderNode(id, ancestors = []) {
    const item = defs.get(id), stage = stageOf(id);
    if (!item || ancestors.includes(id)) {
      return '<div class="v-empty">ID thiếu hoặc liên kết vòng: ' + escapeHtml(id) + '</div>';
    }
    const next = down[stage]?.child, children = childrenFor(id), tests = testsFor(id);
    const test = testStage[stage];
    const childCount = next ? children.length + ' ' + next : 'Cấp thiết kế cuối';
    const summary = '<summary class="v-node-summary"><button class="v-id" type="button" data-code="' +
      escapeHtml(id) + '">' + escapeHtml(id) + '</button> <strong>' +
      escapeHtml(item.code.title) + '</strong> <small>' + childCount + ' · ' +
      tests.length + ' ' + test + '</small></summary>';
    const testBox = '<div class="v-tests"><b>' + escapeHtml(name[test]) +
      ':</b> ' + (tests.map(codeButton).join('') ||
      '<span class="v-empty">Chưa thấy liên kết ' + escapeHtml(test) +
      ' trong PDF đầu vào</span>') + '</div>';
    const descendants = next ? '<div class="v-children">' +
      (children.map(child => renderNode(child, [...ancestors, id])).join('') ||
      '<div class="v-empty">Chưa thấy ' + escapeHtml(name[next]) +
      ' phân rã từ ' + escapeHtml(id) + '</div>') + '</div>' : '';
    return '<details class="v-node" data-level="' + escapeHtml(stage) + '"' +
      (stage === 'UR' ? ' open' : '') + '>' + summary + '<div class="v-body"><div class="v-source">' +
      escapeHtml(item.doc.short) + ' · trang ' + item.code.page + '</div>' +
      testBox + descendants + '</div></details>';
  }
  function renderTree() {
    const root = $('vRootSelect').value;
    if (!root || !defs.has(root)) {
      $('vTree').innerHTML = '<div class="v-empty">Không tìm thấy User Requirement trong PDF đầu vào.</div>';
      $('vSummary').innerHTML = '';
      return;
    }
    const family = new Set(), tests = new Set();
    function visit(id) {
      if (family.has(id)) return;
      family.add(id);
      testsFor(id).forEach(test => tests.add(test));
      childrenFor(id).forEach(visit);
    }
    visit(root);
    $('vSummary').innerHTML = ['SR', 'AD', 'DD'].map(stage =>
      '<span>' + stage + ': ' + [...family].filter(id => stageOf(id) === stage).length + '</span>'
    ).join('') + '<span' + (tests.size ? '' : ' class="gap"') +
      '>Test liên quan: ' + tests.size + '</span>';
    $('vTree').innerHTML = renderNode(root);
  }
  function openRoot(root) {
    if (!defs.has(root) || stageOf(root) !== 'UR') return;
    showHome();
    $('vRootSelect').value = root;
    renderTree();
    history.replaceState(null, '', '#tree-' + root);
    $('vSection').scrollIntoView({behavior: 'smooth'});
  }
  function initTree() {
    const roots = [...defs.keys()].filter(id => stageOf(id) === 'UR').sort();
    $('vRootSelect').innerHTML = roots.map(id =>
      '<option value="' + escapeHtml(id) + '">' + escapeHtml(id) + ' — ' +
      escapeHtml(defs.get(id).code.title) + '</option>'
    ).join('');
    const badges = [];
    for (const [stage, label] of [['UR', 'UR → SR'], ['SR', 'SR → AD'], ['AD', 'AD → DD']]) {
      const ids = [...defs.keys()].filter(id => stageOf(id) === stage);
      badges.push(coverageBadge(label, ids.filter(id => childrenFor(id).length).length, ids.length));
    }
    for (const [stage, label] of [['UR', 'UR ↔ AT'], ['SR', 'SR ↔ ST'], ['AD', 'AD ↔ IT'], ['DD', 'DD ↔ UT']]) {
      const ids = [...defs.keys()].filter(id => stageOf(id) === stage);
      badges.push(coverageBadge(label, ids.filter(id => testsFor(id).length).length, ids.length));
    }
    $('vCoverage').innerHTML = badges.join('');
    $('vRootSelect').addEventListener('change', () => {
      renderTree();
      history.replaceState(null, '', '#tree-' + $('vRootSelect').value);
    });
    $('vExpandBtn').addEventListener('click', () =>
      $('vTree').querySelectorAll('details.v-node').forEach(node => { node.open = true; }));
    $('vCollapseBtn').addEventListener('click', () =>
      $('vTree').querySelectorAll('details.v-node').forEach(node => {
        node.open = node.dataset.level === 'UR';
      }));
    document.addEventListener('click', event => {
      const button = event.target.closest('[data-tree-root]');
      if (button) { event.preventDefault(); openRoot(button.dataset.treeRoot); }
    });
    if (window.initialTreeRoot && roots.includes(window.initialTreeRoot)) {
      $('vRootSelect').value = window.initialTreeRoot;
      renderTree();
      history.replaceState(null, '', '#tree-' + window.initialTreeRoot);
    } else renderTree();
  }

  window.renderHierarchyContext = (id, panel) => {
    const stage = stageOf(id), parents = parentsFor(id), children = childrenFor(id);
    const tests = testsFor(id), roots = rootsFor(id);
    const raw = panel.innerHTML;
    const parentLabel = stage === 'UR' ? 'Nhu cầu cấp gốc' : 'Mục cấp trên';
    const links = roots.map(root => '<button type="button" data-tree-root="' +
      escapeHtml(root) + '">Xem cây ' + escapeHtml(root) + '</button>').join('');
    panel.innerHTML = '<div class="v-context"><b>' + escapeHtml(id) + ' · ' +
      escapeHtml(defs.get(id).code.title) + '</b><p>' + parentLabel + ': ' +
      (parents.map(codeButton).join('') || '—') + '</p><p>Phân rã trực tiếp: ' +
      (children.map(codeButton).join('') || '—') + '</p><p>Test đối ứng: ' +
      (tests.map(codeButton).join('') || '—') + '</p>' +
      (links ? '<p>' + links + '</p>' : '') + '</div><details><summary>Tham chiếu PDF gốc</summary>' +
      raw + '</details>';
  };
  initTree();
})();
