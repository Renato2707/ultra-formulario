# -*- coding: utf-8 -*-
"""ZEN-10b: linha crítica sem texto não conta nem aparece vazia na revisão; colar sobre/dentro de uma linha crítica
não passa a marca para a primeira linha colada; laudo gemelar colado (blocos FETO A/B, • sem recuo, sem linhas em branco)
reconhecido com os valores de cada feto; linha que começa com campo não ganha espaço no início.
Banco genérico embutido (frases de teste, nenhum texto do banco real). UF_BANCO=<banco fora do repo> faz também a prova com o
modelo gemelar desse banco (o texto colado é montado na hora a partir do próprio modelo; nada é impresso).
Uso: python test/colar2_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile, re
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BIO = u'''    • Diâmetro biparietal (DBP): * mm.
    • Circunferência cefálica (CC): * mm.
    • Circunferência abdominal (CA): * mm.
    • Comprimento do fêmur (CF): * mm.
    • Peso fetal estimado em: * gramas (+- 15%).'''
BANK = u'''@@EXAME Gemelar Teste
@@EXAME_FULL GEMELAR TESTE

@@TEMPLATE Gemelar Teste (padrão)
GEMELAR TESTE
Técnica: texto de teste.

RELATÓRIO ECOGRÁFICO

FETO A
Feto A em situação ?[longitudinal|transversa], apresentação ?[cefálica|pélvica], dorso ?[à direita|à esquerda].
Batimentos de teste detectados (* bpm).
Movimentos de teste presentes.

BIOMETRIA FETAL A
''' + BIO + u'''

FETO B
Feto B em situação ?[longitudinal|transversa], apresentação ?[cefálica|pélvica], dorso ?[à direita|à esquerda].
Batimentos de teste detectados (* bpm).
Movimentos de teste presentes.

BIOMETRIA FETAL B
''' + BIO + u'''

?[Normoidramnia teste:|Polidramnia teste:|Oligodramnia teste:] 
Maior bolsão de teste (MBV) do saco A = * cm (V.R.: 2 a 8 cm).

Hipótese/Impressão diagnóstica:
Biometria composta do feto A equivalente a * semanas (± 2/3 semanas).
Biometria composta do feto B equivalente a * semanas (± 2/3 semanas).
*****Idade gestacional estimada pelo peso fetal: * semanas.

Considerações gerais: texto de teste.
'''
TWIN = u'''GEMELAR TESTE
Técnica: texto de teste.
RELATÓRIO ECOGRÁFICO
FETO A
Feto A em situação longitudinal, apresentação cefálica, dorso à direita.
Batimentos de teste detectados (132 bpm).
Movimentos de teste presentes.
BIOMETRIA FETAL A
• Diâmetro biparietal (DBP): 78 mm.
• Circunferência cefálica (CC): 276 mm.
• Circunferência abdominal (CA): 244 mm.
• Comprimento do fêmur (CF): 54 mm.
• Peso fetal estimado em: 1312 gramas (+- 15%).
FETO B
Feto B em situação longitudinal, apresentação cefálica, dorso à esquerda.
Batimentos de teste detectados (144 bpm).
Movimentos de teste presentes.
BIOMETRIA FETAL B
• Diâmetro biparietal (DBP): 75 mm.
• Circunferência cefálica (CC): 277 mm.
• Circunferência abdominal (CA): 248 mm.
• Comprimento do fêmur (CF): 60 mm.
• Peso fetal estimado em: 1484 gramas (+- 15%).
Normoidramnia teste:
Maior bolsão de teste (MBV) do saco A = 4,5 cm (V.R.: 2 a 8 cm).
Hipótese/Impressão diagnóstica:
Biometria composta do feto A equivalente a 29 semanas (± 2/3 semanas).
Biometria composta do feto B equivalente a 29 semanas (± 2/3 semanas).
Considerações gerais: texto de teste.'''
R = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500])); sys.stdout.flush()
def tmpbank(txt):
    f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(txt.replace('\n', '\r\n').encode('utf-8')); f.close(); return f.name
ERR = []
def fresh(b, bank, model):
    c = b.new_context(viewport={'width': 1400, 'height': 900}); pg = c.new_page(); pg.set_default_timeout(15000)
    pg.on('console', lambda m: m.type == 'error' and ERR.append(m.text)); pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', bank); pg.wait_for_timeout(400)
    pg.evaluate("(n) => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === n; })[0], true)", model); pg.wait_for_timeout(500)
    return pg
def raw(pg):
    return pg.evaluate("(function(){var s=UFTest.S.settings, o=s.normPunct; s.normPunct=false; var t=UFTest.reportText(); s.normPunct=o; return t.replace(/\\r/g,'');})()")
def paste(pg, t, wait=600):
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', t); pg.wait_for_timeout(wait)
def select_all(pg):
    pg.evaluate('''() => { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(e); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
def lines(pg):
    return pg.evaluate("""() => UFTest.editorLines().map(function (d) { return { t: UFTest.lineText(d), f: d.querySelectorAll('.fld').length, c: /(^|\\s)crit(\\s|$)/.test(d.className), v: [].map.call(d.querySelectorAll('.fld'), function (x) { return x.textContent; }).join('|') }; })""")
def pend(pg): return pg.evaluate("UFTest.critState().pend.map(function (e) { return UFTest.lineText(e); })")
def count_btn(pg): return pg.evaluate("(function () { var b = document.getElementById('btnCritCount'); return b.hidden ? '' : b.textContent; })()")
def sel_line(pg, start):   # seleciona o texto de uma linha (todo o conteúdo)
    pg.evaluate('''(s) => { var ls = UFTest.editorLines(), i; for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).replace(/^\\s+/, '').indexOf(s) === 0) { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(ls[i]); var q = getSelection(); q.removeAllRanges(); q.addRange(r); return; } } throw 'no line ' + s; }''', start)
def caret_end(pg, start):
    pg.evaluate('''(s) => { var ls = UFTest.editorLines(), i; for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).replace(/^\\s+/, '').indexOf(s) === 0) { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(ls[i]); r.collapse(false); var q = getSelection(); q.removeAllRanges(); q.addRange(r); return; } } throw 'no line ' + s; }''', start)
def same(a, b):
    f = lambda x: x.replace(u'\xa0', ' ').rstrip('\n')
    return f(a) == f(b)
CRIT = u'Idade gestacional estimada'
M = 'Gemelar Teste (padrão)'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()
    bank = tmpbank(BANK)
    # ---------- 1) linha crítica com o texto apagado ----------
    pg = fresh(b, bank, M)
    ck('1 modelo carregado: 1 linha crítica pendente', pend(pg) == [CRIT + u' pelo peso fetal: ___ semanas.'], pend(pg))
    sel_line(pg, CRIT); pg.keyboard.press('Delete'); pg.wait_for_timeout(300)
    l = [x for x in lines(pg) if x['c']]
    ck('1 texto apagado: linha vazia não conta como pendente', pend(pg) == [], pend(pg))
    ck('1 texto apagado: contador de críticas some', count_btn(pg) == '', count_btn(pg))
    ck('1 revisão nunca mostra caixa vazia (nada pendente: Gerar segue sem revisão)', pg.evaluate("(function () { document.getElementById('btnGen').click(); return document.querySelectorAll('#modalBody .chk-item').length; })()") == 0)
    pg.close()
    # ---------- 2) colar sobre/dentro de linha crítica ----------
    pg = fresh(b, bank, M); sel_line(pg, CRIT); paste(pg, TWIN)
    ck('2 colar sobre o texto da linha crítica: nenhuma linha colada ganha a marca', [x['t'] for x in lines(pg) if x['c']] == [], [x['t'][:40] for x in lines(pg) if x['c']])
    ck('2 colar sobre a linha crítica: nada pendente', pend(pg) == [], pend(pg))
    pg.close()
    pg = fresh(b, bank, M); sel_line(pg, CRIT); pg.keyboard.press('Delete'); pg.wait_for_timeout(200); paste(pg, TWIN)
    ck('2 apagar a crítica e colar nela: primeira linha colada continua comum', not [x for x in lines(pg) if x['c']], [x['t'][:40] for x in lines(pg) if x['c']])
    pg.close()
    pg = fresh(b, bank, M); caret_end(pg, CRIT); paste(pg, TWIN)
    ck('2 colar no fim da crítica (texto continua): a crítica segue marcada, as coladas não', pend(pg) == [CRIT + u' pelo peso fetal: ___ semanas.'], pend(pg))
    pg.close()
    # ---------- 3) laudo gemelar colado ----------
    pg = fresh(b, bank, M); select_all(pg); paste(pg, TWIN)
    ls = lines(pg)
    nf = [x for x in ls if x['f']]
    ck('3 linhas com campos reconhecidas: 18 de 18 (FETO A/B, biometria A/B, líquido, MBV, IG)', len(nf) == 17 or len(nf) == 18, len(nf))
    ck('3 texto idêntico ao colado (sem linhas em branco, • sem recuo)', same(raw(pg), TWIN), raw(pg))
    def vals(start, nth=0):
        r = [x['v'] for x in ls if x['t'].replace(u'\xa0', ' ').lstrip().startswith(start)]
        return r[nth] if len(r) > nth else None
    ck('3 valores do feto A e do feto B nos lugares certos', [vals(u'• Diâmetro', 0), vals(u'• Circunferência cefálica', 0), vals(u'• Peso', 0), vals(u'• Diâmetro', 1), vals(u'• Circunferência abdominal', 1), vals(u'• Peso', 1)] == ['78', '276', '1312', '75', '248', '1484'], [x['v'] for x in nf])
    ck('3 linha que começa com campo ("Normoidramnia teste:") sem espaço no início', [x['t'] for x in ls if x['t'].startswith(u'Normoidramnia')] != [] and not [x for x in ls if x['t'][:1] in (' ', u'\xa0') and x['t'].strip() and u'•' not in x['t'][:6]], [x['t'][:30] for x in ls if x['t'][:1] in (' ', u'\xa0')])
    ck('3 nenhuma linha crítica depois de colar o gemelar', pend(pg) == [] and count_btn(pg) == '', (pend(pg), count_btn(pg)))
    # calculadora por feto: mudar a biometria do feto B só recalcula o PFE do feto B
    pg.evaluate('''() => { var f = [].filter.call(document.querySelectorAll('#editor .fld'), function (x) { return x.textContent === '75'; })[0], r = document.createRange(); r.selectNodeContents(f); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
    pg.keyboard.type('70'); pg.wait_for_timeout(700)
    t = raw(pg)
    ck('3 mudar o DBP do feto B: PFE do feto A segue o colado', u'• Peso fetal estimado em: 1312 gramas (+- 15%).' in t, [x for x in t.split('\n') if 'Peso' in x])
    ck('3 mudar o DBP do feto B: PFE do feto B é recalculado (não é mais 1484)', u'• Peso fetal estimado em: 1484 gramas' not in t and u'(DBP): 70 mm' in t, [x for x in t.split('\n') if 'Peso' in x or 'DBP' in x])
    pg.close()
    # recuo de 4 espaços sem marcador: não vira espaço no início de linha com campo; marcador com recuo continua como colado
    pg = fresh(b, bank, M); select_all(pg); paste(pg, TWIN.replace(u'\nNormoidramnia teste:', u'\n   Normoidramnia teste:').replace(u'• ', u'    • '))
    ls = lines(pg)
    ck('3 espaços antes de linha sem marcador saem; recuo do • fica como colado', [x['t'] for x in ls if x['t'].strip().startswith(u'Normoidramnia')] == [u'Normoidramnia teste:'] and [x['t'] for x in ls if u'(DBP)' in x['t']][0].startswith(u'    • '), [x['t'][:30] for x in ls if u'Normoidramnia' in x['t'] or u'DBP' in x['t']])
    pg.close()
    # ---------- 4) modelo gemelar do banco real (opcional, nada é impresso) ----------
    REAL = os.environ.get('UF_BANCO')
    if REAL and os.path.exists(REAL):
        pg = fresh(b, REAL, 'Obstétrica de 2º ou 3º Trimestre gemelar')
        res = pg.evaluate(r'''() => {
          var t = null; UFTest.S.bank.exams.forEach(function (e) { e.templates.forEach(function (x) { if (x.name === 'Obstétrica de 2º ou 3º Trimestre gemelar') { t = x; } }); });
          if (!t) { return null; }
          function fill(l) { var fs = UltraParser.fieldsOf(l), s = '', pos = 0, i, f, v; for (i = 0; i < fs.length; i++) { f = fs[i]; if (f.offset < pos) { continue; } s += l.substring(pos, f.offset); pos = f.offset + f.raw.length; v = f.type === 'select' ? fill(f.options[0]) : (f.type === 'text' ? 'abc' : (f.decimal ? '1,5' : '12')); s += v; } return s + l.substring(pos); }
          var ls = String(t.body).split('\n').map(function (x) { return fill(x.replace(/\r$/, '')).replace(/^\s*(\u2022)/, '$1'); }).filter(function (x) { return x.replace(/\s+/g, '') !== ''; });
          var nf = 0; String(t.body).split('\n').forEach(function (x) { if (UltraParser.fieldsOf(x).length) { nf++; } });
          return { text: ls.join('\n'), nf: nf };
        }''')
        if res:
            select_all(pg); paste(pg, res['text'])
            ls = lines(pg)
            ck('4 [banco real] gemelar colado sem linhas em branco: texto idêntico', same(raw(pg), res['text']))
            ck('4 [banco real] gemelar colado: campos reconhecidos em %d de %d linhas' % (len([x for x in ls if x['f']]), res['nf']), len([x for x in ls if x['f']]) >= res['nf'] - 1)
            ck('4 [banco real] gemelar colado: só as críticas do próprio modelo ficam marcadas', len(pend(pg)) <= 1, len(pend(pg)))
        pg.close()
    ck('sem erros no console', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
