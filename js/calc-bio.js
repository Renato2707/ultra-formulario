/* UFCalcBio (etapa C3): biometria fetal calculada em tempo real no laudo.
   Fórmulas definidas pelo médico responsável (não alterar):
   - PFE, Hadlock 1985 (4 parâmetros, cm): log10(PFE g) = 1,3596 − 0,00386·CA·CF + 0,0064·CC + 0,00061·DBP·CA + 0,0424·CA + 0,174·CF
   - IG composta, Hadlock 1984 (cm): IG sem = 10,85 + 0,060·(CC·CF) + 0,670·DBP + 0,168·CA
   - IG pelo PFE (opcional): inverso de Hadlock 1991, ln(PFE) = 0,578 + 0,332·IG − 0,00354·IG², raiz menor; 14–42 sem.
   Campos do banco em mm; cm só dentro do cálculo. Só preenche campos que já existem. ES5 estrito. */
(function () {
  'use strict';
  var H = null, editor = null, busy = false, gen = 0;
  var on = { pfe: true, ig: true, igp: false, pct: true };
  /* C4 percentis: médias Hadlock 1984 (cm) com DP fixo; PFE Hadlock 1991 (ln, DP 0,12) */
  var MEAN = {
    bpd: function (a) { return -3.08 + 0.41 * a - 0.000061 * a * a * a; },
    hc: function (a) { return -11.48 + 1.56 * a - 0.0002548 * a * a * a; },
    ac: function (a) { return -13.3 + 1.61 * a - 0.00998 * a * a; },
    fl: function (a) { return -3.91 + 0.427 * a - 0.0034 * a * a; }
  };
  var SD = { bpd: 0.3, hc: 1.0, ac: 1.34, fl: 0.3 };
  function phi(x) {   /* Φ(x) por série de Taylor (Marsaglia 2004), erro ~1e-15 para |x| < 8 */
    if (x < -8) { return 0; } if (x > 8) { return 1; }
    var sum = x, term = x, x2 = x * x, i;
    for (i = 3; i < 400; i += 2) { term = term * x2 / i; sum += term; if (Math.abs(term) < 1e-17 * Math.abs(sum)) { break; } }
    return 0.5 + sum * Math.exp(-x2 / 2 - 0.91893853320467274178);
  }
  function pctLabel(z) {
    var p = phi(z) * 100;
    if (p < 3) { return '<p3'; } if (p > 97) { return '>p97'; }
    return 'p' + Math.round(p);
  }
  function pctMeasure(k, mm, days) { var a = days / 7; return pctLabel((mm / 10 - MEAN[k](a)) / SD[k]); }
  function pctPfe(g, days) { var a = days / 7; return pctLabel((Math.log(g) - (0.578 + 0.332 * a - 0.00354 * a * a)) / 0.12); }
  function igDays() { var d = window.UFCalc && UFCalc.getIgRelatada ? UFCalc.getIgRelatada() : null; return (d !== null && d >= 98 && d <= 280) ? d : null; }
  /* trecho " (pNN)" num span (texto editável) logo após a palavra (mm/gramas) que segue o campo */
  /* ZEN-10: " (p8)" / " e 2 dias" that came with a pasted report (data-paste) stay as pasted while the field still holds the pasted value (data-pv) */
  function kept(s) {
    var t = s.previousSibling, f = t && t.nodeType === 3 ? t.previousSibling : null;
    return s.getAttribute('data-paste') !== null && !!f && H.hasCls(f, 'fld') && String(f.textContent || '') === s.getAttribute('data-pv');
  }
  /* ZEN-10c: the marks are ordinary editable text (Backspace/Delete/typing/triple-click work on them). data-cv = what the calculator
     (or the paste) wrote; once the doctor edits it, it is his text and stays. data-w<cls> on the field = field value when the mark was
     there; mark gone while the value is still that one = the doctor erased it, so it is not put back until the value changes */
  function own(s) { var cv = s.getAttribute('data-cv'); return kept(s) || (cv !== null && String(s.textContent || '') !== cv); }
  function fldOf(s) { var t = s.previousSibling, f = t && t.nodeType === 3 ? t.previousSibling : null; return f && f.nodeType === 1 && H.hasCls(f, 'fld') ? f : null; }
  function seen(f, cls) { f.setAttribute('data-w' + cls, String(f.textContent || '')); }
  function erased(f, cls) { return f.getAttribute('data-w' + cls) === String(f.textContent || ''); }
  function mkMark(cls, txt) { var sp = document.createElement('span'); sp.ucGen = gen; sp.className = 'uc-' + cls; sp.setAttribute('data-cv', txt); sp.textContent = txt; return sp; }
  function tagOf(f) { var n = f.nextSibling, x = n && n.nodeType === 3 ? n.nextSibling : null; return x && H.hasCls(x, 'uc-pct') ? x : null; }
  function setTag(f, word, txt) {
    var s = tagOf(f), n = f.nextSibling, m;
    if (s && own(s)) { s.ucGen = gen; seen(f, 'pct'); return false; }
    if (txt === null) {
      f.removeAttribute('data-wpct');
      if (!s) { return false; }
      var p = s.parentNode, prev = s.previousSibling; p.removeChild(s);
      if (prev && prev.nodeType === 3 && prev.nextSibling && prev.nextSibling.nodeType === 3) { prev.nodeValue += prev.nextSibling.nodeValue; p.removeChild(prev.nextSibling); }
      return true;
    }
    if (s) { s.ucGen = gen; seen(f, 'pct'); if (s.textContent !== txt) { s.textContent = txt; s.setAttribute('data-cv', txt); return true; } return false; }
    if (erased(f, 'pct')) { return false; }
    if (!n || n.nodeType !== 3 || !(m = word.exec(n.nodeValue))) { return false; }
    var rest = n.splitText(m[0].length);
    rest.parentNode.insertBefore(mkMark('pct', txt), rest); seen(f, 'pct');
    return true;
  }
  var LAB = [
    ['bpd', /(^|\()\s*(diâmetro biparietal|dbp)\b/i],
    ['hc', /(^|\()\s*(circunferência cefálica|perímetro cefálico|cc)\b/i],
    ['ac', /(^|\()\s*(circunferência abdominal|ca)\b/i],
    ['fl', /(^|\()\s*(comprimento do fêmur|comprimento femoral|cf)\b/i]
  ];

  /* ---------- fórmulas (puras; expostas para teste) ---------- */
  function pfe(m) {   /* m em mm */
    var b = m.bpd / 10, h = m.hc / 10, a = m.ac / 10, f = m.fl / 10;
    return Math.pow(10, 1.3596 - 0.00386 * a * f + 0.0064 * h + 0.00061 * b * a + 0.0424 * a + 0.174 * f);
  }
  function igComp(m) {
    var b = m.bpd / 10, h = m.hc / 10, a = m.ac / 10, f = m.fl / 10;
    return 10.85 + 0.060 * (h * f) + 0.670 * b + 0.168 * a;
  }
  function igPeso(g) {
    var A = 0.00354, B = -0.332, C = Math.log(g) - 0.578, disc = B * B - 4 * A * C, ig;
    if (!(g > 0) || disc < 0) { return null; }
    ig = (-B - Math.sqrt(disc)) / (2 * A);
    return (ig >= 14 && ig <= 42) ? ig : null;
  }
  function semDias(ig) {   /* arredonda ao dia mais próximo */
    var d = Math.round(ig * 7), w = Math.floor(d / 7), r = d - w * 7;
    return { w: w, d: r, txt: w + ' semanas e ' + r + (r <= 1 ? ' dia' : ' dias') };
  }

  /* ---------- leitura do laudo em blocos de biometria ---------- */
  function lineText(t) { var s = '', i; for (i = 0; i < t.length; i++) { s += t[i].s != null ? t[i].s : '#'; } return s; }
  function flds(t) { var o = [], i; for (i = 0; i < t.length; i++) { if (t[i].f) { o.push(i); } } return o; }
  function scan() {
    var L = H.lines(), blocks = [], cur = null, fetus = null, outs = [], li, t, s, clean, fi, k, m, lab;
    function newBlock(label) { cur = { label: label, m: {}, pfe: null }; blocks.push(cur); }
    for (li = 0; li < L.length; li++) {
      t = L[li]; s = lineText(t); clean = s.replace(/^[\s•\-–·*]+/, ''); fi = flds(t);
      if ((m = /^\s*feto\s+([A-Z0-9])\b/i.exec(clean)) && !/equivalente/i.test(clean)) { fetus = m[1].toUpperCase(); }
      if (!fi.length && /^biometria fetal\b/i.test(clean)) {
        m = /^biometria fetal\s+([A-Z0-9])\s*:?\s*$/i.exec(clean);
        newBlock(m ? m[1].toUpperCase() : fetus); continue;
      }
      if (fi.length === 1 && H.isNumFld(t[fi[0]].f)) {
        var after = H.nextText(t, fi[0]);
        lab = null;
        if (/^\s*mm\b/i.test(after) && !/\//.test(s.split('#')[0])) { for (k = 0; k < LAB.length; k++) { if (LAB[k][1].test(clean)) { lab = LAB[k][0]; break; } } }
        if (lab) {
          if (!cur || cur.m[lab]) { newBlock(fetus); }
          cur.m[lab] = t[fi[0]].f; continue;
        }
        if (/peso fetal estimado/i.test(clean) && /^\s*gramas\b/i.test(after)) {
          if (cur && !cur.pfe) { cur.pfe = t[fi[0]].f; } continue;
        }
        if (/^\s*semanas\b/i.test(after)) {
          var kind = /composta/i.test(clean) && /equivalente/i.test(clean) ? 'ig' : (/pelo (peso|pfe)/i.test(clean) ? 'igp' : null);
          if (kind) { m = /feto\s+([A-Z0-9])\b/i.exec(clean); outs.push({ kind: kind, f: t[fi[0]].f, label: m ? m[1].toUpperCase() : null, tok: t, idx: fi[0] }); }
        }
      }
    }
    var full = [], i, j;
    for (i = 0; i < blocks.length; i++) { if (blocks[i].m.bpd || blocks[i].m.hc || blocks[i].m.ac || blocks[i].m.fl) { full.push(blocks[i]); } }
    for (i = 0; i < outs.length; i++) {   /* liga cada linha de IG ao bloco certo */
      var o = outs[i], hit = [];
      for (j = 0; j < full.length; j++) { if (o.label ? full[j].label === o.label : true) { hit.push(full[j]); } }
      o.block = hit.length === 1 ? hit[0] : null;
    }
    return { blocks: full, outs: outs };
  }
  function vals(b) {
    var r = {}, k, v;
    for (k = 0; k < LAB.length; k++) { if (!b.m[LAB[k][0]]) { return null; } v = H.fldVal(b.m[LAB[k][0]]); if (v === null || !(v > 0)) { return null; } r[LAB[k][0]] = v; }
    return r;
  }

  /* ---------- escrita (mesmo comportamento da C2 para edição manual) ---------- */
  function sufOf(f) { var n = f.nextSibling, x = n && n.nodeType === 3 ? n.nextSibling : null; return x && H.hasCls(x, 'uc-suf') ? x : null; }
  function setSuf(f, txt) {   /* " e N dia(s)" logo depois da palavra "semanas" que segue o campo; true = mudou o laudo */
    var s = sufOf(f), n = f.nextSibling, m;
    if (s && own(s)) { s.ucGen = gen; seen(f, 'suf'); return false; }
    if (txt === null) { f.removeAttribute('data-wsuf'); if (s) { var p = s.parentNode, prev = s.previousSibling; p.removeChild(s); if (prev && prev.nextSibling && prev.nextSibling.nodeType === 3) { prev.nodeValue += prev.nextSibling.nodeValue; p.removeChild(prev.nextSibling); } return true; } return false; }
    if (s) { s.ucGen = gen; seen(f, 'suf'); if (s.textContent !== txt) { s.textContent = txt; s.setAttribute('data-cv', txt); return true; } return false; }
    if (erased(f, 'suf')) { return false; }
    if (!n || n.nodeType !== 3 || !(m = /^\s*semanas/i.exec(n.nodeValue))) { return false; }
    var rest = n.splitText(m[0].length);
    rest.parentNode.insertBefore(mkMark('suf', txt), rest); seen(f, 'suf');
    return true;
  }
  function put(f, val, key, suf) {
    var cur = String(f.textContent || ''), auto = f.getAttribute('data-auto'), changed = false;
    if (val === null) {
      f.removeAttribute('data-paste');   /* lote: sem as medidas, o valor colado não fica preso */
      if (auto !== null && cur === auto) { f.textContent = f.getAttribute('data-ph') || '___'; changed = true; }
      if (auto !== null) { f.removeAttribute('data-auto'); f.removeAttribute('data-src'); }
      if (sufOf(f) && setSuf(f, null)) { changed = true; }
      return changed;
    }
    if (auto !== null && cur !== auto && f.getAttribute('data-src') === key) { if (sufOf(f)) { return setSuf(f, null); } return false; }
    if (auto === null && H.fldVal(f) !== null && f.getAttribute('data-man') === key) { return false; }
    if (auto === null && f.getAttribute('data-paste') !== null) { f.removeAttribute('data-paste'); if (H.fldVal(f) !== null) { f.setAttribute('data-man', key); return false; } }   /* lote: valor colado = digitado à mão */
    if (cur !== val) { f.textContent = val; changed = true; }
    f.setAttribute('data-auto', val); f.setAttribute('data-src', key);
    if (suf !== undefined && setSuf(f, suf)) { changed = true; }
    return changed;
  }
  function compute(b) {
    var m = vals(b), r = { key: m ? [m.bpd, m.hc, m.ac, m.fl].join('|') : null, pfe: null, ig: null, igp: null }, g, ig;
    if (!m) { return r; }
    g = pfe(m); if (isFinite(g) && g > 0 && g <= 10000) { r.pfe = Math.round(g); }
    ig = igComp(m); if (isFinite(ig) && ig >= 10 && ig <= 45) { r.ig = ig; }
    if (r.pfe !== null) { r.igp = igPeso(r.pfe); }   /* usa o PFE arredondado exibido no laudo */
    return r;
  }
  function run() {
    if (busy || !editor) { return; }
    busy = true; gen++;
    var changed = false, sc, i, b, r, o, sd;
    try {
      sc = scan();
      for (i = 0; i < sc.blocks.length; i++) {
        b = sc.blocks[i]; b.r = compute(b);
        var dd = on.pct ? igDays() : null, kk, fv;
        for (kk in MEAN) { if (MEAN.hasOwnProperty(kk) && b.m[kk]) { fv = H.fldVal(b.m[kk]); if (setTag(b.m[kk], /^\s*mm\b/i, dd !== null && fv !== null && fv > 0 ? ' (' + pctMeasure(kk, fv, dd) + ')' : null)) { changed = true; } } }
        if (b.pfe) { if (put(b.pfe, on.pfe && b.r.pfe !== null ? String(b.r.pfe) : null, b.r.key)) { changed = true; }
          fv = H.fldVal(b.pfe); if (setTag(b.pfe, /^\s*gramas\b/i, dd !== null && fv !== null && fv > 0 ? ' (' + pctPfe(fv, dd) + ')' : null)) { changed = true; } }
      }
      for (i = 0; i < sc.outs.length; i++) {
        o = sc.outs[i]; r = o.block ? o.block.r : null;
        var v = r ? (o.kind === 'ig' ? (on.ig ? r.ig : null) : (on.igp ? r.igp : null)) : null;
        sd = v !== null ? semDias(v) : null;
        if (put(o.f, sd ? String(sd.w) : null, r ? o.kind + ':' + r.key : '', sd ? ' e ' + sd.d + (sd.d <= 1 ? ' dia' : ' dias') : null)) { changed = true; }
      }
      /* trechos órfãos (campo apagado, bloco desfeito): remover */
      var sp = editor.querySelectorAll('.uc-pct, .uc-suf'), q;
      for (q = sp.length - 1; q >= 0; q--) { if (sp[q].getAttribute('contenteditable') !== null) { sp[q].removeAttribute('contenteditable'); }   /* ZEN-10c: laudos/rascunhos antigos */
        if (sp[q].ucGen !== gen && !own(sp[q])) { var pr = sp[q].previousSibling, par = sp[q].parentNode, of = fldOf(sp[q]); if (of) { of.removeAttribute('data-w' + (H.hasCls(sp[q], 'uc-pct') ? 'pct' : 'suf')); } par.removeChild(sp[q]);
        if (pr && pr.nodeType === 3 && pr.nextSibling && pr.nextSibling.nodeType === 3) { pr.nodeValue += pr.nextSibling.nodeValue; par.removeChild(pr.nextSibling); } changed = true; } }
      if (changed) {
        var ev;
        try { ev = new Event('input', { bubbles: true }); } catch (e) { ev = document.createEvent('Event'); ev.initEvent('input', true, false); }
        editor.dispatchEvent(ev);
      }
    } finally { busy = false; }
  }
  function onInput() {
    if (busy) { return; }
    var sel = window.getSelection ? window.getSelection() : null, n = sel && sel.rangeCount ? sel.getRangeAt(0).startContainer : null, f = null, sc, i;
    while (n && n !== editor) { if (H.hasCls(n, 'fld')) { f = n; break; } n = n.parentNode; }
    if (f) {
      sc = scan();
      for (i = 0; i < sc.blocks.length; i++) { if (sc.blocks[i].pfe === f) { mark(f, compute(sc.blocks[i]).key); } }
      for (i = 0; i < sc.outs.length; i++) { if (sc.outs[i].f === f && sc.outs[i].block) { mark(f, sc.outs[i].kind + ':' + compute(sc.outs[i].block).key); } }
    }
    run();
  }
  function mark(f, key) { f.setAttribute('data-man', key); if (f.getAttribute('data-auto') !== null && f.textContent !== f.getAttribute('data-auto')) { f.setAttribute('data-src', key); } }
  function init() {
    editor = document.getElementById('editor'); H = window.UFCalcVol && UFCalcVol._h;
    if (!editor || !H) { return; }
    if (editor.addEventListener) { editor.addEventListener('input', onInput, false); } else { editor.attachEvent('oninput', onInput); }
    if (window.UFCalc && UFCalc.onIgChange) { UFCalc.onIgChange(function () { run(); }); }
    run();
  }
  function setter(k) { return function (v) { on[k] = !!v; run(); }; }
  window.UFCalcBio = { init: init, run: run, scan: scan, pfe: pfe, igComp: igComp, igPeso: igPeso, semDias: semDias, phi: phi, pctMeasure: pctMeasure, pctPfe: pctPfe, MEAN: MEAN,
    set: function (k, v) { setter(k)(v); }, get: function (k) { return on[k]; } };
  if (window.UFCalcVol) {
    /* C6e: pronto = há a linha no laudo e as medidas necessárias; o motivo fica só no tooltip do ponto */
    function st(kind) {
      return function () {
        if (!H) { return null; }
        var sc = scan(), i, line = false, ok = false, ig = window.UFCalc ? UFCalc.getIgRelatada() : null, fv, kk;
        if (kind === 'pfe') { for (i = 0; i < sc.blocks.length; i++) { if (sc.blocks[i].pfe) { line = true; if (vals(sc.blocks[i])) { ok = true; } } } }
        else if (kind === 'pct') {
          for (i = 0; i < sc.blocks.length; i++) { line = true; for (kk in sc.blocks[i].m) { if (sc.blocks[i].m.hasOwnProperty(kk)) { fv = H.fldVal(sc.blocks[i].m[kk]); if (fv !== null) { ok = true; } } } }
          if (line && ig === null) { return { ready: false, tip: 'Preencha a IG relatada' }; }
        }
        else { for (i = 0; i < sc.outs.length; i++) { if (sc.outs[i].kind === kind) { line = true; if (sc.outs[i].block && vals(sc.outs[i].block)) { ok = true; } } } }
        if (!line) { return { ready: false, tip: kind === 'igp' ? 'O laudo não tem a linha "Idade gestacional estimada pelo peso fetal: ___ semanas"' : 'Sem a linha correspondente no laudo' }; }
        return ok ? { ready: true, tip: 'Pronto' } : { ready: false, tip: 'Faltam medidas da biometria' };
      };
    }
    UFCalcVol.addToggle('ucPfe', 'Peso fetal estimado (PFE)', true, setter('pfe'), 'Hadlock 1985, 4 parâmetros (DBP, CC, CA, CF).', st('pfe'), null, 'obst');
    UFCalcVol.addToggle('ucIgc', 'IG pela biometria composta', true, setter('ig'), 'Hadlock 1984.', st('ig'), null, 'obst');
    UFCalcVol.addToggle('ucIgp', 'IG pelo PFE', false, setter('igp'), 'Inverso de Hadlock 1991 (peso × IG).', st('igp'), null, 'obst');
    UFCalcVol.addToggle('ucPct', 'Percentis Hadlock', true, setter('pct'), 'Pela IG relatada. Hadlock 1984 (DBP, CC, CA, CF) e Hadlock 1991 (peso).', st('pct'), null, 'obst');
  }
})();
