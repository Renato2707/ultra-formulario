/*
 * ui-import.js - C6e: reconhecer laudo colado / importado.
 * Parte do UFMain (ver js/ui.js). Strict ES5, sem dependências, sem módulos.
 */
UFUI.part('ui-import', function (UI, R) {
  'use strict';
  var RG, RG_UNIT, RG_IND, RG_PM, RG_BUL, COPY_MSG, dragSrc, nativeDrag, tbs, ti;   /* deste arquivo */
  var $, on, esc, qsa, trim, toast, S, editor, confirmModal, chipHtml, textLines, lineText, saveRange,
      setRange, focusEditor, restoreRange, exec, ensureNotEmpty, insertBlock, undoRemoval, afterChange,
      jumpNextCrit, nextField, multiChipHtml, normalize, clearRepMarks, loadedModel, renderNav, edText, edHtml,
      undoInsert, useModel, wholeField, fieldInner, foldKeep;   /* de outros arquivos ui-*.js (ligados abaixo) */
  /* estado compartilhado entre arquivos: UI.PH */
  UI.interText = interText; UI.recognizeText = recognizeText;   /* usadas por outros arquivos */

  /* ================= C6e: recognizing a pasted / imported finished report =================
     Each bank line (models and phrases) that has fields becomes a pattern; a pasted line that matches it is rebuilt
     with the same field chips, already filled with the pasted values (so the calculators read them). Lines that
     match nothing stay plain text. Nothing is guessed: a value is only taken where the bank has a field. */
  R(function () {
    RG = { bank: null, pats: [], loose: [], crit: [] };
    RG_UNIT = /^(mm|cm|cm\u00b3|cm3|ml|bpm|g|%|semanas?|dias?)([.,;:)]?)$/i;
    RG_PM = '(?:\\u00b1|\\+\\s*\\/?\\s*[-\\u2013\\u2212])';
    RG_IND = /^\s*(?:[\u2022\u00b7\u25aa\u25cf\-\u2013\u2014]\s*)?/;   /* indentation and/or bullet in front of a pasted line */
    RG_BUL = /^\s*[\u2022\u00b7\u25aa\u25cf\-\u2013\u2014]\s*/;   /* bullets: \u2022 \u00b7 \u25aa \u25cf - \u2013 \u2014 */
  });
  /* ZEN-10: the last literal of a line (or an option) may lose or gain its closing . : ; , and trailing spaces */
  function rgLitEnd(t, loose) {
    var body = String(t).replace(/[.:;,]+\s*$/, '');
    return body.length === String(t).length ? rgLit(t, loose) : rgLit(body, loose) + '\\s*[.:;,]*\\s*';
  }
  function rgLit(t, loose) {   /* C6p loose: a unit word may be missing or repeated */
    var out = '', i, c, w;
    if (loose) {
      w = String(t).split(/(\s+)/); out = '';
      for (i = 0; i < w.length; i++) {
        c = RG_UNIT.exec(w[i]);
        if (c) { out += '(?:' + rgLit(c[1]) + '\\s*)*' + rgLit(c[2]); }
        else { out += rgLit(w[i]); }
      }
      return out;
    }
    for (i = 0; i < t.length; i++) {
      c = t.charAt(i);
      if (/\s/.test(c)) { if (!/\\s\*$/.test(out)) { out += '\\s*'; } }
      else if (c === '+' && (w = /^\+\s*\/?\s*[-\u2013\u2212]/.exec(t.substring(i)))) { out += RG_PM; i += w[0].length - 1; }   /* ZEN-10: "+-", "+/-" and "\u00b1" are the same sign */
      else if (c === '\u00b1') { out += RG_PM; }
      else if (/[-\u2010-\u2015\u2212]/.test(c)) { out += '[-\\u2010-\\u2015\\u2212]'; }   /* hyphen, en/em dash, minus */
      else if (c === '\u00ba' || c === '\u00b0') { out += '[\\u00ba\\u00b0]'; }
      else if (c === '\u2018' || c === '\u2019' || c === "'") { out += '[\'\\u2018\\u2019]'; }
      else if (c === '\u201c' || c === '\u201d' || c === '"') { out += '["\\u201c\\u201d]'; }
      else if (c === 'x' || c === 'X' || c === '\u00d7') { out += '[xX\u00d7]'; }
      else if (c === '\u00b3' || c === '3') { out += '[3\u00b3]'; }
      else if (c === '\u00b2' || c === '2') { out += '[2\u00b2]'; }
      else { out += c.replace(/[\\^$.*+?()[\]{}|\/]/g, '\\$&'); }
    }
    return out;
  }
  /* compile(text): segments [{lit} | {f: field}], src = regex source; capture=true wraps every segment in a group */
  function rgCompile(text, capture, depth, loose) {
    var fs = UltraParser.fieldsOf(text), seg = [], pos = 0, i, src = '', k, f, alts;
    function add(s2) { src += capture ? '(' + s2 + ')' : '(?:' + s2 + ')'; }
    for (i = 0; i < fs.length; i++) {
      f = fs[i]; if (f.offset < pos) { continue; }
      if (f.offset > pos) { seg.push({ lit: text.substring(pos, f.offset) }); add(rgLit(text.substring(pos, f.offset), loose)); }
      if (loose) { add(f.type === 'select' ? '.*?' : '.*?'); seg.push({ f: f, loose: 1 }); pos = f.offset + f.raw.length; continue; }
      if (f.type === 'select') {
        alts = [];
        for (k = 0; k < f.options.length; k++) { alts.push(depth < 3 ? rgCompile(f.options[k], false, depth + 1).src : rgLitEnd(f.options[k])); }
        alts.sort(function (a, b) { return b.length - a.length; });
        if (f.multi) {   /* C6h: "a", "a e b", "a, b e c" */
          /* C6i: later items may be just the end of an option ("... tipo a, b e c"); the exact split is checked in rgMulti */
          var one = '(?:' + alts.join('|') + ')', tails = [], tw, ti;
          for (k = 0; k < f.options.length; k++) { tw = String(f.options[k]).split(/\s+/); for (ti = 1; ti < tw.length; ti++) { tails.push(rgLit(tw.slice(ti).join(' '))); } }
          tails.sort(function (a, b) { return b.length - a.length; });
          var any = '(?:' + alts.concat(tails).join('|') + ')';
          add(one + '(?:(?:,\\s*|\\s+e\\s+)' + any + ')*|escolher|_+|\\*|' + rgListSrc(f));
        } else {
          alts.push('escolher'); alts.push('_+'); alts.push('\\*');   /* an unchosen choice is printed as ___ */
          alts.unshift(rgListSrc(f));   /* C6o: intermediate template, all options still listed "a / b / c" */
          add(alts.join('|'));
        }
      } else if (f.type === 'text') { add('.+?'); }
      else if (/BI-RADS(?:-US)?\s*$/i.test(text.substring(0, f.offset))) { add('(?:\\*\\s*)?(?:4\\s*[ABCabc]|\\d+(?:[.,]\\d+)?)(?:\\s*\\*)?\\s*|_+(?:,_+)?|\\*(?:,\\*)?'); }   /* C7: BI-RADS 4A/4B/4C */
      else { add('(?:\\*\\s*)?\\d+(?:[.,]\\d+)?(?:\\s*\\*)?|_+(?:,_+)?|\\*(?:,\\*)?'); }   /* C6p: "*" = blank; a "*" left beside the number is ignored */
      seg.push({ f: f }); pos = f.offset + f.raw.length;
    }
    if (pos < text.length) { seg.push({ lit: text.substring(pos) }); add(rgLitEnd(text.substring(pos), loose)); }
    return { seg: seg, src: src };
  }
  /* C6o/C6p: plain-text "intermediate" form of a bank text (for other systems): any field -> *, ?[a|b] -> "a / b", no other markup */
  function interText(t) {
    var fs = UltraParser.fieldsOf(t), out = '', pos = 0, i, k, f, o;
    for (i = 0; i < fs.length; i++) {
      f = fs[i]; if (f.offset < pos) { continue; }
      out += t.substring(pos, f.offset);
      if (f.type === 'select') { o = []; for (k = 0; k < f.options.length; k++) { o.push(interText(f.options[k])); } out += o.join(' / '); }
      else { out += '*'; }
      pos = f.offset + f.raw.length;
    }
    return out + t.substring(pos);
  }
  function rgListSrc(f) {
    var o = [], k;
    for (k = 0; k < f.options.length; k++) { o.push(rgLit(interText(f.options[k])).replace(/\\\*/g, '(?:\\*|_+(?:,_+)?)'));   /* C6p "*", C6o "___" */ }
    return o.join('\\s*\\/\\s*');
  }
  /* lote: critical lines of the bank (***), compared folded: spaces/NBSP/tabs, accents, case, bullet and trailing
     spaces do not matter; a field (* / ?[ ]) may hold a number, ___ or one of its options */
  function rgSp(t) { return String(t).replace(/[\u00a0\u2007\u202f\t]/g, ' ').replace(/\s+/g, ' ').replace(/^\s+|\s+$/g, ''); }
  function rgBare(t) { return rgSp(String(t).replace(RG_BUL, '')); }
  function rgCritAdd(body, crit) {
    var ls = String(body || '').split('\n'), q, l, cc;
    for (q = 0; q < (crit || []).length; q++) {
      if (crit[q].kind !== 'line' || crit[q].bodyLine == null || ls[crit[q].bodyLine] == null) { continue; }
      l = rgBare(ls[crit[q].bodyLine].replace(/\r$/, '')); if (l.length < 4 || RG.critSeen[l]) { continue; }
      RG.critSeen[l] = 1; RG.critExact[l] = 1;
      try { cc = rgCompile(foldKeep(l), false, 0); RG.crit.push(new RegExp('^' + cc.src + '$')); } catch (e) { /* skip */ }
    }
    for (q = 0; q < ls.length; q++) { l = rgBare(ls[q]); if (l) { RG.anyExact[l] = (RG.anyExact[l] || 0) + 1; } }
  }
  function rgIsCrit(line) {
    var b = rgBare(rgDeco(rgBare(line)).t), f, i; if (b.length < 4 || !RG.crit.length) { return false; }
    if (RG.plainExact[b] && !RG.critExact[b]) { return false; }   /* the same text is a plain (non-critical) line of the bank */
    f = foldKeep(b);
    for (i = 0; i < RG.crit.length; i++) { if (RG.crit[i].test(f)) { return true; } }
    return false;
  }
  /* ZEN-10: a line that is only choice lists ("?[Normoidramnia:|Polidramnia:|...]") has no fixed text, but its options are
     long enough words (5+ letters each) to be sure */
  function rgSelOnly(l) {
    var fs = UltraParser.fieldsOf(l), i, k, pos = 0, rest = '';
    if (!fs.length) { return false; }
    for (i = 0; i < fs.length; i++) {
      if (fs[i].type !== 'select') { return false; }
      rest += l.substring(pos, fs[i].offset); pos = fs[i].offset + fs[i].raw.length;
      for (k = 0; k < fs[i].options.length; k++) { if (fs[i].options[k].replace(/[^A-Za-z\u00c0-\u00ff]/g, '').length < 5) { return false; } }
    }
    rest += l.substring(pos);
    return rest.replace(/[^A-Za-z\u00c0-\u00ff]/g, '').length === 0;
  }
  /* t41u: nested ?[ ] / ?+[ ] must be stripped from the inside out before counting fixed letters */
  function rgLitLen(l) {
    var t = String(l), prev;
    do {
      prev = t;
      t = t.replace(/\?\+?\[[^\[\]]*\]/g, '');
    } while (t !== prev);
    return t.replace(/\*/g, '').replace(/[^A-Za-z\u00c0-\u00ff]/g, '').length;
  }
  /* t41u: the pasted line is only a generic placeholder (optional trailing . : ; ,) */
  function rgPhOnly(core) {
    var t = String(core || '').replace(/^\s+|\s+$/g, '').replace(/[.:;,]+\s*$/, '');
    return /^(escolher|_+|\*|__,_)$/i.test(t);
  }
  function rgAddExam(c, name) {
    if (!c) { return; }
    if (!c.exams) { c.exams = {}; }
    if (name) { c.exams[name] = 1; }
  }
  /* open exam, or TODOS (valid for any exam); with no exam open every pattern still counts */
  function rgPatMine(c) {
    var ax = S.activeExam;
    if (!ax) { return true; }
    if (!c || !c.exams) { return true; }
    if (c.exams.TODOS) { return true; }
    return !!c.exams[ax];
  }
  function rgEmptyPatHtml(c) {
    var i, s, out = '';
    if (!c || !c.seg) { return null; }
    for (i = 0; i < c.seg.length; i++) {
      s = c.seg[i];
      if (s.lit !== undefined) { out += esc(s.lit); }
      else { out += chipHtml(s.f); }
    }
    return out;
  }
  /* t41u: "escolher" / "escolher." -> empty chip of the open exam's only compatible selOnly line; never another exam */
  function rgPhHtml(core) {
    var t = String(core || '').replace(/^\s+|\s+$/g, ''), body, pats, i, c, found = null, n = 0, seenL = {}, endP, patP, line;
    body = t.replace(/[.:;,]+\s*$/, '');
    if (!/^escolher$/i.test(body)) { return null; }   /* ___ / * / __,_ stay plain text */
    if (!S.activeExam) { return null; }
    pats = RG.pats; endP = /[.:;,]+$/.exec(t); endP = endP ? endP[0].charAt(0) : '';
    for (i = 0; i < pats.length; i++) {
      c = pats[i]; line = c.line || '';
      if (!c.selOnly || !rgPatMine(c) || seenL[line]) { continue; }
      patP = /[.:;,]+$/.exec(line); patP = patP ? patP[0].charAt(0) : '';
      if (endP && patP && endP !== patP) { continue; }   /* trailing punctuation must be compatible */
      seenL[line] = 1; n++; found = c;
    }
    if (n !== 1 || !found) { return null; }
    return rgEmptyPatHtml(found);
  }
  /* what stays in front of a recognized line as pasted: a bullet (with its indentation); plain spaces/tabs alone are dropped,
     so a line that starts with a field ("Normoidramnia:") never gets a leading space */
  function rgPre(b) { return /\S/.test(b[0]) ? b[0] : ''; }
  function rgPats() {
    if (!S.bank) { return []; }
    if (RG.bank === S.bank) { return RG.pats; }
    var bodies = [], bodyEx = [], i, j, k, ex, ls, l, c, lit, it;
    RG.crit = []; RG.critSeen = {}; RG.critExact = {}; RG.anyExact = {}; RG.plainExact = {};
    for (i = 0; i < S.bank.exams.length; i++) {
      ex = S.bank.exams[i];
      for (j = 0; j < ex.templates.length; j++) { bodies.push(ex.templates[j].body); bodyEx.push(ex.name); rgCritAdd(ex.templates[j].body, ex.templates[j].critical); }
      for (j = 0; j < (ex.sections || []).length; j++) { for (k = 0; k < ex.sections[j].phrases.length; k++) { it = ex.sections[j].phrases[k]; bodies.push(it.body); bodyEx.push(ex.name); rgCritAdd(it.body, it.critical); } }
    }
    for (l in RG.anyExact) { if (RG.anyExact.hasOwnProperty(l) && !RG.critExact[l]) { RG.plainExact[l] = 1; } }
    /* a text that is critical somewhere and plain elsewhere counts as plain only when written exactly like the plain line */
    for (l in RG.critExact) { if (RG.critExact.hasOwnProperty(l)) { RG.plainExact[l] = 0; } }
    RG.pats = []; RG.loose = []; RG.bank = S.bank; var seen = {};
    for (i = 0; i < bodies.length; i++) {
      ls = String(bodies[i] || '').split('\n');
      for (j = 0; j < ls.length; j++) {
        l = ls[j].replace(/\r$/, '').replace(RG_BUL, '').replace(/^\s+|\s+$/g, '');
        if (!l || (l.indexOf('?[') < 0 && l.indexOf('?+[') < 0 && l.indexOf('*') < 0)) { continue; }
        if (seen[l]) { rgAddExam(seen[l], bodyEx[i]); if (seen[l].looseC) { rgAddExam(seen[l].looseC, bodyEx[i]); } continue; }
        lit = rgLitLen(l);
        if (lit < 4 && !rgSelOnly(l)) { continue; }   /* too little fixed text to be sure */
        try { c = rgCompile(l, true, 0); if (!c.seg.length) { continue; } c.re = new RegExp('^' + c.src + '$', 'i'); c.lit = lit; c.line = l; c.selOnly = rgSelOnly(l); c.exams = {}; rgAddExam(c, bodyEx[i]); } catch (e) { continue; }
        seen[l] = c; RG.pats.push(c);
        /* C6p: tolerant copy (any text where a field is, unit missing/repeated), tried only when no exact line matches */
        if (lit >= 8) { try { var c2 = rgCompile(l, true, 0, true); c2.re = new RegExp('^' + c2.src + '$', 'i'); c2.isLoose = 1; c2.lit = 0; for (k = 0; k < c2.seg.length; k++) { if (c2.seg[k].lit !== undefined) { c2.lit += c2.seg[k].lit.replace(/[^A-Za-z\u00c0-\u00ff]/g, '').length; } } if (c2.lit >= 8) { c2.line = l; c2.selOnly = c.selOnly; c2.exams = {}; rgAddExam(c2, bodyEx[i]); c.looseC = c2; RG.loose.push(c2); } } catch (e2) { /* skip */ } }
      }
    }
    RG.pats.sort(function (a, b) { return b.lit - a.lit; });
    RG.loose.sort(function (a, b) { return b.lit - a.lit; });
    return RG.pats;
  }
  /* C6h: split "a, b e c" into option indices; longest option first, with backtracking (options may contain commas) */
  function rgMulti(opts, v) {   /* C6i: new joined text first ("... tipo a e b", bank order), then the C6h text (every option whole) */
    var nv = rgNorm(v), n = opts.length, best = null, m, i, sel, t;
    if (n <= 12) {
      for (m = 1; m < (1 << n) && !best; m++) {
        sel = []; t = []; for (i = 0; i < n; i++) { if (m & (1 << i)) { sel.push(i); t.push(opts[i]); } }
        if (sel.length > 1 && rgNorm(UltraParser.joinMulti(t)) === nv) { best = sel; }
      }
      if (best) { return best; }
    }
    return rgMultiOld(opts, v);
  }
  function rgNorm(t) { return String(t).replace(/\s+/g, ' ').replace(/^\s+|\s+$/g, '').replace(/[\u00d7X]/g, 'x').replace(/\u00b3/g, '3').replace(/\u00b2/g, '2').toLowerCase(); }
  function rgMultiOld(opts, v) {
    var ord = [], i;
    for (i = 0; i < opts.length; i++) { ord.push(i); }
    ord.sort(function (a, b) { return opts[b].length - opts[a].length; });
    function go(pos, acc) {
      var k, o, re, m, rest;
      for (k = 0; k < ord.length; k++) {
        o = opts[ord[k]]; if (acc.indexOf(ord[k]) >= 0) { continue; }
        re = new RegExp('^' + rgLit(o), 'i'); m = re.exec(v.substring(pos));
        if (!m) { continue; }
        rest = v.substring(pos + m[0].length);
        if (!rest) { return acc.concat([ord[k]]); }
        var sep = /^(,\s*|\s+e\s+)/.exec(rest);
        if (sep) { var r2 = go(pos + m[0].length + sep[0].length, acc.concat([ord[k]])); if (r2) { return r2; } }
      }
      return null;
    }
    return go(0, []);
  }
  function rgFieldHtml(f, v, loose) {
    var k, c, m;
    v = String(v).replace(/^\s+|\s+$/g, '');
    if (loose) { return rgLooseHtml(f, v); }
    if (f.type === 'select') {
      if (/^(escolher|_+)$/i.test(v) || new RegExp('^(?:' + rgListSrc(f) + ')$', 'i').test(v)) { return chipHtml(f); }
      if (f.multi) { var mi = rgMulti(f.options, v); return mi ? multiChipHtml(JSON.stringify(f.options), mi, f.options, true) : esc(v); }
      for (k = 0; k < f.options.length; k++) {
        if (UltraParser.fieldsOf(f.options[k]).length) {
          c = rgCompile(f.options[k], true, 1); m = new RegExp('^' + c.src + '$', 'i').exec(v);
          if (m) { return rgHtml(c, m); }
        } else if (new RegExp('^' + rgLitEnd(f.options[k]) + '$', 'i').test(v)) {
          return '<span class="fld f-sel f-ok" data-t="s" data-v="' + k + '" data-o="' + esc(JSON.stringify(f.options)) + '" title="Clique para trocar">' + esc(v.toLowerCase() === f.options[k].toLowerCase() ? f.options[k] : v) + '</span>';   /* only the case is taken from the bank (C6p); a different ending (".", ":") stays as pasted */
        }
      }
      return esc(v);
    }
    var t = f.type === 'text' ? 't' : (f.decimal ? 'd' : 'n');
    if (t !== 't') { v = v.replace(/^\*\s*|\s*\*$/g, ''); }
    if (/^_+(,_+)?$/.test(v) || /^\*+(,\*+)?$/.test(v) || !v || v === UI.PH.t) { return chipHtml(f); }
    /* lote: data-paste = value came from the pasted text: a calculator keeps it as typed (as a manual edit) */
    return '<span class="fld f-ok" data-t="' + t + '" data-ph="' + UI.PH[t] + '" data-paste="1">' + esc(v) + '</span>';
  }
  /* ZEN-10: decorations that the app's own calculators write after a value (" (p8)", " e 2 dias", " (abaixo do p5)") are
     taken off the pasted line before matching and put back as the same mark spans (editable text since ZEN-10c) (data-paste = keep as pasted).
     Returns {t: line without them, d: [{off, txt, cls}]}; off = where they go in t. */
  function rgDeco(t) {
    var recs = [[], [], []], r = String(t), d = [], out = '', i, k, c, n = [0, 0, 0];
    r = r.replace(/(\b(?:mm|cm|gramas?|g|ml)\b)(\s*)(\(\s*[<>\u2264\u2265]?\s*p\s*\d{1,3}\s*\))/gi, function (x, u, sp, tg) { recs[0].push(sp + tg); return u + '\u0001'; });
    r = r.replace(/(\d)(\s*semanas?)(\s+e\s+\d+\s+dias?\b)/gi, function (x, nu, w, sf) { recs[1].push(sf); return nu + w + '\u0002'; });
    r = r.replace(/(\d)(\s*\(abaixo do p5\))/gi, function (x, nu, tg) { recs[2].push(tg); return nu + '\u0003'; });
    for (i = 0; i < r.length; i++) {
      c = r.charAt(i); k = c === '\u0001' ? 0 : (c === '\u0002' ? 1 : (c === '\u0003' ? 2 : -1));
      if (k < 0) { out += c; continue; }
      d.push({ off: out.length, txt: recs[k][n[k]++], cls: k === 0 ? 'uc-pct' : (k === 1 ? 'uc-suf' : 'uc-dop') });
    }
    return { t: out, d: d };
  }
  function rgDecoHtml(dc, pv) { return '<span class="' + dc.cls + '" data-paste="1" data-pv="' + esc(pv) + '" data-cv="' + esc(dc.txt) + '">' + esc(dc.txt) + '</span>'; }   /* ZEN-10c: texto editável */
  /* html of one match. decos: calculator decorations (see rgDeco); brk: offsets in the joined text where the pasted lines
     were split (the artificial space there is dropped and the line is closed/reopened with op). null = could not place
     everything, so the caller keeps the line as plain text (the text is never changed). */
  function rgHtml(c, m, decos, brk, op) {
    var out = '', i, pos = 0, L, tx, ev, e, at, pre, last = '', placed = 0, nd = (decos ? decos.length : 0) + (brk ? brk.length : 0), cut, h;
    for (i = 0; i < c.seg.length; i++) {
      tx = String(m[i + 1]); L = tx.length;
      if (c.seg[i].lit !== undefined) {
        ev = [];
        for (e = 0; decos && e < decos.length; e++) { if (decos[e].off >= pos && decos[e].off <= pos + L && !decos[e].done) { ev.push({ off: decos[e].off, dc: decos[e] }); } }
        for (e = 0; brk && e < brk.length; e++) { if (brk[e] >= pos && brk[e] < pos + L && !brk.done[e]) { ev.push({ off: brk[e], b: e }); } }
        ev.sort(function (x, y) { return x.off - y.off; });
        cut = 0; h = '';
        for (e = 0; e < ev.length; e++) {
          at = ev[e].off - pos; if (at < cut) { continue; }
          h += esc(tx.substring(cut, at));
          if (ev[e].dc) {
            /* only right after a field's value and its unit word is it the calculator's decoration; anywhere else it is plain text (e.g. "V.R.: 90-130 mm (p50)") */
            pre = tx.substring(0, at);
            if (last && (ev[e].dc.cls === 'uc-pct' ? /^\s*(?:mm|cm|gramas?|g|ml)$/i.test(pre) : (ev[e].dc.cls === 'uc-suf' ? /^\s*semanas?$/i.test(pre) : pre === ''))) { h += rgDecoHtml(ev[e].dc, last); }
            else { h += esc(ev[e].dc.txt); }
            ev[e].dc.done = 1; cut = at;
          }
          else { h += '</div>' + op + esc(brk.pre[ev[e].b] || ''); brk.done[ev[e].b] = 1; cut = at + 1; }   /* the joined-text space is not part of the pasted text */
          placed++;
        }
        out += h + esc(tx.substring(cut)); last = '';
      } else {
        for (e = 0; brk && e < brk.length; e++) { if (brk[e] >= pos && brk[e] < pos + L) { return null; } }
        out += rgFieldHtml(c.seg[i].f, m[i + 1], c.seg[i].loose);
        last = tx.replace(/^\s+|\s+$/g, '').replace(/^\*\s*|\s*\*$/g, '');
        if (!/^\d+(?:[.,]\d+)?$/.test(last)) { last = ''; }
      }
      pos += L;
    }
    return placed === nd ? out : null;
  }
  /* C6p: value from a tolerant match: what is clear becomes the field; anything doubtful = blank / not chosen */
  function rgLooseHtml(f, v) {
    var k, n, h;
    if (f.type === 'select') {
      try { h = rgFieldHtml(f, v); } catch (e) { h = ''; }
      if (/class="fld/.test(h)) { return h; }
      /* blank, or only some of the options left ("a / b"): not chosen; any other text is kept as typed */
      var ps = v.split(/\s*\/\s*/), ok = true, j;
      for (k = 0; k < ps.length && ok; k++) {
        if (/^[*_\s]*$|^escolher$/i.test(ps[k])) { continue; }
        ok = false; for (j = 0; j < f.options.length; j++) { if (rgNorm(interText(f.options[j])).replace(/\*/g, '') === rgNorm(ps[k]).replace(/[*_]/g, '')) { ok = true; } }
      }
      return ok ? chipHtml(f) : esc(v);
    }
    if (f.type === 'text') { v = v.replace(/^[*_\s]+|[*_\s]+$/g, ''); return v ? rgFieldHtml(f, v) : chipHtml(f); }
    n = v.match(/\d+(?:[.,]\d+)?/g);
    k = v.replace(/\d+(?:[.,]\d+)?/g, '').replace(/[*_\s]|mm|cm|ml|bpm|[3\u00b3%]/gi, '');
    if (n && n.length === 1 && !k) { return rgFieldHtml(f, n[0]); }
    return /[A-Za-z\u00c0-\u00ff]/.test(k) ? esc(v) : chipHtml(f);   /* words are never thrown away */
  }
  /* try one list: skip a selOnly of another exam when the pasted line is only a placeholder */
  function rgTryList(list, core, loose) {
    var j, m = null, c, ph = rgPhOnly(core);
    for (j = 0; j < list.length; j++) {
      c = list[j];
      if (ph && c.selOnly && !rgPatMine(c)) { continue; }
      if (loose) { try { m = c.re.exec(core); } catch (e) { m = null; } }
      else { m = c.re.exec(core); }
      if (m) { return { c: c, m: m }; }
    }
    return null;
  }
  /* one pasted line (already without decorations) against the bank's patterns: exact first, then the tolerant copies.
     t41u: patterns of the open exam (and TODOS) first, then the other exams; each group keeps lit descending. */
  function rgTry(core) {
    var pats = RG.pats, j, mine, rest, hit;
    if (core.length <= 3) { return null; }
    if (rgPhOnly(core)) { return null; }   /* placeholders are handled in recognizeText, never as another exam's selOnly */
    mine = []; rest = [];
    for (j = 0; j < pats.length; j++) { if (rgPatMine(pats[j])) { mine.push(pats[j]); } else { rest.push(pats[j]); } }
    hit = rgTryList(mine, core, false); if (hit) { return hit; }
    hit = rgTryList(rest, core, false); if (hit) { return hit; }
    pats = RG.loose; mine = []; rest = [];
    for (j = 0; j < pats.length; j++) { if (rgPatMine(pats[j])) { mine.push(pats[j]); } else { rest.push(pats[j]); } }
    hit = rgTryList(mine, core, true); if (hit) { return hit; }
    return rgTryList(rest, core, true);
  }
  /* a pattern found INSIDE a longer pasted line (the pasted layout joined two bank lines): the text before and after stays as it is */
  function rgSpan(line, depth) {
    var pats = RG.pats, j, c, m, sum, k, st, r, pre, post, h;
    if (depth > 3 || line.length < 20) { return null; }
    for (j = 0; j < pats.length; j++) {
      c = pats[j]; if (c.lit < 12) { continue; }
      if (!c.reU) { try { c.reU = new RegExp('(?:^|\\s)' + c.src + '(?=$|[\\s.;:,)])', 'i'); } catch (e) { c.reU = false; } }
      if (!c.reU) { continue; }
      m = c.reU.exec(line); if (!m) { continue; }
      sum = 0; for (k = 1; k < m.length; k++) { sum += String(m[k]).length; }
      st = m.index + m[0].length - sum;
      h = rgHtml(c, [m[0].substring(m[0].length - sum)].concat(m.slice(1)), null, null, ''); if (h === null) { continue; }
      pre = line.substring(0, st); post = line.substring(st + sum);
      return (pre ? (rgSpan(pre, depth + 1) || esc(pre)) : '') + h + (post ? (rgSpan(post, depth + 1) || esc(post)) : '');
    }
    return null;
  }
  /* text -> html of line divs, or null when no line was recognized */
  function recognizeText(text) {
    var pats = rgPats(), ls = String(text).replace(/\r\n?/g, '\n').split('\n'), out = [], hit = 0, i, j, k, l, b, core, ck, op, dc, r, h, one = [], used, jt, brks, ds, q, o1, okp, nx;
    if ((!pats.length && !RG.crit.length) || ls.length < 1) { return null; }
    for (i = 0; i < ls.length; i++) {   /* pass 1: every line on its own */
      l = ls[i]; b = RG_IND.exec(l); core = l.substring(b[0].length).replace(/\s+$/, ''); dc = rgDeco(core);
      if (rgPhOnly(dc.t) || rgPhOnly(core)) {   /* t41u: "escolher" uses only the open exam's unique selOnly; ___ / * / __,_ stay text */
        h = rgPhHtml(dc.t); if (h === null) { h = rgPhHtml(core); }
      } else {
        r = rgTry(dc.t); h = r ? rgHtml(r.c, r.m, dc.d, null, '') : null;
        if (h === null && dc.d.length) { dc = { t: core, d: [] }; r = rgTry(core); h = r ? rgHtml(r.c, r.m, null, null, '') : null; }   /* the bank line itself has "(p5)" etc. */
      }
      one.push({ b: b, core: core, dc: dc, h: h, ck: rgIsCrit(l), tail: /\s+$/.exec(l) && core ? /\s+$/.exec(l)[0] : '' });
    }
    for (i = 0; i < ls.length; i++) {
      l = ls[i]; o1 = one[i]; op = o1.ck ? '<div class="crit">' : '<div>';
      if (o1.h === null && o1.core.length > 3 && !o1.ck && !rgPhOnly(o1.core) && !rgPhOnly(o1.dc.t)) {
        /* pass 2: the pasted layout split one bank line over 2-3 lines: try them joined */
        used = 0;
        for (k = 1; k <= 2 && !used && i + k < ls.length; k++) {
          ds = []; for (q = 0; q < o1.dc.d.length; q++) { ds.push({ off: o1.dc.d[q].off, txt: o1.dc.d[q].txt, cls: o1.dc.d[q].cls }); }
          brks = []; brks.pre = []; jt = o1.dc.t; okp = true;
          for (j = 1; j <= k; j++) {
            nx = one[i + j];
            if (nx.h !== null || !nx.core || nx.ck || rgPhOnly(nx.core) || rgPhOnly(nx.dc.t)) { okp = false; break; }
            brks.push(jt.length); brks.pre.push(rgPre(nx.b)); jt += ' ';
            for (q = 0; q < nx.dc.d.length; q++) { ds.push({ off: jt.length + nx.dc.d[q].off, txt: nx.dc.d[q].txt, cls: nx.dc.d[q].cls }); }
            jt += nx.dc.t;
          }
          if (!okp) { break; }
          r = rgTry(jt); if (!r || r.c.isLoose) { continue; }
          brks.done = {}; ck = rgIsCrit(jt); op = ck ? '<div class="crit">' : '<div>';
          h = rgHtml(r.c, r.m, ds, brks, op);
          if (h !== null) { out.push(op + esc(rgPre(o1.b)) + h + esc(one[i + k].tail) + '</div>'); hit += 1 + k; if (ck) { hit++; } i += k; used = 1; }
        }
        if (used) { continue; }
      }
      if (o1.h === null && o1.core.length >= 20) {   /* pass 3: a bank line inside a longer pasted line */
        h = o1.dc.d.length ? null : rgSpan(o1.core, 0);
        if (h) { hit++; out.push(op + esc(rgPre(o1.b)) + h + esc(o1.tail) + '</div>'); continue; }
      }
      if (o1.ck) { hit++; }
      if (o1.h !== null) { hit++; out.push(op + esc(rgPre(o1.b)) + o1.h + esc(o1.tail) + '</div>'); }
      else { out.push(op + (l ? esc(l) : '<br>') + '</div>'); }
    }
    return hit ? { html: out.join(''), hits: hit, lines: ls.length } : null;
  }
  R(function () {
    on(editor, 'paste', function (e) {
      var t = null;
      if (e.clipboardData && e.clipboardData.getData) { t = e.clipboardData.getData('text/plain'); }
      else if (window.clipboardData) { t = window.clipboardData.getData('Text'); }
      if (t === null || t === undefined) { return; }
      e.preventDefault();
      var pw = window.getSelection().rangeCount ? wholeField(window.getSelection().getRangeAt(0)) : null; if (pw && !pw.one) { fieldInner(pw.f); }
      /* t40u: caret or selection inside a field: paste stays in the field (wholeField alone misses a caret in a field with 2+ chars) */
      var inFld = !!pw, selP = window.getSelection(), rp, np, kp;
      if (!inFld && selP && selP.rangeCount) {
        rp = selP.getRangeAt(0);
        for (kp = 0; kp < 2 && !inFld; kp++) {
          np = kp ? rp.endContainer : rp.startContainer;
          if (np && np.nodeType === 3) { np = np.parentNode; }
          while (np && np !== editor) {
            if (np.nodeType === 1 && np.className && (' ' + String(np.className) + ' ').indexOf(' fld ') >= 0) { inFld = true; break; }
            np = np.parentNode;
          }
        }
      }
      /* C6e/t40u: pasted bank lines (a whole report, or a single line with or without a trailing newline), outside a field,
         come back with their fields and the critical mark. Common text that is not a bank line stays plain (recognizeText = null).
         Empty placeholders (___ / __,_ / escolher) become empty chips, so the calculators can fill them at once. */
      var normT = String(t).replace(/\r\n?/g, '\n'), body = normT.replace(/\n+$/, ''), rec = body.indexOf('\n') < 0 ? body : t;
      var rg = !inFld ? recognizeText(rec) : null;
      function pasteRecognized() {
        var ub = edHtml(), ubt = edText(); saveRange();
        insertBlock(rg.html);
        if (window.UFTirads && UFTirads.runTxt) { UFTirads.runTxt(); }
        if (window.UFCalcBio && UFCalcBio.run) { UFCalcBio.run(); }
        if (window.UFCalcVol && UFCalcVol.run) { UFCalcVol.run(); }
        if (window.UFCalcDop && UFCalcDop.run) { UFCalcDop.run(); }
        S.insStack.push({ before: ub, beforeText: ubt, after: edHtml(), afterText: edText() }); S.insRedo = [];
        afterChange(true);
      }
      if (rg && UI.histGroup && !rg.grouped) {   /* t30u: colagem reconhecida = um passo de Desfazer */
        rg.grouped = true; UI.histGroup(pasteRecognized);
        return;
      }
      if (rg) { pasteRecognized(); return; }
      if (!exec('insertText', t)) {
        var sel = window.getSelection(); if (!sel.rangeCount) { return; }
        var r = sel.getRangeAt(0); r.deleteContents(); var tn = document.createTextNode(t); r.insertNode(tn);
        r.setStartAfter(tn); r.collapse(true); setRange(r);
      }
      afterChange(false);
    });
  });
  /* copy/cut out of the report is blocked (critical-line review must not be bypassed): only the Copiar button copies */
  R(function () {
    COPY_MSG = 'Para copiar o laudo use o botão Copiar.';
  });
  function selInEditor() {
    var sel = window.getSelection ? window.getSelection() : null;
    if (!sel || !sel.rangeCount) { return false; }
    var r = sel.getRangeAt(0);
    return editor.contains(r.startContainer) || editor.contains(r.endContainer) || r.commonAncestorContainer === editor;
  }
  function blockCopy(e) {
    if (!S.settings.blockCopy) { return; }
    if (e.target !== editor && !editor.contains(e.target) && !selInEditor()) { return; }
    if (e.preventDefault) { e.preventDefault(); } e.returnValue = false;
    if (e.clipboardData && e.clipboardData.setData) { try { e.clipboardData.setData('text/plain', ''); } catch (x) {} }
    toast(COPY_MSG);
    return false;
  }
  R(function () {
    on(document, 'copy', blockCopy);
    on(document, 'cut', blockCopy);
    /* drag: never carries text out of the report. With dragInReport on, a drag inside the report moves the
       selection (done by the app itself: the drag payload is emptied, so a drop elsewhere receives nothing). */
    dragSrc = null;
  });
  function stopEv(e) { if (e.preventDefault) { e.preventDefault(); } e.returnValue = false; return false; }
  function caretAt(x, y) {
    if (document.caretRangeFromPoint) { return document.caretRangeFromPoint(x, y); }
    if (document.caretPositionFromPoint) { var cp = document.caretPositionFromPoint(x, y); if (!cp) { return null; } var r = document.createRange(); r.setStart(cp.offsetNode, cp.offset); r.collapse(true); return r; }
    return null;
  }
  R(function () {
    nativeDrag = false;
    on(editor, 'dragstart', function (e) {
      var sel = window.getSelection();
      nativeDrag = false;
      if (!S.settings.blockCopy) { dragSrc = null; nativeDrag = true; return; }   /* blocking off: normal browser drag (in and out) */
      if (!S.settings.dragInReport || !(document.caretRangeFromPoint || document.caretPositionFromPoint) || !sel.rangeCount || sel.getRangeAt(0).collapsed) { dragSrc = null; return stopEv(e); }
      dragSrc = sel.getRangeAt(0).cloneRange();
      var dt = e.dataTransfer;
      try { dt.clearData(); } catch (x1) {}
      try { dt.setData('text/x-uf-move', '1'); } catch (x2) { try { dt.setData('Text', ''); } catch (x3) {} }
      try { dt.effectAllowed = 'move'; } catch (x4) {}
    });
    on(document, 'dragend', function () { dragSrc = null; nativeDrag = false; });
  });
  /* blocking off + internal drag off: a drag that started in the report may not be dropped back into it */
  function nativeGuard(e) { if (nativeDrag && !S.settings.dragInReport && (editor.contains(e.target) || e.target === editor)) { try { e.dataTransfer.dropEffect = 'none'; } catch (x) {} return stopEv(e); } }
  R(function () {
    on(editor, 'dragover', nativeGuard); on(editor, 'drop', nativeGuard);
  });
  function dragOver(e) {
    if (!dragSrc) { return; }
    var inside = editor.contains(e.target) || e.target === editor;
    try { e.dataTransfer.dropEffect = inside ? 'move' : 'none'; } catch (x) {}
    if (inside) { stopEv(e); }   /* the report accepts our own (empty-payload) move */
  }
  R(function () {
    on(document, 'dragover', dragOver, true);
    on(document, 'dragenter', dragOver, true);
    on(document, 'drop', function (e) {
      if (!dragSrc) { return; }
      var src = dragSrc; dragSrc = null;
      stopEv(e);
      if (!editor.contains(e.target) && e.target !== editor) { return; }
      var dr = caretAt(e.clientX, e.clientY);
      if (!dr || !editor.contains(dr.startContainer)) { return; }
      if (src.compareBoundaryPoints(Range.START_TO_START, dr) <= 0 && src.compareBoundaryPoints(Range.END_TO_END, dr) >= 0) { return; }   /* dropped onto itself */
      var html = (function () { var d = document.createElement('div'); d.appendChild(src.cloneContents()); return d.innerHTML; })();
      var mk = document.createElement('span'); mk.id = 'ufDropMk'; dr.insertNode(mk);
      focusEditor(); setRange(src); exec('delete');
      mk = $('ufDropMk'); if (!mk) { afterChange(false); return; }
      var r = document.createRange(); r.setStartBefore(mk); r.collapse(true); mk.parentNode.removeChild(mk); setRange(r);
      if (!exec('insertHTML', html)) { var tmp = document.createElement('div'), f = document.createDocumentFragment(); tmp.innerHTML = html; while (tmp.firstChild) { f.appendChild(tmp.firstChild); } r.insertNode(f); }
      saveRange(); afterChange(false);
    }, true);
    on(editor, 'keydown', function (e) {
      var k = e.keyCode, c = e.ctrlKey || e.metaKey;
      if (!S.settings.blockCopy) { return; }
      if ((c && !e.shiftKey && !e.altKey && (k === 67 || k === 88)) || (c && k === 45) || (e.shiftKey && !c && k === 46)) {
        e.preventDefault(); toast(COPY_MSG);
      }
    });
    tbs = qsa(document, '.tb[data-cmd]');   /* C6e: formatting buttons live above the report */
    for (ti = 0; ti < tbs.length; ti++) {
      on(tbs[ti], 'mousedown', function (e) { e.preventDefault(); });
      on(tbs[ti], 'click', function () {
        var cmd = this.getAttribute('data-cmd');
        if (cmd === 'undo' && !S.lastChoice && !S.lastRemoval && S.insStack.length && undoInsert(false)) { return; }
        if (cmd === 'undo' && S.lastRemoval) { undoRemoval(); return; }
        if (cmd === 'redo' && S.insRedo.length && undoInsert(true)) { return; }
        restoreRange(); exec(cmd); saveRange(); afterChange(false);
      });
    }
    on($('btnCritCount'), 'click', jumpNextCrit);
    on($('btnFieldCount'), 'click', function () { editor.focus(); nextField(false); });
    on($('btnClear'), 'click', function () {
      var m = loadedModel();
      if (m) {
        confirmModal('Limpar laudo', 'Voltar ao modelo "' + m.name + '" do zero? O texto digitado sai. (Ctrl+Z desfaz)', 'Limpar', function () {
          useModel(m, true);
        }, true);
        return;
      }
      confirmModal('Limpar laudo', 'Apagar todo o texto do laudo? (Ctrl+Z desfaz)', 'Limpar', function () {
        var wipe = function () {
          clearRepMarks(); editor.focus(); exec('selectAll'); exec('delete');
          if (trim(lineText(editor)) !== '') { editor.innerHTML = ''; }
          ensureNotEmpty(); S.activeModelId = null; renderNav(); afterChange(true);
        };
        if (UI.histGroup) { UI.histGroup(wipe); } else { wipe(); }
      }, true);
    });
  });

  return function () {   /* liga os nomes de outros arquivos (antes de rodar qualquer parte) */
    $ = UI.$; on = UI.on; esc = UI.esc; qsa = UI.qsa; trim = UI.trim; toast = UI.toast; S = UI.S; foldKeep = UI.foldKeep;
    editor = UI.editor; confirmModal = UI.confirmModal; chipHtml = UI.chipHtml; textLines = UI.textLines;
    lineText = UI.lineText; saveRange = UI.saveRange; setRange = UI.setRange; focusEditor = UI.focusEditor;
    restoreRange = UI.restoreRange; exec = UI.exec; ensureNotEmpty = UI.ensureNotEmpty;
    insertBlock = UI.insertBlock; undoRemoval = UI.undoRemoval; afterChange = UI.afterChange;
    jumpNextCrit = UI.jumpNextCrit; nextField = UI.nextField; multiChipHtml = UI.multiChipHtml;
    normalize = UI.normalize; clearRepMarks = UI.clearRepMarks; loadedModel = UI.loadedModel;
    renderNav = UI.renderNav; edText = UI.edText; edHtml = UI.edHtml; undoInsert = UI.undoInsert;
    useModel = UI.useModel; wholeField = UI.wholeField; fieldInner = UI.fieldInner;
  };
});
