/*
 * ui-output.js - saída do laudo (copiar / gerar) e busca no laudo.
 * Parte do UFMain (ver js/ui.js). Strict ES5, sem dependências, sem módulos.
 */
UFUI.part('ui-output', function (UI, R) {
  'use strict';
  var $, on, esc, hasCls, addCls, rmCls, closest, qsa, trim, foldKeep, stripAccents, toast, S, editor, modal,
      closeModal, getModel, textLines, lineText, keepInView, removeLines, restoreRemoval, critState, checkFields, printNow,
      afterChange, gotoLine, focusField, closePopup, isBlankLine, editorLines, saveSettings;   /* de outros arquivos ui-*.js (ligados abaixo) */
  UI.normalize = normalize; UI.reportText = reportText; UI.copyPlain = copyPlain; UI.output = output;
  UI.critGroups = critGroups; UI.removeGroup = removeGroup; UI.clearRepMarks = clearRepMarks;
  UI.repSearch = repSearch; UI.repStep = repStep;   /* usadas por outros arquivos */

  /* ================= output (copy / generate) ================= */
  function normalize(text) {
    var st = S.settings;
    if (st.normPunct) {
      text = text.replace(/[\u201c\u201d\u201e\u00ab\u00bb]/g, '"').replace(/[\u2018\u2019\u201a]/g, "'")
                 .replace(/[\u2013\u2014\u2212]/g, '-').replace(/\u2022/g, '-').replace(/\u2026/g, '...');
    }
    if (st.normSymbols) {
      text = text.replace(/\u00b3/g, '3').replace(/\u00b2/g, '2').replace(/\u2265/g, '>=').replace(/\u2264/g, '<=')
                 .replace(/\u00b1/g, '+/-').replace(/\u00d7/g, 'x').replace(/\u00b5/g, 'u');
    }
    if (st.ascii) { text = stripAccents(text).replace(/[^\x09\x0a\x0d\x20-\x7e]/g, '?'); }
    return text;
  }
  function reportText() {
    clearRepMarks();
    var lines = textLines(editor, '___');
    while (lines.length && trim(lines[lines.length - 1]) === '') { lines.pop(); }
    var i;
    for (i = 0; i < lines.length; i++) { lines[i] = normalize(lines[i]); }
    if (S.settings.eol === 'single') {
      var o = []; for (i = 0; i < lines.length; i++) { if (trim(lines[i])) { o.push(trim(lines[i])); } }
      return o.join(' ');
    }
    return lines.join(S.settings.eol === 'lf' ? '\n' : '\r\n');
  }
  function copyPlain(text, done) {
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.left = '-9999px';
      document.body.appendChild(ta); ta.select();
      var ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      done(ok);
    }
    if (window.clipboardData && window.clipboardData.setData) { done(!!window.clipboardData.setData('Text', text)); return; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try { navigator.clipboard.writeText(text).then(function () { done(true); }, fallback); return; } catch (e) {}
    }
    fallback();
  }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function fileName() {
    var m = getModel(S.activeModelId), d = new Date();
    var base = m ? m.name : (S.activeExam || 'laudo');
    base = base.replace(/[\\\/:*?"<>|]+/g, '-').replace(/\s+/g, ' ');
    return base + '_' + pad(d.getDate()) + '-' + pad(d.getMonth() + 1) + '-' + d.getFullYear() + '_' + pad(d.getHours()) + 'h' + pad(d.getMinutes()) + '.txt';
  }
  function txtBlob(text) { return new Blob(['\ufeff' + text], { type: 'text/plain;charset=utf-8' }); }
  /* download normal (pasta padrão do navegador), com o nome escolhido */
  function downloadTxt(text, name) {
    var blob = txtBlob(text);
    if (window.navigator.msSaveOrOpenBlob) { window.navigator.msSaveOrOpenBlob(blob, name); }
    else {
      var a = document.createElement('a'), url = URL.createObjectURL(blob);
      a.href = url; a.download = name; document.body.appendChild(a); a.click();
      setTimeout(function () { document.body.removeChild(a); URL.revokeObjectURL(url); }, 500);
    }
    toast('Arquivo gerado: ' + name);
  }
  function cleanName(n) {
    n = trim(String(n || '')).replace(/[\\\/:*?"<>|]+/g, '-');
    if (!n) { return ''; }
    if (!/\.txt$/i.test(n)) { n += '.txt'; }
    return n;
  }
  function isAbort(e) { return !!e && (e.name === 'AbortError' || e.code === 20); }
  /* t31u: pasta para salvar o laudo (Configurações). O handle da pasta fica no IndexedDB do app (chave 'saveDir',
     separada da pasta de dados 'dir'); o nome da pasta e a opção "salvar direto" ficam nas configurações. */
  var SD = { h: null, loaded: false };
  function sdIdb(fn) {
    var r;
    try { r = window.indexedDB.open('ultra-formulario', 1); } catch (e) { fn(null); return; }
    r.onupgradeneeded = function () { try { r.result.createObjectStore('kv'); } catch (e) {} };
    r.onsuccess = function () { fn(r.result); };
    r.onerror = function () { fn(null); };
  }
  function sdPut(v, cb) {
    sdIdb(function (db) {
      if (!db) { if (cb) { cb(); } return; }
      var t;
      try {
        t = db.transaction('kv', 'readwrite');
        if (v === null) { t.objectStore('kv')['delete']('saveDir'); } else { t.objectStore('kv').put(v, 'saveDir'); }
      } catch (e) { try { db.close(); } catch (x) {} if (cb) { cb(); } return; }
      t.oncomplete = t.onerror = function () { db.close(); if (cb) { cb(); } };
    });
  }
  function sdGet(cb) {
    sdIdb(function (db) {
      if (!db) { cb(null); return; }
      var g;
      try { g = db.transaction('kv', 'readonly').objectStore('kv').get('saveDir'); } catch (e) { cb(null); return; }
      g.onsuccess = function () { db.close(); cb(g.result || null); };
      g.onerror = function () { db.close(); cb(null); };
    });
  }
  function sdLoad(cb) {
    if (SD.loaded) { cb(SD.h); return; }
    sdGet(function (h) { SD.h = h; SD.loaded = true; cb(h); });
  }
  R(function () { sdLoad(function () {}); });
  function sdAvailable() { try { return typeof window.showDirectoryPicker === 'function' && !!window.indexedDB; } catch (e) { return false; } }
  function sdName() { return (SD.h && SD.h.name) || S.settings.saveFolderName || ''; }
  function sdPerm(h, ask) {   /* permissão de gravar; ask = pedir (precisa de clique do usuário) */
    var o = { mode: 'readwrite' }, q;
    if (!h) { return Promise.resolve('denied'); }
    try { q = h.queryPermission ? h.queryPermission(o) : Promise.resolve('granted'); } catch (e) { q = Promise.resolve('granted'); }
    return q.then(function (p) {
      if (p === 'granted' || !ask || !h.requestPermission) { return p; }
      return h.requestPermission(o);
    }, function () { return 'denied'; });
  }
  function sdChoose(cb) {
    var pr;
    try { pr = window.showDirectoryPicker({ mode: 'readwrite', id: 'ultra-formulario-pasta-laudo' }); }
    catch (e) { cb(e); return; }
    pr.then(function (h) {
      return sdPerm(h, true).then(function () {
        SD.h = h; SD.loaded = true;
        S.settings.saveFolderName = h.name || ''; saveSettings();
        sdPut(h, function () { cb(null, h); });
      });
    }).then(null, function (e) { cb(e || new Error('erro')); });
  }
  function sdClear() {
    SD.h = null; SD.loaded = true;
    S.settings.saveFolderName = ''; S.settings.saveToFolder = false; saveSettings();
    sdPut(null);
  }
  UI.saveDirAvailable = sdAvailable; UI.saveDirName = sdName; UI.saveDirChoose = sdChoose; UI.saveDirClear = sdClear;
  UI.saveDirLoad = sdLoad;

  /* t31u: grava o laudo dentro da pasta escolhida */
  function writeToDir(h, text, n) {
    var fh = null, wr = null;
    return h.getFileHandle(n, { create: true }).then(function (f) {
      fh = f; return f.createWritable();
    }).then(function (w) {
      wr = w; return w.write(txtBlob(text)).then(function () { wr = null; return w.close(); });
    }).then(function () { toast('Arquivo gerado: ' + n + ' (' + (h.name || '') + ')'); }, function (e) {
      if (wr && wr.abort) { try { wr.abort()['catch'](function () {}); } catch (x) {} }
      throw e;
    });
  }
  /* t28u: sem seletor de arquivo (ou se ele falhar): janela com o nome editável antes do download normal.
     t31u: com dir = pasta escolhida, grava o arquivo nessa pasta (o nome continua editável). */
  function hasPicker() { try { return typeof window.showSaveFilePicker === 'function'; } catch (e) { return false; } }
  /* t32u: janela do nome. dir = pasta escolhida (grava nela). alt = true quando veio de uma falha do "Salvar como":
     aí, se não der para gravar na pasta, baixa (último recurso). Sem alt, se não der para gravar na pasta escolhida,
     abre o "Salvar como" em vez de baixar em Downloads sem perguntar. */
  function nameDialog(text, name, dir, alt) {
    modal('Gerar', '<label for="genName">Nome do arquivo</label><input type="text" id="genName" value="' + esc(name) + '">', [
      { label: 'Cancelar', id: 'genCancel' },
      { label: 'Gerar', cls: 'btn-primary', id: 'genOk', click: function () {
          var n = cleanName($('genName').value);
          if (!n) { $('genName').focus(); return false; }
          if (!dir) { downloadTxt(text, n); return; }
          function giveUp() { if (!alt && hasPicker()) { pickerSave(text, n, dir, true); return; } downloadTxt(text, n); }
          sdPerm(dir, true).then(function (p) {
            if (p !== 'granted') { giveUp(); return; }
            return writeToDir(dir, text, n)['catch'](function () { giveUp(); });
          }, function () { giveUp(); });
        } }
    ]);
    setTimeout(function () { var i = $('genName'); if (i) { i.focus(); if (i.select) { i.select(); } } }, 0);
  }
  /* t28u: Gerar deixa escolher a pasta e o nome (seletor "Salvar como" do navegador, quando existe).
     t31u: id fixo = o navegador lembra a última pasta em que um laudo foi salvo; com pasta escolhida nas
     Configurações (e sem "salvar direto"), essa pasta é o ponto de partida (startIn). */
  function pickerSave(text, name, startIn, alt) {
    if (!hasPicker()) { nameDialog(text, name, startIn || null, alt); return; }
    var pr, o = { suggestedName: name, id: 'ultra-formulario-laudo', types: [{ description: 'Texto', accept: { 'text/plain': ['.txt'] } }] };
    if (startIn) { o.startIn = startIn; }
    try {
      pr = window.showSaveFilePicker(o);
    } catch (e) { if (isAbort(e)) { return; } if (startIn) { pickerSave(text, name, null, alt); return; } nameDialog(text, name, alt ? null : (SD.h || null), alt); return; }
    if (!pr || typeof pr.then !== 'function') { nameDialog(text, name, startIn || null, alt); return; }
    pr.then(function (h) {
      return h.createWritable().then(function (w) {
        return w.write(txtBlob(text)).then(function () { return w.close(); });
      }).then(function () { toast('Arquivo gerado: ' + (h.name || name)); }, function () { nameDialog(text, name); });   /* escolheu o arquivo mas não gravou */
    }).then(null, function (e) {
      if (isAbort(e)) { return; }   /* cancelou no seletor: nada é baixado */
      if (startIn) { pickerSave(text, name, null, alt); return; }
      /* t32u: o "Salvar como" falhou: se há pasta escolhida, oferece gravar nela (janela do nome) em vez de baixar direto */
      nameDialog(text, name, alt ? null : (SD.h || null), alt);
    });
  }
  /* t32u: a pasta escolhida fica em memória (SD.h, carregada ao abrir o app e ao escolher a pasta), então o
     "Salvar como" / a janela do nome abre dentro do próprio clique, sem esperar o IndexedDB nem queryPermission. */
  function saveTxt(text) {
    var name = fileName(), h;
    if (!SD.loaded) { sdLoad(function () { saveTxt(text); }); return; }
    h = SD.h;
    if (!h) { pickerSave(text, name); return; }
    if (S.settings.saveToFolder) { nameDialog(text, name, h); return; }   /* sem permissão agora: pede no clique em Gerar da janela do nome */
    pickerSave(text, name, h);   /* startIn não grava nada; se o navegador recusar, o Salvar como abre como antes */
  }
  /* Copiar / Gerar: one single review step (critical lines + empty fields), or none if nothing is pending */
  function output(kind) {
    closePopup();
    if (trim(textLines(editor, '').join('')) === '') { toast('O laudo está vazio.'); return; }
    var cs = critState(), unf = checkFields();
    function go() {
      var t = reportText();
      S.lastOutput = t;
      if (kind === 'copy') { copyPlain(t, function (ok) { toast(ok ? 'Copiado' : 'Não foi possível copiar. Selecione o texto e use Ctrl+C.'); }); }
      else if (kind === 'print') { printNow(); }
      else { saveTxt(t); }
    }
    var warnF = unf.length && S.settings.warnFields;
    if (!cs.pend.length && !cs.instr.length && !warnF) { go(); return; }
    reviewDialog(kind, cs, warnF ? unf : [], go);
  }
  /* review step: one click per critical line; the window stays open after the last item so it can be unclicked.
     Copy/Generate/Print only happens on the explicit footer button. */
  /* consecutive pending critical lines (adjacent report lines, nothing between) = ONE review item */
  function critGroups(pend) {
    var L = editorLines(), g = [], i, cur = null, ix, last = -2;
    for (i = 0; i < pend.length; i++) {
      ix = L.indexOf(pend[i]);
      if (cur && ix >= 0 && ix === last + 1) { cur.push(pend[i]); } else { cur = [pend[i]]; g.push(cur); }
      last = ix;
    }
    return g;
  }
  /* remove a group of lines; also the blank separator line above it when it was the phrase's own
     (blank above AND blank/nothing below), never other neighbours */
  function removeGroup(els) {
    var L = editorLines(), a = L.indexOf(els[0]), b = L.indexOf(els[els.length - 1]), k;
    var sep = a > 0 && isBlankLine(L[a - 1]) && (b + 1 >= L.length || isBlankLine(L[b + 1])) ? L[a - 1] : null;
    removeLines(sep ? [sep].concat(els) : els.slice(0));
  }
  function reviewDialog(kind, cs, unf, go) {
    var items = critGroups(cs.pend), i, html = '', left;
    for (i = 0; i < cs.instr.length; i++) { items.push([cs.instr[i]]); }
    left = items.length;
    var verb = kind === 'copy' ? 'Copiar' : (kind === 'print' ? 'Imprimir' : 'Gerar');
    function finish() { closeModal(); afterChange(true); go(); }
    function backToFields() {   /* confirmations already made stay (crit-ok) */
      closeModal(); afterChange(true);
      var f = checkFields()[0];
      setTimeout(function () { if (f) { focusField(f); } toast('Preencha os campos vazios'); }, 0);
    }
    var nf = unf.length + ' campo(s) vazio(s).';
    if (!items.length) {   /* only empty fields */
      modal('Campos vazios', '<p>' + nf + '</p>', [
        { label: verb + ' assim mesmo', cls: 'btn-anyway', click: function () { finish(); return false; } },
        { label: 'Voltar e preencher', cls: 'btn-primary', focus: true, click: function () { backToFields(); return false; } }
      ]);
      return;
    }
    html = '<p>Antes de liberar o laudo, revise cada linha marcada. Esta etapa não pode ser pulada.</p>';
    for (i = 0; i < items.length; i++) {
      var instr = hasCls(items[i][0], 'crit-instr'), tl = [], q;
      for (q = 0; q < items[i].length; q++) { tl.push(esc(lineText(items[i][q]))); }
      html += '<div class="chk-item' + (items[i].length > 1 ? ' grp' : '') + '" data-i="' + i + '"><div class="txt">' + (instr ? '<b>Instrução (apague antes de liberar):</b> ' : '') +
        (items[i].length > 1 ? '<span class="muted">' + items[i].length + ' linhas juntas:</span><br>' : '') + tl.join('<br>') + '</div>' +
        (instr ? '' : '<button type="button" class="btn btn-primary" data-a="ok">Confirmar</button>') +
        '<button type="button" class="btn" data-a="edit">Editar</button>' +
        '<button type="button" class="btn btn-danger" data-a="rm">Remover</button></div>';
    }
    if (unf.length) {
      html += '<div class="chk-fields">' + nf + ' <button type="button" class="btn btn-primary" data-a="fill">Voltar e preencher</button>' +
        '<button type="button" class="btn btn-anyway" data-a="anyway" disabled title="Disponível quando não houver linhas críticas pendentes">' + verb + ' assim mesmo</button></div>';
    } else {
      html += '<div class="chk-fields"><button type="button" class="btn btn-primary" data-a="go" disabled title="Disponível quando não houver linhas críticas pendentes">' + verb + '</button></div>';
    }
    modal('Linhas críticas — revisão obrigatória', html, [{ label: 'Cancelar' }]);
    /* t37u: Confirmar/Remover ficam ativos; o botão clicado ganha contorno e o mesmo clique desfaz */
    var rev = [];
    for (i = 0; i < items.length; i++) { rev.push({ st: '', saved: null }); }
    function setOn(box, which) {
      var bs = box.getElementsByTagName('button'), k, act;
      for (k = 0; k < bs.length; k++) {
        act = bs[k].getAttribute('data-a');
        if (which && act === which) { addCls(bs[k], 'on'); } else { rmCls(bs[k], 'on'); }
      }
    }
    function pendingLeft() {
      var n = 0, k;
      for (k = 0; k < rev.length; k++) { if (!rev[k].st) { n++; } }
      return n;
    }
    function unconfirm(grp) {
      var q, el;
      for (q = 0; q < grp.length; q++) {
        el = grp[q];
        if (!el || !editor.contains(el)) { continue; }
        rmCls(el, 'crit-ok'); el.removeAttribute('data-res'); el.removeAttribute('data-conf');
      }
    }
    function confirmGrp(grp) {
      var q;
      for (q = 0; q < grp.length; q++) { addCls(grp[q], 'crit-ok'); grp[q].setAttribute('data-res', 'confirmado'); grp[q].setAttribute('data-conf', lineText(grp[q])); }
      afterChange(true);   /* t30u: a confirmação entra no histórico de Desfazer */
    }
    function undoRemove(ix) {
      if (!rev[ix].saved) { return; }
      restoreRemoval(rev[ix].saved);
      rev[ix].saved = null;
    }
    function syncFoot() {
      var any = qsa($('modalBody'), '[data-a=anyway]')[0], go = qsa($('modalBody'), '[data-a=go]')[0], cf, nu;
      left = pendingLeft();
      if (left > 0) {
        if (any) {
          any.disabled = true;
          any.setAttribute('title', 'Disponível quando não houver linhas críticas pendentes');
          cf = qsa($('modalBody'), '.chk-fields')[0];
          if (cf && cf.firstChild && cf.firstChild.nodeType === 3) { cf.firstChild.nodeValue = unf.length + ' campo(s) vazio(s). '; }
        }
        if (go) { go.disabled = true; go.setAttribute('title', 'Disponível quando não houver linhas críticas pendentes'); }
        return;
      }
      /* t37u: a janela fica aberta depois do último item, para ainda dar para desclicar */
      if (any) {
        nu = checkFields().length;
        any.disabled = false; any.removeAttribute('title');
        cf = qsa($('modalBody'), '.chk-fields')[0]; if (cf && cf.firstChild && cf.firstChild.nodeType === 3) { cf.firstChild.nodeValue = 'Linhas críticas revisadas. ' + nu + ' campo(s) vazio(s). '; }
        any.focus();
      }
      if (go) { go.disabled = false; go.removeAttribute('title'); go.focus(); }
    }
    on($('modalBody'), 'click', function (e) {
      var b = closest(e.target, function (n) { return n.nodeName === 'BUTTON' && n.getAttribute('data-a'); }, $('modalBody'));
      if (!b || b.disabled) { return; }
      var a = b.getAttribute('data-a');
      if (a === 'fill') { backToFields(); return; }
      if (a === 'anyway' || a === 'go') { finish(); return; }
      var box = closest(b, function (n) { return hasCls(n, 'chk-item'); }), ix = parseInt(box.getAttribute('data-i'), 10), grp = items[ix], st = rev[ix].st;
      if (a === 'edit') {
        if (st === 'rm') { undoRemove(ix); rev[ix].st = ''; box.removeAttribute('data-st'); setOn(box, ''); }
        closeModal(); gotoLine(grp[0]); return;
      }
      if (a === 'ok') {
        if (st === 'ok') { unconfirm(grp); afterChange(true); rev[ix].st = ''; box.removeAttribute('data-st'); setOn(box, ''); try { b.blur(); } catch (x) {} syncFoot(); return; }
        if (st === 'rm') { undoRemove(ix); }
        confirmGrp(grp); rev[ix].st = 'ok'; box.setAttribute('data-st', 'ok'); setOn(box, 'ok'); try { b.blur(); } catch (x) {} syncFoot(); return;
      }
      if (a === 'rm') {
        if (st === 'rm') { undoRemove(ix); rev[ix].st = ''; box.removeAttribute('data-st'); setOn(box, ''); try { b.blur(); } catch (x) {} syncFoot(); return; }
        if (st === 'ok') { unconfirm(grp); }
        removeGroup(grp); rev[ix].saved = S.lastRemoval;
        rev[ix].st = 'rm'; box.setAttribute('data-st', 'rm'); setOn(box, 'rm'); try { b.blur(); } catch (x) {} syncFoot();
      }
    });
  }

  /* ================= report search ================= */
  function clearRepMarks() {
    var l = qsa(editor, 'mark.hl'), i, m, p;
    for (i = 0; i < l.length; i++) {
      m = l[i]; p = m.parentNode;
      while (m.firstChild) { p.insertBefore(m.firstChild, m); }
      p.removeChild(m); if (p.normalize) { p.normalize(); }
    }
    S.repMarks = [];
  }
  function repSearch(keepIdx) {
    clearRepMarks();
    var q = $('repSearch').value, fq = foldKeep(q);
    if (!q) { $('repSearchCount').innerHTML = ''; return; }
    var nodes = [], w = document.createTreeWalker(editor, 4, null, false), n;
    while ((n = w.nextNode())) { nodes.push(n); }
    var i, marks = [];
    for (i = 0; i < nodes.length; i++) {
      var tn = nodes[i], f = foldKeep(tn.nodeValue), idx, hits = [], pos = 0;
      if (f.length !== tn.nodeValue.length) { continue; }
      while ((idx = f.indexOf(fq, pos)) >= 0) { hits.push(idx); pos = idx + fq.length; }
      var j, node = tn, consumed = 0;
      for (j = 0; j < hits.length; j++) {
        var mid = node.splitText(hits[j] - consumed);
        var rest = mid.splitText(fq.length);
        var mk = document.createElement('mark'); mk.className = 'hl';
        mid.parentNode.replaceChild(mk, mid); mk.appendChild(mid);
        marks.push(mk); node = rest; consumed = hits[j] + fq.length;
      }
    }
    S.repMarks = marks;
    if (!keepIdx || S.repCur >= marks.length || S.repCur < 0) { S.repCur = 0; }
    showRepCur();
  }
  function showRepCur() {
    var m = S.repMarks, i;
    $('repSearchCount').innerHTML = m.length ? (S.repCur + 1) + '/' + m.length : '0/0';
    for (i = 0; i < m.length; i++) { m[i].className = i === S.repCur ? 'hl cur' : 'hl'; }
    if (m[S.repCur]) { keepInView(m[S.repCur]); }
  }
  function repStep(d) {
    if (!S.repMarks.length || !editor.contains(S.repMarks[0])) { repSearch(true); }
    if (!S.repMarks.length) { return; }
    S.repCur = (S.repCur + d + S.repMarks.length) % S.repMarks.length; showRepCur();
  }

  return function () {   /* liga os nomes de outros arquivos (antes de rodar qualquer parte) */
    $ = UI.$; on = UI.on; esc = UI.esc; hasCls = UI.hasCls; addCls = UI.addCls; rmCls = UI.rmCls; closest = UI.closest;
    qsa = UI.qsa; trim = UI.trim; foldKeep = UI.foldKeep; stripAccents = UI.stripAccents; toast = UI.toast;
    S = UI.S; editor = UI.editor; modal = UI.modal; closeModal = UI.closeModal; getModel = UI.getModel;
    textLines = UI.textLines; lineText = UI.lineText; keepInView = UI.keepInView; removeLines = UI.removeLines;
    restoreRemoval = UI.restoreRemoval;
    critState = UI.critState; checkFields = UI.checkFields; printNow = UI.printNow;
    afterChange = UI.afterChange; gotoLine = UI.gotoLine; focusField = UI.focusField;
    closePopup = UI.closePopup; isBlankLine = UI.isBlankLine; editorLines = UI.editorLines;
    saveSettings = UI.saveSettings;
  };
});
