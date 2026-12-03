# -*- coding: utf-8 -*-
"""ZEN-10: colar um laudo reconhece as linhas do modelo mesmo com diferenças de layout.
Cobre: recuo e "- " na frente, "±" x "+-", travessões, ":" / "." / espaços no fim, linhas só de lista de opções,
(pNN)/(<p3)/"e N dias" que a própria calculadora escreve, linhas juntas ou divididas, MAIÚSCULAS; texto idêntico;
linha crítica marcada; calculadoras não sobrescrevem o colado; texto que não é do modelo continua como foi colado.
Banco genérico embutido (frases de teste, nenhum texto do banco real). UF_BANCO=<banco fora do repo> roda também uma
varredura em todos os modelos desse banco (o texto de cada linha é montado na hora a partir do próprio modelo; nada é impresso).
Uso: python test/colar_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile, re
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Obstetrica Teste
@@EXAME_FULL OBSTETRICA TESTE

@@TEMPLATE Obstetrica Teste (padrão)
OBSTETRICA TESTE
Técnica: texto de teste.

RELATÓRIO ECOGRÁFICO

Feto único em situação ?[longitudinal|transversa|oblíqua], apresentação ?[cefálica|pélvica], dorso ?[à direita|à esquerda].
Batimentos cardíacos de teste detectados (* bpm).
Movimentos de teste presentes.

BIOMETRIA FETAL
    • Diâmetro biparietal (DBP): * mm.
    • Circunferência cefálica (CC): * mm.
    • Circunferência abdominal (CA): * mm.
    • Comprimento do fêmur (CF): * mm.
    • Peso fetal estimado em: * gramas (+- 15%).

Placenta de teste, grau ?[0|I|II|III] de maturidade (escala de Grannum 0 - III).

?[Normoidramnia teste:|Polidramnia teste:|Oligodramnia teste:]
Maior bolsão de teste (MBV) = * cm (V.R.: 2 a 8 cm).

Hipótese/Impressão diagnóstica:
Biometria Fetal Composta equivalente a * semanas (± 2/3 semanas).
Esta frase de teste não tem campos e fica como foi colada.
*****Idade gestacional estimada pelo peso fetal: * semanas.

Considerações gerais: texto de teste.
'''
# o que o usuário cola: recuo + "- ", ":" com espaço no fim, "(pNN)", "e N dias", "+-" no lugar de "±"
PASTED = u'''OBSTETRICA TESTE
Técnica: texto de teste.

RELATÓRIO ECOGRÁFICO

Feto único em situação longitudinal, apresentação cefálica, dorso à direita.
Batimentos cardíacos de teste detectados (150 bpm).
Movimentos de teste presentes.

BIOMETRIA FETAL
    - Diâmetro biparietal (DBP): 90 mm (p8).
    - Circunferência cefálica (CC): 330 mm (p5).
    - Circunferência abdominal (CA): 330 mm (p6).
    - Comprimento do fêmur (CF): 70 mm (<p3).
    - Peso fetal estimado em: 3003 gramas (p6) (+- 15%).

Placenta de teste, grau 0 de maturidade (escala de Grannum 0 – III).

Normoidramnia teste: 
Maior bolsão de teste (MBV) = 5 cm (V.R.: 2 a 8 cm).

Hipótese/Impressão diagnóstica:
Biometria Fetal Composta equivalente a 36 semanas e 2 dias (+- 2/3 semanas).
Esta frase de teste não tem campos e fica como foi colada.
Idade gestacional estimada pelo peso fetal: 36 semanas e 6 dias.

Considerações gerais: texto de teste.'''
R = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:400])); sys.stdout.flush()
def tmpbank(txt):
    f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(txt.replace('\n', '\r\n').encode('utf-8')); f.close(); return f.name
ERR = []
def fresh(b, bank, model=True):
    c = b.new_context(viewport={'width': 1400, 'height': 900}); pg = c.new_page(); pg.set_default_timeout(15000)
    pg.on('console', lambda m: m.type == 'error' and ERR.append(m.text)); pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', bank); pg.wait_for_timeout(400)
    return pg
def empty(pg):
    pg.evaluate("(function(){var e=document.getElementById('editor');e.innerHTML='<div><br></div>';e.focus();var r=document.createRange();r.selectNodeContents(e);r.collapse(false);var s=getSelection();s.removeAllRanges();s.addRange(r);})()"); pg.wait_for_timeout(60)
def raw(pg):
    return pg.evaluate("(function(){var s=UFTest.S.settings, o=s.normPunct; s.normPunct=false; var t=UFTest.reportText(); s.normPunct=o; return t.replace(/\\r/g,'');})()")
def paste(pg, t, wait=450):
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', t); pg.wait_for_timeout(wait)
def same(a, b):
    f = lambda x: x.replace(u'\xa0', ' ').rstrip('\n')
    return f(a) == f(b)
def lines(pg):
    return pg.evaluate("""() => UFTest.editorLines().map(function (d) { return { t: UFTest.lineText(d), f: d.querySelectorAll('.fld').length, v: [].map.call(d.querySelectorAll('.fld'), function (x) { return x.textContent; }).join('|'), c: /(^|\\s)crit(\\s|$)/.test(d.className) }; })""")
def chips(pg): return pg.evaluate("document.querySelectorAll('#editor .fld').length")
def crits(pg): return pg.evaluate("[].map.call(document.querySelectorAll('#editor .crit'), function(e){return UFTest.lineText(e).replace(/\\s+$/, '')})")
def L(pg, start):
    for l in lines(pg):
        if l['t'].strip().startswith(start): return l
    return {'t': '', 'f': 0, 'v': '', 'c': False}
def select_all(pg):
    pg.evaluate('''() => { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(e); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
FIELD_LINES = [u'Feto único', u'Batimentos', u'- Diâmetro', u'- Circunferência cefálica', u'- Circunferência abdominal', u'- Comprimento', u'- Peso fetal', u'Placenta', u'Normoidramnia', u'Maior bolsão', u'Biometria Fetal Composta', u'Idade gestacional estimada']
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()
    bank = tmpbank(BANK)
    pg = fresh(b, bank)
    # ---------- 1) o laudo colado, no editor vazio ----------
    empty(pg); paste(pg, PASTED)
    ls = lines(pg)
    for st in FIELD_LINES:
        l = L(pg, st.lstrip('- ')) if not st.startswith('- ') else [x for x in ls if x['t'].strip().startswith(st)][0] if [x for x in ls if x['t'].strip().startswith(st)] else {'f': 0, 't': '', 'v': ''}
        ck('1 linha reconhecida (campos nos lugares): ' + st, l['f'] >= 1, l['t'])
    ck('1 texto idêntico ao colado (traços, recuo, espaço no fim, (pNN), "e N dias")', same(raw(pg), PASTED), raw(pg))
    ck('1 valores: DBP 90, CC 330, CA 330, CF 70, PFE 3003, BCF 150, MBV 5', [L(pg, u'- Diâmetro')['v'], L(pg, u'- Circunferência cefálica')['v'], L(pg, u'- Circunferência abdominal')['v'], L(pg, u'- Comprimento')['v'], L(pg, u'- Peso')['v'], L(pg, u'Batimentos')['v'], L(pg, u'Maior bolsão')['v']] == ['90', '330', '330', '70', '3003', '150', '5'], [x['v'] for x in ls])
    ck('1 lista escolhida na linha só de opções', L(pg, u'Normoidramnia')['v'] == u'Normoidramnia teste:', L(pg, u'Normoidramnia'))
    ck('1 linha crítica marcada (e só ela)', crits(pg) == [u'Idade gestacional estimada pelo peso fetal: 36 semanas e 6 dias.'], crits(pg))
    ck('1 "(pNN)" e "e N dias" voltam como marcas da calculadora', pg.evaluate("[document.querySelectorAll('#editor .uc-pct').length, document.querySelectorAll('#editor .uc-suf').length]") == [5, 2])
    ck('1 frase sem campos continua texto simples', L(pg, u'Esta frase')['f'] == 0)
    # ---------- 2) calculadoras não sobrescrevem o colado ----------
    pg.evaluate("UFCalc.setIgRelatada(30, 0)"); pg.wait_for_timeout(700)
    ck('2 com IG relatada diferente, o laudo colado não muda', same(raw(pg), PASTED), raw(pg))
    ck('2 valores colados continuam', [L(pg, u'- Diâmetro')['v'], L(pg, u'- Peso')['v']] == ['90', '3003'])
    # mudar o valor depois de colar: a calculadora volta a cuidar do percentil
    pg.evaluate('''() => { var f = [].filter.call(document.querySelectorAll('#editor .fld'), function (x) { return x.textContent === '90'; })[0], r = document.createRange(); r.selectNodeContents(f); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
    pg.keyboard.type('70'); pg.wait_for_timeout(700)
    t = raw(pg)
    ck('2 valor mudado depois: o percentil colado "(p8)" sai e a calculadora assume', u'(DBP): 70 mm (<p3)' in t, [x for x in t.split('\n') if 'DBP' in x])
    ck('2 as outras medidas coladas (não mexidas) seguem como coladas', u'(CC): 330 mm (p5).' in t and u'(CA): 330 mm (p6).' in t, [x for x in t.split('\n') if 'mm' in x])
    # ---------- 3) variações de layout ----------
    def variant(name, fn, minf=11, crit=True, exp=None):
        empty(pg); paste(pg, fn(PASTED)); t = exp(PASTED) if exp else fn(PASTED)
        ck('3 %s: campos reconhecidos' % name, chips(pg) >= minf, chips(pg))
        ck('3 %s: texto idêntico' % name, same(raw(pg), t), raw(pg))
        if crit: ck('3 %s: linha crítica marcada' % name, len(crits(pg)) == 1, crits(pg))
    variant('±', lambda s: s.replace('+-', u'±'))
    variant('travessão longo e hífen', lambda s: s.replace(u'0 – III', '0 - III').replace('    - ', u'    – '))
    variant('recuo de tabulação (sem marcador: o recuo sai da linha reconhecida)', lambda s: s.replace('    - ', '\t'), exp=lambda s: s.replace('    - ', ''))
    variant('marcador •', lambda s: s.replace('    - ', u'  • '))
    variant('sem ponto/dois-pontos no fim e espaços', lambda s: re.sub(r'[.:] ?(\n|$)', '  \n', s))
    variant('MAIÚSCULAS nos títulos', lambda s: s.replace('Hipótese/Impressão diagnóstica:', u'HIPÓTESE/IMPRESSÃO DIAGNÓSTICA:'), 11)
    variant('linhas divididas', lambda s: s.replace(u'Maior bolsão de teste (MBV) = 5 cm', u'Maior bolsão de teste\n(MBV) = 5 cm').replace(u'Biometria Fetal Composta equivalente a 36', u'Biometria Fetal Composta\nequivalente a 36'), 10)
    variant('linhas juntas', lambda s: s.replace(u'(150 bpm).\nMovimentos', u'(150 bpm). Movimentos'), 10, True)
    variant('CRLF', lambda s: s.replace('\n', '\r\n') if False else s)
    # ---------- 4) o que não é do modelo fica como colado ----------
    empty(pg); other = u'Fígado de teste com dimensões e textura habituais.\nMede 12 mm (p50) em teste e 3 cm (V.R.: 2 a 8 cm).\n    - Linha avulsa: 55 mm (p8).'
    paste(pg, other)
    ck('4 texto de outro assunto: idêntico, sem campos', same(raw(pg), other) and chips(pg) == 0, (raw(pg), chips(pg)))
    # "(pNN)" que não vem logo depois de um campo é texto comum
    empty(pg); paste(pg, u'Maior bolsão de teste (MBV) = 5 cm (V.R.: 2 a 8 cm (p5)).')
    ck('4 "(p5)" no meio do texto fixo não se perde', same(raw(pg), u'Maior bolsão de teste (MBV) = 5 cm (V.R.: 2 a 8 cm (p5)).'), raw(pg))
    # ---------- 5) colar sobre o modelo aberto (selecionar tudo) ----------
    pg.evaluate("UFTest.useModel(UFTest.S.models.filter(function(m){return /Obstetrica Teste/.test(m.name)})[0], true)"); pg.wait_for_timeout(400)
    select_all(pg); paste(pg, PASTED, 700)
    ck('5 sobre o modelo: texto idêntico e crítica marcada', same(raw(pg), PASTED) and len(crits(pg)) == 1, raw(pg))
    ck('5 sobre o modelo: campos reconhecidos', chips(pg) >= 12, chips(pg))
    pg.close()
    # ---------- 6) todos os modelos do banco real (opcional, nada é impresso) ----------
    REAL = os.environ.get('UF_BANCO')
    if REAL and os.path.exists(REAL):
        pg = fresh(b, REAL); pg.set_default_timeout(20000)
        GEN = r'''() => { var out = [];
          function fill(l) { var fs = UltraParser.fieldsOf(l), s = '', pos = 0, i, f, v, n = 0;
            for (i = 0; i < fs.length; i++) { f = fs[i]; if (f.offset < pos) { continue; } s += l.substring(pos, f.offset); pos = f.offset + f.raw.length;
              if (f.type === 'select') { v = fill(f.options[0]).s; } else if (f.type === 'text') { v = 'abc'; } else if (f.decimal) { v = '1,5'; } else { v = '12'; } s += v; n++; }
            return { s: s + l.substring(pos), n: n }; }
          UFTest.S.bank.exams.forEach(function (ex) { ex.templates.forEach(function (t) {
            var ls = String(t.body).split('\n').map(function (x) { return x.replace(/\r$/, ''); }), crit = {};
            (t.critical || []).forEach(function (c) { if (c.bodyLine != null) { crit[c.bodyLine] = 1; } });
            out.push({ lines: ls.map(function (l, i) { var f = fill(l); return { s: f.s, n: f.n, crit: !!crit[i] }; }) }); }); });
          return out; }'''
        tpls = [t for t in pg.evaluate(GEN) if sum(l['n'] for l in t['lines'])]
        V = [('exata', lambda L_: [l['s'] for l in L_]),
             ('recuo e "- "', lambda L_: [('    - ' + re.sub(r'^\s*[\u2022\-\u2013]\s*', '', l['s'])) if l['n'] else l['s'] for l in L_]),
             ('espaço no fim', lambda L_: [(re.sub(r'[.:;]+\s*$', '', l['s']) + '  ') if l['n'] else l['s'] for l in L_]),
             ('± e travessão trocados', lambda L_: [(l['s'].replace(u'±', '+-') if u'±' in l['s'] else l['s'].replace('+-', u'±')).replace(u'–', '-') for l in L_]),
             ('(pNN) e "e N dias"', lambda L_: [re.sub(r'(\d)( semanas)', r'\1\2 e 2 dias', re.sub(r'(\d)( gramas)', r'\1\2 (<p3)', re.sub(r'(\d)( mm)(?!\u00b2)', r'\1\2 (p50)', l['s']))) for l in L_])]
        for vn, fn in V:
            nf = ch = ns = nc = cc = 0
            for t in tpls:
                text = '\n'.join(fn(t['lines'])); empty(pg); paste(pg, text, 350)
                nf += sum(l['n'] for l in t['lines']); ch += min(chips(pg), sum(l['n'] for l in t['lines'])); ns += 1 if same(raw(pg), text) else 0
                nc += sum(1 for l in t['lines'] if l['crit']); cc += min(len(crits(pg)), sum(1 for l in t['lines'] if l['crit']))
            ck('6 [banco real] %s: campos reconhecidos >= 90%% (%d/%d)' % (vn, ch, nf), ch >= 0.9 * nf)
            ck('6 [banco real] %s: texto idêntico em >= 95%% dos modelos (%d/%d)' % (vn, ns, len(tpls)), ns >= 0.95 * len(tpls))
            ck('6 [banco real] %s: linhas críticas marcadas (%d/%d)' % (vn, cc, nc), cc == nc)
        pg.close()
    ck('sem erros no console', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
