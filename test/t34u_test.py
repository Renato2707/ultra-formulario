# -*- coding: utf-8 -*-
"""t34u: a calculadora reescreve várias linhas de uma vez e a marca da linha crítica tem de ficar.
Causa: critFix tratava essa reescrita como colar/Enter (2+ linhas mudadas) e tirava a marca da linha
"pelo peso fetal" quando o texto novo só coincidia com o antigo no ponto final.
Banco genérico embutido (frases de teste, nenhum texto do banco real; assinatura fictícia).
Uso: python test/t34u_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Obstetrica Teste
@@EXAME_FULL OBSTETRICA TESTE

@@TEMPLATE Obstetrica Teste (padrão)
OBSTETRICA TESTE
Técnica: texto de teste.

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

@@EXAME TODOS
##SECTION Extra
Assinatura de teste:
@@SEMPRE
@@ABAIXO_DE = Considerações gerais
*****ASSINATURA TESTE LINHA UM
*****ASSINATURA TESTE LINHA DOIS
'''
IG = u'pelo peso fetal'
R = []
ERR = []

def ck(n, c, i=''):
    R.append(bool(c))
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500]))
    sys.stdout.flush()

f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False)
f.write(BANK.replace('\n', '\r\n').encode('utf-8'))
f.close()
M = 'Obstetrica Teste (padrão)'

def fresh(b):
    c = b.new_context(viewport={'width': 1400, 'height': 900})
    pg = c.new_page()
    pg.set_default_timeout(15000)
    pg.on('console', lambda m: m.type == 'error' and ERR.append(m.text))
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX)
    pg.evaluate('localStorage.clear(); sessionStorage.clear()')
    pg.reload()
    pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', f.name)
    pg.wait_for_timeout(400)
    pg.evaluate("(n) => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === n; })[0], true)", M)
    pg.wait_for_timeout(500)
    return pg

def state(pg):
    return pg.evaluate('''(pat) => {
      var ls = UFTest.editorLines(), i, ig = null, crit = [];
      for (i = 0; i < ls.length; i++) {
        var t = UFTest.lineText(ls[i]);
        if (t.indexOf(pat) >= 0) { ig = { t: t, cls: ls[i].className || '', ok: /\\bcrit-ok\\b/.test(ls[i].className || ''), crit: /\\bcrit\\b/.test(ls[i].className || '') }; }
        if (/\\bcrit\\b/.test(ls[i].className || '')) { crit.push(t); }
      }
      var cs = UFTest.critState();
      var btn = document.getElementById('btnCritCount');
      return { pend: cs.pend.length + cs.instr.length, footer: btn.hidden ? '' : btn.textContent, ig: ig, crit: crit };
    }''', IG)

def fill(pg, label, val):
    pg.evaluate('''(a) => {
      var ls = UFTest.editorLines(), i, l = null;
      for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).indexOf(a[0]) >= 0) { l = ls[i]; break; } }
      var f = l.querySelector('.fld');
      var r = document.createRange(); r.selectNodeContents(f);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r);
      document.getElementById('editor').focus();
    }''', [label])
    pg.keyboard.type(val)
    pg.wait_for_timeout(80)

def bio(pg, cf='40'):
    fill(pg, '(DBP)', '55')
    fill(pg, '(CC)', '210')
    fill(pg, '(CA)', '180')
    fill(pg, '(CF)', cf)
    pg.wait_for_timeout(300)

def igp(pg, on):
    pg.evaluate('(v) => UFCalcBio.set("igp", v)', on)
    pg.wait_for_timeout(250)

def marked(s):
    return bool(s.get('ig') and s['ig'].get('crit') and '___' not in s['ig'].get('t', '___'))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # 1) modelo carregado: linha da IG pelo PFE + 2 linhas @@SEMPRE
    pg = fresh(b)
    s0 = state(pg)
    ck('1 modelo: 3 linhas críticas pendentes', s0['pend'] == 3 and s0['ig'] and s0['ig']['crit'] and '___' in s0['ig']['t'], s0)
    ck('1 rodapé mostra 3 críticas', '3' in s0['footer'], s0['footer'])

    # 2) IG pelo PFE ligada ANTES de preencher: a última medida faz a calculadora reescrever várias linhas
    igp(pg, True)
    bio(pg)
    s1 = state(pg)
    ck('2 calculadora preencheu a linha crítica', s1['ig'] and '___' not in s1['ig']['t'] and 'semanas' in s1['ig']['t'], s1)
    ck('2 a linha preenchida continua crítica', marked(s1), s1)
    ck('2 continua pendente (preencher não confirma)', s1['pend'] == 3 and s1['ig'] and not s1['ig']['ok'], s1)
    ck('2 rodapé continua 3 críticas', '3' in s1['footer'], s1)

    # 3) mudar uma medida reescreve de novo; a marca fica
    fill(pg, '(CF)', '42')
    pg.wait_for_timeout(300)
    s2 = state(pg)
    ck('3 mudar CF mantém a marca crítica', marked(s2) and s2['pend'] == 3, s2)
    ck('3 o valor da IG pelo PFE acompanhou a medida', s2['ig'] and s2['ig']['t'] != s1['ig']['t'], (s1['ig'], s2['ig']))

    # 4) digitar só no campo da linha crítica (uma linha só) também mantém a marca
    fill(pg, IG, '30')
    pg.wait_for_timeout(250)
    s3 = state(pg)
    ck('4 digitar no campo da linha crítica mantém a marca', s3['ig'] and s3['ig']['crit'] and '30' in s3['ig']['t'] and s3['pend'] == 3, s3)

    # 5) clique no contador seleciona a linha pendente (o azul é seleção, não a marca)
    pg.evaluate('UFCalcBio.set("igp", true)')
    pg.wait_for_timeout(200)
    # restore a calculated value so the line is filled again
    fill(pg, '(CF)', '40')
    pg.wait_for_timeout(300)
    pg.click('#btnCritCount')
    pg.wait_for_timeout(200)
    sel = pg.evaluate('getSelection().toString()')
    s4 = state(pg)
    ck('5 contador seleciona a linha crítica pendente', IG in sel.replace(u'\xa0', ' '), sel)
    ck('5 a linha selecionada continua marcada como crítica', marked(s4), s4)
    pg.close()

    # 6) confirmar a linha e depois mudar a medida: a confirmação cai, a marca fica, volta a pendente
    pg = fresh(b)
    igp(pg, True)
    bio(pg)
    pg.click('#btnGen')
    pg.wait_for_timeout(300)
    ck('6 revisão abre', pg.inner_text('#modalTitle').startswith('Linhas críticas'), pg.inner_text('#modalTitle'))
    pg.locator('#modalBody .chk-item').nth(0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    pg.click('#modalX')
    pg.wait_for_timeout(250)
    sc = state(pg)
    ck('6 Confirmar tira a linha da conta e mantém a marca', sc['pend'] == 2 and sc['ig'] and sc['ig']['crit'] and sc['ig']['ok'], sc)
    fill(pg, '(CF)', '44')
    pg.wait_for_timeout(300)
    sr = state(pg)
    ck('6 depois da calculadora reescrever, a marca continua', marked(sr), sr)
    ck('6 a linha alterada volta a pendente', sr['pend'] == 3 and sr['ig'] and not sr['ig']['ok'], sr)
    pg.close()

    # 7) desfazer / refazer depois do preenchimento da calculadora
    pg = fresh(b)
    igp(pg, True)
    bio(pg)
    before = state(pg)
    fill(pg, '(CF)', '46')
    pg.wait_for_timeout(300)
    pg.keyboard.press('Control+z')
    pg.wait_for_timeout(400)
    su = state(pg)
    ck('7 Ctrl+Z mantém a linha crítica marcada', marked(su) and su['pend'] == 3, su)
    pg.keyboard.press('Control+y')
    pg.wait_for_timeout(400)
    sy = state(pg)
    ck('7 Ctrl+Y mantém a linha crítica marcada', marked(sy) and sy['pend'] == 3, sy)
    ck('7 estado inicial da calculadora também estava marcado', marked(before), before)
    pg.close()

    # 8) colar o laudo preenchido reconhece a linha crítica
    pg = fresh(b)
    igp(pg, True)
    bio(pg)
    filled = pg.evaluate('UFTest.reportText()')
    pg.evaluate('''() => { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(e); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', filled)
    pg.wait_for_timeout(700)
    sp = state(pg)
    ck('8 colar o laudo preenchido mantém a linha crítica marcada', sp['ig'] and sp['ig']['crit'] and sp['pend'] >= 1, sp)
    pg.close()

    # 9) recarregar o modelo devolve a linha crítica em branco e pendente
    pg = fresh(b)
    igp(pg, True)
    bio(pg)
    pg.evaluate("(n) => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === n; })[0], true)", M)
    pg.wait_for_timeout(500)
    sl = state(pg)
    ck('9 recarregar o modelo: linha crítica de novo com ___ e pendente', sl['pend'] == 3 and sl['ig'] and sl['ig']['crit'] and '___' in sl['ig']['t'], sl)
    pg.close()

    # 10) linha crítica sem texto não conta; se o texto volta, volta a contar
    pg = fresh(b)
    pg.evaluate('''(pat) => {
      var ls = UFTest.editorLines(), i;
      for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).indexOf(pat) >= 0) { ls[i].innerHTML = '<br>'; } }
      document.getElementById('editor').dispatchEvent(new Event('input', { bubbles: true }));
    }''', IG)
    pg.wait_for_timeout(200)
    se = state(pg)
    ck('10 linha crítica vazia não entra na conta', se['pend'] == 2, se)
    pg.close()

    # 11) ligar a calculadora depois de preencher (só a linha da IG muda) também mantém a marca
    pg = fresh(b)
    bio(pg)
    s_off = state(pg)
    ck('11 com IG pelo PFE desligada a linha continua crítica e em branco', s_off['pend'] == 3 and s_off['ig'] and s_off['ig']['crit'] and '___' in s_off['ig']['t'], s_off)
    igp(pg, True)
    s_on = state(pg)
    ck('11 ligar IG pelo PFE preenche e mantém a marca', marked(s_on) and s_on['pend'] == 3, s_on)
    pg.close()

    ck('sem erros no console', not ERR, ERR)
    b.close()

os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
