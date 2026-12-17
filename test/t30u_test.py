# -*- coding: utf-8 -*-
"""t30u: Desfazer / Refazer do laudo.
- O laudo tem histórico próprio: cada estado guarda o HTML (linhas críticas, campos, hipóteses) e o modelo/exame ativo.
- Carregar modelo (troca de template), Limpar e as frases @@SEMPRE contam como um passo só.
- Desfazer depois de escolher um template novo e/ou Limpar volta ao laudo anterior completo, com as linhas críticas.
Banco genérico embutido. Uso: python test/t30u_test.py (precisa playwright + chromium)."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Exame Alfa
@@EXAME_FULL EXAME ALFA
@@TEMPLATE Alfa (padrão)
EXAME ALFA
Técnica: texto genérico.

Relatório:

Fígado de teste com aspecto habitual.
*****Vesícula de teste distendida, sem cálculos.
Baço de teste normal.
Medida de teste: * mm.
Opção de teste: ?[alfa|beta].

Considerações gerais: texto final.

##SECTION Achados
Frase crítica:
*****Achado crítico de teste.

Frase simples:
Frase simples de teste.

Frase com hipótese [Hipótese de teste.]:
Frase com hipótese de teste.

Assinatura de teste:
@@SEMPRE
@@ABAIXO_DE = Considerações gerais
*****ASSINATURA DE TESTE

@@EXAME Exame Beta
@@EXAME_FULL EXAME BETA
@@TEMPLATE Beta (padrão)
EXAME BETA
Técnica: texto genérico.

Relatório:

*****Osso de teste presente.
Útero de teste normal.

Considerações gerais: texto final.
'''
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500])); sys.stdout.flush()
f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(BANK.replace('\n', '\r\n').encode('utf-8')); f.close()

STATE = """() => { var ed = document.getElementById('editor');
  var h = ed.innerHTML.replace(/<mark class="hl( cur)?">|<\\/mark>/g, '');
  var cs = UFTest.critState(), crit = [], L = ed.querySelectorAll('.crit, .crit-instr'), i;
  for (i = 0; i < L.length; i++) { crit.push(L[i].textContent + '|' + L[i].className); }
  return { html: h, text: UFTest.reportText(), crit: crit, pend: cs.pend.length + cs.instr.length,
    cnt: document.getElementById('btnCritCount').hidden ? 0 : document.getElementById('btnCritCount').textContent,
    model: UFTest.S.activeModelId, exam: UFTest.S.activeExam }; }"""
def st(pg): return pg.evaluate(STATE)
def same(a, b): return a['html'] == b['html'] and a['model'] == b['model'] and a['crit'] == b['crit']
def model(pg, name):
    pg.evaluate("(n) => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === n; })[0], true)", name); pg.wait_for_timeout(350)
def ins(pg, title):
    pg.evaluate('''(t) => { var T = UFTest, S = T.S, names = T.examNames ? T.examNames() : [], e, i, j, secs;
      for (e = 0; e < names.length; e++) { secs = T.examSections(names[e]);
        for (i = 0; i < secs.length; i++) { for (j = 0; j < secs[i].cards.length; j++) { var c = secs[i].cards[j];
          if (c.ph.title === t) { c.dispSec = secs[i].name; S.phraseIndex[c.id] = c; T.insertCard(c.id); return; } } } } }''', title)
    pg.wait_for_timeout(300)
def key(pg, k, n=1):
    for _ in range(n): pg.keyboard.press(k); pg.wait_for_timeout(200)
def focus_end(pg, start):
    pg.evaluate('''(t) => { var ed = document.getElementById('editor'), ds = ed.querySelectorAll('div'), i, d = null;
      for (i = 0; i < ds.length; i++) { if (!ds[i].querySelector('div') && ds[i].textContent.indexOf(t) === 0) { d = ds[i]; break; } }
      var r = document.createRange(); r.selectNodeContents(d); r.collapse(false); var s = getSelection(); s.removeAllRanges(); s.addRange(r); ed.focus(); }''', start)
def select_line(pg, start):
    pg.evaluate('''(t) => { var ed = document.getElementById('editor'), ds = ed.querySelectorAll('div'), i, d = null;
      for (i = 0; i < ds.length; i++) { if (!ds[i].querySelector('div') && ds[i].textContent.indexOf(t) === 0) { d = ds[i]; break; } }
      var s = getSelection(); s.removeAllRanges(); s.selectAllChildren(d); ed.focus(); }''', start)
def clear(pg):
    pg.click('#btnClear'); pg.wait_for_timeout(200)
    pg.evaluate("(()=>{var b=document.querySelectorAll('#modalFoot button'); b[b.length-1].click();})()"); pg.wait_for_timeout(400)
def fresh(b):
    c = b.new_context(viewport={'width': 1400, 'height': 900}); pg = c.new_page(); pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(300)
    return pg
def crit_texts(s): return [c.split('|')[0] for c in s['crit']]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # 1) modelo carregado: linhas críticas do modelo + assinatura @@SEMPRE; Ctrl+Z não tira a assinatura crítica
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    ck('1 modelo: 3 linhas críticas (vesícula + assinatura)', a0['pend'] == 2 and 'ASSINATURA DE TESTE' in crit_texts(a0), a0['crit'])
    focus_end(pg, 'Baço de teste'); pg.keyboard.type('q'); pg.wait_for_timeout(300)
    key(pg, 'Control+z')
    s = st(pg); ck('1 Ctrl+Z da digitação volta ao modelo carregado com todas as linhas críticas', same(s, a0), (s['crit'], s['text'][:80]))
    key(pg, 'Control+z'); s = st(pg)
    ck('1 outro Ctrl+Z volta ao laudo vazio de antes do modelo', 'EXAME ALFA' not in s['text'], s['text'][:80])
    key(pg, 'Control+y'); s = st(pg)
    ck('1 Ctrl+Y recarrega o modelo com as linhas críticas', same(s, a0), s['crit'])
    pg.close()

    # 2) apagar o texto de uma linha crítica e desfazer/refazer
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    select_line(pg, 'Vesícula de teste'); key(pg, 'Delete'); d = st(pg)
    ck('2 texto da crítica apagado: 1 pendente', d['pend'] == 1, d['pend'])
    key(pg, 'Control+z'); s = st(pg)
    ck('2 Ctrl+Z devolve a linha crítica igual', same(s, a0), s['crit'])
    key(pg, 'Control+y'); s = st(pg)
    ck('2 Ctrl+Y refaz a exclusão', s['html'] == d['html'] and s['pend'] == 1, s['crit'])
    pg.close()

    # 3) inserir frase crítica: um Ctrl+Z desfaz, Ctrl+Y refaz
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    ins(pg, 'Frase crítica'); i1 = st(pg)
    ck('3 frase crítica inserida: 3 pendentes', i1['pend'] == 3 and 'Achado crítico de teste.' in crit_texts(i1), i1['crit'])
    key(pg, 'Control+z'); s = st(pg)
    ck('3 Ctrl+Z tira a frase crítica e volta ao estado anterior', same(s, a0), s['crit'])
    key(pg, 'Control+y'); s = st(pg)
    ck('3 Ctrl+Y refaz a frase crítica com a marcação', same(s, i1), s['crit'])
    pg.close()

    # 4) confirmar crítica na revisão, depois desfazer volta a pendente
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    pg.click('#btnCopy'); pg.wait_for_timeout(300)
    okb = pg.query_selector('#modalBody [data-a=ok]')
    if okb:
        okb.click(); pg.wait_for_timeout(300)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    c1 = st(pg)
    ck('4 Confirmar marca a crítica como revisada', okb is not None and c1['pend'] < a0['pend'], (okb is not None, c1['crit']))
    pg.click('#editor'); focus_end(pg, 'Baço de teste'); pg.keyboard.type('x'); pg.wait_for_timeout(300)
    key(pg, 'Control+z'); s = st(pg)
    ck('4 Ctrl+Z volta ao estado confirmado (sem perder a confirmação)', s['html'] == c1['html'] and s['pend'] == c1['pend'], (s['crit'], c1['crit']))
    key(pg, 'Control+z'); s = st(pg)
    ck('4 outro Ctrl+Z volta a crítica pendente, como antes de Confirmar', same(s, a0), s['crit'])
    pg.close()

    # 5) digitar: cada Ctrl+Z desfaz um caractere; hipótese
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    focus_end(pg, 'Baço de teste'); pg.keyboard.type('abc'); pg.wait_for_timeout(300)
    key(pg, 'Control+z'); s = st(pg)
    ck('5 Ctrl+Z desfaz só o último caractere', 'Baço de teste normal.ab' in s['text'], s['text'])
    key(pg, 'Control+z', 2); s = st(pg)
    ck('5 mais dois Ctrl+Z voltam ao texto original', same(s, a0), s['text'])
    ins(pg, 'Frase com hipótese'); h1 = st(pg)
    ck('5 frase com hipótese inserida', 'Hipótese de teste.' in h1['text'] or 'Frase com hipótese de teste.' in h1['text'], h1['text'])
    key(pg, 'Control+z'); s = st(pg)
    ck('5 Ctrl+Z tira a frase e a hipótese', same(s, a0) and 'Hipótese de teste.' not in s['text'], s['text'])
    key(pg, 'Control+y'); s = st(pg)
    ck('5 Ctrl+Y refaz frase e hipótese', same(s, h1), s['text'])
    pg.close()

    # 6) trocar de template por cima de um laudo editado: Ctrl+Z volta ao laudo anterior completo
    pg = fresh(b); model(pg, 'Alfa (padrão)')
    focus_end(pg, 'Baço de teste'); pg.keyboard.type(' editado'); pg.wait_for_timeout(300)
    ins(pg, 'Frase crítica'); e1 = st(pg)
    model(pg, 'Beta (padrão)'); b1 = st(pg)
    ck('6 template Beta carregado por cima', 'EXAME BETA' in b1['text'] and b1['model'] != e1['model'], b1['text'][:40])
    key(pg, 'Control+z'); s = st(pg)
    ck('6 Ctrl+Z volta ao laudo Alfa editado, com frases críticas e modelo ativo', same(s, e1) and 'editado' in s['text'], (s['model'], s['crit']))
    key(pg, 'Control+y'); s = st(pg)
    ck('6 Ctrl+Y refaz o template Beta', same(s, b1), s['model'])
    pg.close()

    # 7) template novo, depois Limpar: Desfazer recupera o laudo anterior (antes do template novo)
    pg = fresh(b); model(pg, 'Alfa (padrão)')
    focus_end(pg, 'Baço de teste'); pg.keyboard.type(' editado'); pg.wait_for_timeout(300)
    ins(pg, 'Frase crítica'); e1 = st(pg)
    model(pg, 'Beta (padrão)'); b1 = st(pg)
    clear(pg); c1 = st(pg)
    ck('7 Limpar volta ao modelo Beta do zero', 'EXAME BETA' in c1['text'], c1['text'][:40])
    key(pg, 'Control+z'); s = st(pg)
    ck('7 Ctrl+Z após Limpar recupera o laudo Alfa anterior completo (texto, críticas, modelo)', same(s, e1), (s['model'], s['crit'], s['text'][:60]))
    pg.close()

    # 8) Limpar depois de editar o modelo atual
    pg = fresh(b); model(pg, 'Alfa (padrão)')
    focus_end(pg, 'Baço de teste'); pg.keyboard.type(' editado'); pg.wait_for_timeout(300)
    ins(pg, 'Frase crítica'); e1 = st(pg)
    clear(pg); c1 = st(pg)
    ck('8 Limpar: modelo Alfa do zero, sem a edição', 'editado' not in c1['text'] and c1['pend'] == 2, (c1['text'], c1['pend']))
    key(pg, 'Control+z'); s = st(pg)
    ck('8 Ctrl+Z após Limpar recupera o laudo editado com a frase crítica', same(s, e1), s['crit'])
    key(pg, 'Control+y'); s = st(pg)
    ck('8 Ctrl+Y refaz o Limpar', same(s, c1), s['text'][:60])
    pg.close()

    # 9) botões Desfazer/Refazer da barra
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    model(pg, 'Beta (padrão)')
    pg.click('.tb[data-cmd=undo]'); pg.wait_for_timeout(300); s = st(pg)
    ck('9 botão Desfazer volta ao modelo Alfa', same(s, a0), s['model'])
    pg.click('.tb[data-cmd=redo]'); pg.wait_for_timeout(300); s = st(pg)
    ck('9 botão Refazer volta ao modelo Beta', 'EXAME BETA' in s['text'] and s['pend'] == 1, (s['model'], s['crit']))
    pg.close()

    # 10) colar laudo reconhecido e desfazer
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    focus_end(pg, 'Baço de teste')
    pg.evaluate("""() => { var dt = new DataTransfer(); dt.setData('text/plain', 'Linha colada um.\\nVesícula de teste distendida, sem cálculos.\\nLinha colada três.');
      var ev = new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }); document.getElementById('editor').dispatchEvent(ev); }""")
    pg.wait_for_timeout(400); p1 = st(pg)
    ck('10 texto colado entrou', 'Linha colada um.' in p1['text'], p1['text'])
    key(pg, 'Control+z'); s = st(pg)
    ck('10 Ctrl+Z desfaz a colagem inteira', same(s, a0), s['text'])
    key(pg, 'Control+y'); s = st(pg)
    ck('10 Ctrl+Y refaz a colagem', same(s, p1), s['text'])
    pg.close()

    # 11) nova ação depois de desfazer apaga o refazer
    pg = fresh(b); model(pg, 'Alfa (padrão)')
    model(pg, 'Beta (padrão)')
    key(pg, 'Control+z')
    focus_end(pg, 'Baço de teste'); pg.keyboard.type('z'); pg.wait_for_timeout(300); n1 = st(pg)
    key(pg, 'Control+y'); s = st(pg)
    ck('11 Ctrl+Y depois de nova edição não refaz nada', same(s, n1), s['text'])
    pg.close()


    # 12) escolha de lista: Ctrl+Z desfaz a escolha (lista aberta e fechada com Escape)
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    pg.evaluate("""() => { var c = document.querySelectorAll('#editor .fld'), i; for (i = 0; i < c.length; i++) { if (c[i].getAttribute('data-t') === 's') { c[i].click(); return; } } }""")
    pg.wait_for_timeout(250)
    opened = pg.evaluate('!document.getElementById("popup").hidden')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    key(pg, 'Control+z'); s = st(pg)
    ck('12 abrir e fechar a lista com Escape não cria passo de Desfazer: Ctrl+Z volta para antes do modelo', opened and s['model'] is None and 'EXAME ALFA' not in s['text'], (opened, s['model']))
    key(pg, 'Control+y'); s = st(pg)
    ck('12 Ctrl+Y volta ao modelo', same(s, a0), s['model'])
    key(pg, 'Control+y'); s = st(pg)
    pg.evaluate("""() => { var c = document.querySelectorAll('#editor .fld'), i; for (i = 0; i < c.length; i++) { if (c[i].getAttribute('data-t') === 's') { c[i].click(); return; } } }""")
    pg.wait_for_timeout(250)
    pg.keyboard.press('2'); pg.wait_for_timeout(300)
    pg.wait_for_timeout(300); ch = st(pg)
    ck('12 escolha aplicada', 'Opção de teste: beta.' in ch['text'], ch['text'])
    key(pg, 'Control+z'); s = st(pg)
    ck('12 Ctrl+Z desfaz a escolha', same(s, a0), s['text'])
    key(pg, 'Control+y'); s = st(pg)
    ck('12 Ctrl+Y refaz a escolha', same(s, ch), s['text'])
    pg.close()

    # 13) calculadora: inserção de linhas (UFInsertLines) e de frase (UFInsertHtml) = um passo
    pg = fresh(b); model(pg, 'Alfa (padrão)'); a0 = st(pg)
    focus_end(pg, 'Baço de teste')
    pg.evaluate("() => window.UFInsertLines(['Linha da calculadora um.', 'Linha da calculadora dois.'])"); pg.wait_for_timeout(500); k1 = st(pg)
    ck('13 linhas da calculadora inseridas', 'Linha da calculadora dois.' in k1['text'], k1['text'])
    key(pg, 'Control+z'); s = st(pg)
    ck('13 Ctrl+Z desfaz a inserção da calculadora de uma vez', same(s, a0), s['text'])
    pg.wait_for_timeout(700); s = st(pg)
    ck('13 depois do Desfazer a calculadora não reescreve o laudo', same(s, a0), s['text'])
    key(pg, 'Control+y'); s = st(pg); pg.wait_for_timeout(700)
    ck('13 Ctrl+Y refaz a inserção da calculadora', same(s, k1), s['text'])
    s = st(pg)
    ck('13 Refazer continua estável depois', same(s, k1), s['text'])
    pg.close()

    ck('sem erros de página', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
