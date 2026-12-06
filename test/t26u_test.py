# -*- coding: utf-8 -*-
"""t26u: (1) editar o parágrafo de uma frase não some com a hipótese; (2) com pesquisa digitada, os grupos com resultado
ficam abertos (clique fora só recolhe sem pesquisa; limpar recolhe); (3) banco com títulos em "Inicial maiúscula"
funciona igual ao banco antigo em MAIÚSCULAS (colocação, reconhecimento ao colar laudo antigo).
Banco genérico embutido (frases de teste, nada do banco real). Eventos reais de mouse/teclado no Chromium.
Uso: python test/t26u_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
CAPS = u'''@@EXAME Exame Teste
@@EXAME_FULL EXAME TESTE COMPLETO
@@TEMPLATE Exame Teste (padrão)
EXAME TESTE COMPLETO
Técnica: texto genérico.

RELATÓRIO:

FÍGADO: de teste com aspecto habitual, medindo * cm.

BAÇO: de teste, medindo * cm.

HIPÓTESE DIAGNÓSTICA:
Exame de teste dentro da normalidade.

##SECTION FIGADO

Esteatose [Esteatose hepática de teste.]:
Fígado com ecogenicidade aumentada de teste, compatível com infiltração gordurosa.

##SECTION BAÇO

Baço acessório [Baço acessório de teste.]:
Nódulo esplênico acessório de teste, medindo * cm.

##SECTION OUTROS ACHADOS

Achado alfa:
Linha alfa de teste.

Achado beta:
Linha beta de teste.
'''
MIXED = (CAPS.replace(u'@@EXAME_FULL EXAME TESTE COMPLETO', u'@@EXAME_FULL Exame teste completo').replace(u'\nEXAME TESTE COMPLETO\n', u'\nExame teste completo\n')
         .replace(u'RELATÓRIO:', u'Relatório:').replace(u'FÍGADO:', u'Fígado:').replace(u'BAÇO:', u'Baço:').replace(u'HIPÓTESE DIAGNÓSTICA:', u'Hipótese diagnóstica:')
         .replace(u'##SECTION FIGADO', u'##SECTION Figado').replace(u'##SECTION BAÇO', u'##SECTION Baço').replace(u'##SECTION OUTROS ACHADOS', u'##SECTION Outros achados'))
OLDPASTE = u'''EXAME TESTE COMPLETO
Técnica: texto genérico.

RELATÓRIO:

FÍGADO: de teste com aspecto habitual, medindo 12 cm.

BAÇO: de teste, medindo 9 cm.

HIPÓTESE DIAGNÓSTICA:
Exame de teste dentro da normalidade.'''
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:400])); sys.stdout.flush()
def bankfile(t):
    f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(t.replace('\n', '\r\n').encode('utf-8')); f.close(); return f.name
FC, FM = bankfile(CAPS), bankfile(MIXED)
def fresh(b, fn, w=1400):
    c = b.new_context(viewport={'width': w, 'height': 900}); pg = c.new_page(); pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', fn); pg.wait_for_timeout(300)
    pg.evaluate('UFTest.useModel(UFTest.S.models[0], true)'); pg.wait_for_timeout(300)
    pg.click('#tabFrases'); pg.wait_for_timeout(300); return pg
def ins(pg, title):
    pg.evaluate('''(t) => { var k; for (k in UFTest.S.phraseIndex) { if (UFTest.S.phraseIndex[k].ph.title === t) { UFTest.insertCard(k); return; } } }''', title); pg.wait_for_timeout(400)
def txt(pg): return pg.evaluate("UFTest.reportText().replace(/\\r/g, '')")
def hyp(pg): return 'Esteatose hepática de teste.' in txt(pg)
def word(pg, w):
    return pg.evaluate('''(w) => { var tw = document.createTreeWalker(document.getElementById('editor'), 4, null, false), n; while ((n = tw.nextNode())) { var i = n.data.indexOf(w); if (i >= 0) { n.parentNode.scrollIntoView({ block: 'center' }); var r = document.createRange(); r.setStart(n, i + 1); r.setEnd(n, i + 2); var b = r.getClientRects()[0]; return [b.left + 1, b.top + b.height / 2]; } } return null; }''', w)
def nopen(pg): return pg.evaluate("document.querySelectorAll('#navList .sec.open, #navList .sec[aria-expanded=true], #navList .sec > .card[aria-expanded=true]').length")
def ncards(pg): return pg.evaluate("[].filter.call(document.querySelectorAll('#navList .pcard'), function (e) { return e.offsetHeight > 0; }).length")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()
    # ---------- 1) hipótese continua ao reescrever o parágrafo da frase ----------
    E = u'ecogenicidade'
    cases = [
        ('clique triplo + digitar', lambda pg: (pg.mouse.click(*word(pg, E), click_count=3), pg.keyboard.type(u'Texto novo do parágrafo.'))),
        ('clique triplo + Delete + digitar', lambda pg: (pg.mouse.click(*word(pg, E), click_count=3), pg.keyboard.press('Delete'), pg.keyboard.type(u'Texto novo.'))),
        ('Home, Shift+End, Backspace + digitar', lambda pg: (pg.mouse.click(*word(pg, E)), pg.keyboard.press('Home'), pg.keyboard.press('Shift+End'), pg.keyboard.press('Backspace'), pg.keyboard.type(u'Outro.'))),
        ('digitar no meio', lambda pg: (pg.mouse.click(*word(pg, E)), pg.keyboard.type('xx'))),
        ('Backspace x5', lambda pg: (pg.mouse.click(*word(pg, E)), [pg.keyboard.press('Backspace') for _ in range(5)])),
    ]
    for name, fn in cases:
        pg = fresh(b, FM); ins(pg, 'Esteatose'); h0 = hyp(pg); fn(pg); pg.wait_for_timeout(600)
        ck(u'1 hipótese continua: ' + name, h0 and hyp(pg), txt(pg)); pg.close()
    pg = fresh(b, FM); ins(pg, 'Esteatose')
    pg.mouse.click(*word(pg, E), click_count=3); pg.keyboard.press('Delete'); pg.wait_for_timeout(300)
    pg.mouse.click(*word(pg, u'BAÇO') or word(pg, u'Baço')); pg.wait_for_timeout(500)
    ck(u'1 parágrafo apagado e cursor fora dele: a hipótese sai junto', not hyp(pg), txt(pg)); pg.close()
    pg = fresh(b, FM); ins(pg, 'Esteatose'); pg.keyboard.press('Control+z'); pg.wait_for_timeout(500)
    ck(u'1 desfazer a frase tira a hipótese', not hyp(pg), txt(pg)); pg.close()
    # ---------- 2) pesquisa abre os grupos com resultado ----------
    pg = fresh(b, FM)
    pg.mouse.click(700, 300); pg.wait_for_timeout(250)
    ck(u'2 sem pesquisa, clique fora recolhe tudo', nopen(pg) == 0, nopen(pg))
    pg.fill('#navSearch', 'beta'); pg.wait_for_timeout(400)
    ck(u'2 pesquisa "beta": grupo com o resultado aberto e a frase visível', nopen(pg) >= 1 and ncards(pg) == 1, (nopen(pg), ncards(pg)))
    pg.mouse.click(700, 300); pg.wait_for_timeout(300)
    ck(u'2 clique fora durante a pesquisa não esconde o resultado', ncards(pg) == 1, ncards(pg))
    pg.locator('#navSearch').click(); pg.keyboard.press('End'); pg.keyboard.type('x'); pg.wait_for_timeout(300)
    for _ in range(5): pg.keyboard.press('Backspace')
    pg.wait_for_timeout(300); pg.keyboard.type('alfa'); pg.wait_for_timeout(400)
    ck(u'2 nova pesquisa: resultado à vista', ncards(pg) == 1, ncards(pg))
    pg.click('#navSearchX'); pg.wait_for_timeout(300)
    ck(u'2 limpar a pesquisa recolhe os grupos', nopen(pg) == 0, nopen(pg))
    pg.close()
    # ---------- 3) banco antigo (MAIÚSCULAS) x novo (Inicial maiúscula) ----------
    out = {}
    for tag, fn in (('caps', FC), ('mixed', FM)):
        pg = fresh(b, fn); r = {}
        r['secs'] = pg.evaluate("[].map.call(document.querySelectorAll('#navList .sec'), function (s) { return 1; }).length")
        ins(pg, 'Baço acessório'); t = txt(pg).split('\n')
        r['place'] = [i for i, l in enumerate(t) if u'acessório de teste, medindo' in l]
        r['bhead'] = [i for i, l in enumerate(t) if l.upper().startswith(u'BAÇO:')]
        r['hyp'] = u'Baço acessório de teste.' in txt(pg)
        pg.evaluate('''() => { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(e); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
        pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', OLDPASTE)
        pg.wait_for_timeout(800)
        r['paste'] = pg.evaluate("[].map.call(UFTest.editorLines(), function (d) { return d.querySelectorAll('.fld').length; }).join(',')")
        r['ptext'] = txt(pg).upper()
        out[tag] = r; pg.close()
    c, m = out['caps'], out['mixed']
    ck(u'3 mesmo número de grupos de frases', c['secs'] == m['secs'] and c['secs'] >= 3, (c['secs'], m['secs']))
    ck(u'3 frase do grupo Baço vai para o mesmo lugar nos dois bancos', c['place'] and c['place'] == m['place'] and c['bhead'] == m['bhead'], (c['place'], m['place'], c['bhead'], m['bhead']))
    ck(u'3 hipótese da frase entra nos dois bancos', c['hyp'] and m['hyp'])
    ck(u'3 laudo antigo em MAIÚSCULAS colado: mesmos campos reconhecidos nos dois bancos', c['paste'] == m['paste'] and '12' in m['ptext'] and '9 CM' in m['ptext'], (c['paste'], m['paste']))
    ck('sem erro de página', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
