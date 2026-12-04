# -*- coding: utf-8 -*-
"""ZEN-10c: editar depois de colar. As marcas da calculadora (" e 2 dias", " (p50)", " (abaixo do p5)") eram trechos não
editáveis (contenteditable=false): Backspace com o cursor dentro delas não fazia nada e o clique triplo parava nelas.
Agora são texto comum: Backspace/Delete/digitação funcionam, o que o médico editou ou apagou não volta, e o clique triplo
seleciona a linha inteira (também com uma escolha ainda não feita na linha). O bloco de assinatura (3 linhas) entra como
texto comum sem atrapalhar o reconhecimento.
Banco genérico embutido (frases de teste, nenhum texto do banco real; assinatura fictícia).
Eventos reais de mouse e teclado no Chromium (clique, clique triplo, Backspace, Delete).
Uso: python test/colar3_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Obstetrica Teste
@@EXAME_FULL OBSTETRICA TESTE

@@TEMPLATE Obstetrica Teste (padrão)
OBSTETRICA TESTE
Técnica: texto de teste.

Feto em situação ?[longitudinal|transversa], dorso ?[à direita|à esquerda].

BIOMETRIA FETAL
    - Diâmetro biparietal (DBP): * mm.
    - Circunferência cefálica (CC): * mm.
    - Circunferência abdominal (CA): * mm.
    - Comprimento do fêmur (CF): * mm.
    - Peso fetal estimado em: * gramas (+- 15%).

Hipótese/Impressão diagnóstica:
Biometria Fetal Composta equivalente a * semanas (± 2/3 semanas).
*****Idade gestacional estimada pelo peso fetal: * semanas.

Considerações gerais: texto de teste.
'''
BODY = u'''OBSTETRICA TESTE
Técnica: texto de teste.

Feto em situação longitudinal, dorso à direita.

BIOMETRIA FETAL
    - Diâmetro biparietal (DBP): 90 mm.
    - Circunferência cefálica (CC): 330 mm.
    - Circunferência abdominal (CA): 330 mm.
    - Comprimento do fêmur (CF): 70 mm.
    - Peso fetal estimado em: 3003 gramas (+- 15%).

Hipótese/Impressão diagnóstica:
Biometria Fetal Composta equivalente a 36 semanas e 2 dias (± 2/3 semanas).
Idade gestacional estimada pelo peso fetal: 36 semanas e 6 dias.

Considerações gerais: texto de teste.
'''
SIG = u'''
NOME FICTICIO DE TESTE
CRM: 00000000-0/XX
ESPECIALIDADE DE TESTE - RQE N.: 00000 / Area de teste (texto de teste)

Paragrafo final de teste, sem campos, depois da assinatura.'''
PASTE = BODY + SIG
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500])); sys.stdout.flush()
f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(BANK.replace('\n', '\r\n').encode('utf-8')); f.close()
M = 'Obstetrica Teste (padrão)'
def fresh(b):
    c = b.new_context(viewport={'width': 1400, 'height': 900}); pg = c.new_page(); pg.set_default_timeout(15000)
    pg.on('console', lambda m: m.type == 'error' and ERR.append(m.text)); pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(400)
    pg.evaluate("(n) => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === n; })[0], true)", M); pg.wait_for_timeout(500)
    return pg
def raw(pg):
    return pg.evaluate("(function(){var s=UFTest.S.settings, o=s.normPunct; s.normPunct=false; var t=UFTest.reportText(); s.normPunct=o; return t.replace(/\\r/g,'');})()")
def paste_all(pg, t):
    pg.evaluate('''() => { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(e); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', t)
    pg.wait_for_timeout(700)
def lines(pg):
    return pg.evaluate("() => UFTest.editorLines().map(function (d) { return { t: UFTest.lineText(d).replace(/\\u00a0/g, ' '), f: d.querySelectorAll('.fld').length }; })")
def line(pg, pat):
    for x in lines(pg):
        if pat in x['t']: return x['t']
    return None
def at(pg, pat, word, off):   # ponto (x, y) do caractere `off` de `word`, na linha que contém `pat` (rolada para a vista)
    return pg.evaluate("""(a) => { var ls = UFTest.editorLines(), l = null, i; for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).indexOf(a[0]) >= 0) { l = ls[i]; break; } }
      if (!l) { return null; } l.scrollIntoView({ block: 'center' });
      var w = document.createTreeWalker(l, 4, null, false), n; while ((n = w.nextNode())) { var k = n.data.indexOf(a[1]); if (k >= 0) { var r = document.createRange(); r.setStart(n, k + a[2]); r.setEnd(n, k + a[2] + 1);
        var b = r.getClientRects()[0]; return { x: b.left + 1, y: b.top + b.height / 2, cls: n.parentNode.className || '' }; } } return null; }""", [pat, word, off])
def click_at(pg, q, n=1):
    pg.mouse.move(5, 5); pg.mouse.click(q['x'], q['y'], click_count=n); pg.wait_for_timeout(150)
def press(pg, k, n=1):
    for _ in range(n): pg.keyboard.press(k); pg.wait_for_timeout(40)
    pg.wait_for_timeout(150)
def settle(pg): pg.wait_for_timeout(1200)
def sel_text(pg): return pg.evaluate("getSelection().toString()").replace(u'\xa0', ' ').rstrip('\n')
IGC = u'Biometria Fetal Composta'; IGP = u'pelo peso fetal'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()
    # ---------- 1) assinatura de 3 linhas: texto comum, reconhecimento igual ----------
    pg = fresh(b); paste_all(pg, BODY.rstrip('\n')); n0 = len([x for x in lines(pg) if x['f']]); pg.close()
    pg = fresh(b); paste_all(pg, PASTE)
    ls = lines(pg); n1 = len([x for x in ls if x['f']])
    ck('1 com a assinatura: as mesmas linhas com campos reconhecidas que sem ela (8 de 8)', n0 == n1 == 8, (n0, n1))
    sg = [x for x in ls if x['t'].startswith(u'NOME FICTICIO') or x['t'].startswith(u'CRM:') or x['t'].startswith(u'ESPECIALIDADE')]
    ck('1 as 3 linhas da assinatura entram como texto comum (sem campos)', len(sg) == 3 and all(x['f'] == 0 for x in sg), sg)
    ck('1 texto idêntico ao colado', raw(pg).replace(u'\xa0', ' ').rstrip('\n') == PASTE.rstrip('\n'), raw(pg))
    ck('1 marcas coladas são texto editável (nenhum contenteditable=false)', pg.evaluate("document.querySelectorAll('#editor .uc-suf[contenteditable], #editor .uc-pct[contenteditable], #editor .uc-dop[contenteditable]').length") == 0 and pg.evaluate("document.querySelectorAll('#editor .uc-suf').length") == 2)
    # ---------- 2) Backspace com o cursor dentro de " e 2 dias" ----------
    q = at(pg, IGC, u' e 2 dias', 4); click_at(pg, q)
    ck('2 clique dentro de " e 2 dias" põe o cursor dentro do texto da marca', pg.evaluate("(function(){var s=getSelection();return s.isCollapsed && s.anchorNode.parentNode.className})()") == 'uc-suf')
    press(pg, 'Backspace')
    ck('2 Backspace apaga o "2"', line(pg, IGC) == u'Biometria Fetal Composta equivalente a 36 semanas e  dias (± 2/3 semanas).', line(pg, IGC))
    pg.keyboard.type('5'); settle(pg)
    ck('2 digitar dentro da marca funciona e a calculadora não desfaz', line(pg, IGC) == u'Biometria Fetal Composta equivalente a 36 semanas e 5 dias (± 2/3 semanas).', line(pg, IGC))
    # ---------- 3) apagar a marca inteira: não volta ----------
    q = at(pg, IGP, u' e 6 dias', 8); click_at(pg, q); press(pg, 'End'); press(pg, 'Backspace', 10)
    ck('3 Backspace apaga " e 6 dias" letra a letra', line(pg, IGP) == u'Idade gestacional estimada pelo peso fetal: 36 semanas', line(pg, IGP))
    settle(pg)
    ck('3 a marca apagada não volta (mesmo valor no campo)', line(pg, IGP) == u'Idade gestacional estimada pelo peso fetal: 36 semanas', line(pg, IGP))
    # ---------- 4) Delete para a frente ----------
    q = at(pg, IGC, u' e 5', 0); click_at(pg, q); press(pg, 'Delete', 2)
    settle(pg)
    ck('4 Delete apaga para a frente dentro da marca', line(pg, IGC) == u'Biometria Fetal Composta equivalente a 36 semanas 5 dias (± 2/3 semanas).', line(pg, IGC))
    # ---------- 5) clique triplo = linha inteira ----------
    for pat, word, off, lab in ((IGC, u' e', 0, 'na marca da calculadora'), (IGC, u'equivalente', 3, 'no texto'), (IGC, u'36', 0, 'no campo'), (u'Considerações', u'gerais', 2, 'em linha sem campo'), (u'NOME FICTICIO', u'FICTICIO', 2, 'na assinatura')):
        q = at(pg, pat, word, off); click_at(pg, q, 3)
        ck('5 clique triplo %s seleciona a linha inteira' % lab, sel_text(pg).strip() == line(pg, pat).strip(), (sel_text(pg), line(pg, pat)))
    pg.close()
    # ---------- 6) marca escrita pela calculadora (sem colar) ----------
    pg = fresh(b)
    def fill(label, v):
        q = pg.evaluate("""(a) => { var ls = UFTest.editorLines(), i; for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).indexOf(a) >= 0) { var f = ls[i].querySelector('.fld'); f.scrollIntoView({ block: 'center' }); var b = f.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; } } }""", label)
        pg.mouse.click(q['x'], q['y']); pg.wait_for_timeout(60)
        pg.evaluate("() => { var s = getSelection(), n = s.anchorNode; while (n && !(n.className && /\\bfld\\b/.test(n.className))) { n = n.parentNode; } if (n) { var r = document.createRange(); r.selectNodeContents(n); s.removeAllRanges(); s.addRange(r); } }")
        pg.keyboard.type(v); pg.wait_for_timeout(120)
    for lab, v in ((u'(DBP)', '90'), (u'(CC)', '330'), (u'(CA)', '330'), (u'(CF)', '70')): fill(lab, v)
    settle(pg); t0 = line(pg, IGC)
    ck('6 calculadora preencheu a composta com " e N dias"', t0 is not None and u' semanas e ' in t0 and pg.evaluate("document.querySelectorAll('#editor .uc-suf').length") >= 1, t0)
    q = at(pg, IGC, u' dia', 3); click_at(pg, q); press(pg, 'Backspace'); settle(pg)
    t1 = line(pg, IGC)
    ck('6 Backspace dentro da marca da calculadora apaga um caractere e fica assim', t1 != t0 and len(t1) == len(t0) - 1, (t0, t1))
    nsuf = pg.evaluate("(function(){var l=UFTest.editorLines().filter(function(d){return /Composta/.test(d.textContent)})[0];return l.querySelector('.uc-suf').textContent.length})()")
    q = at(pg, IGC, u' (±', 0); click_at(pg, q); press(pg, 'Backspace', nsuf); settle(pg)
    t2 = line(pg, IGC)
    ck('6 marca apagada inteira não volta', t2 == u'Biometria Fetal Composta equivalente a 36 semanas (± 2/3 semanas).' , t2)
    fill(u'(DBP)', '60'); settle(pg); t3 = line(pg, IGC)
    ck('6 mudar a medida (outra semana) volta a calcular, com a marca nova', t3 is not None and t3 != t2 and u' semanas e ' in t3, t3)
    pg.close()
    # ---------- 7) rascunho antigo com marca não editável ----------
    pg = fresh(b); paste_all(pg, BODY.rstrip('\n'))
    pg.evaluate("() => { var s = document.querySelector('#editor .uc-suf'); s.setAttribute('contenteditable', 'false'); UFCalcBio.run(); }"); pg.wait_for_timeout(200)
    ck('7 marca não editável de rascunho antigo vira texto editável', pg.evaluate("document.querySelectorAll('#editor [contenteditable=\"false\"].uc-suf').length") == 0)
    # ---------- 8) clique triplo numa linha com escolha ainda não feita ----------
    pg.evaluate("() => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === 'Obstetrica Teste (padrão)'; })[0], true)"); pg.wait_for_timeout(500)
    q = at(pg, u'Feto em situação', u'situação', 2); click_at(pg, q, 3)
    if not pg.evaluate("document.getElementById('popup').hidden"): pg.keyboard.press('Escape')
    whole = pg.evaluate("(function(){var l=UFTest.editorLines().filter(function(d){return /Feto em situa/.test(d.textContent)})[0];return l.textContent})()").replace(u'\xa0', ' ')
    ck('8 clique triplo em linha com escolha não feita seleciona a linha inteira', sel_text(pg).strip() == whole.strip(), (sel_text(pg), whole))
    ck('sem erros no console', not ERR, ERR)
    pg.close(); b.close()
os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
