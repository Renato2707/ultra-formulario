# -*- coding: utf-8 -*-
"""t41u: colar uma linha que é só placeholder ("escolher", "escolher.", "___", "*", "__,_").
- "escolher" com o exame aberto que tem UMA linha só de lista vira o campo vazio DESSE exame,
  nunca a lista de outro exame (mesmo que o outro venha antes no banco e tenha ?[ ] aninhados).
- Sem linha só de lista, ou com duas distintas, "escolher" fica texto comum.
- "___", "*" e "__,_" sozinhos continuam texto comum.
- Linha com texto fixo igual e opções diferentes: prevalece o exame aberto.
- Desfazer (Ctrl+Z) desfaz a colagem em um passo.
Banco genérico embutido (frases de teste; nenhum texto do banco real, nenhum dado de paciente).
Uso: python test/t41u_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Exame B Teste
@@EXAME_FULL EXAME B TESTE

@@TEMPLATE Exame B Teste (padrão)
EXAME B TESTE
Técnica: texto de teste B.

?[Sem achado.|Achado ?[tipo 1|tipo 2], detalhe ?[aaa|bbb].]

Considerações gerais: texto de teste B.

@@TEMPLATE Exame B Abertura (padrão)
EXAME B ABERTURA
Abertura ?[tipo X|tipo Y].
Considerações gerais: texto de teste B.

@@EXAME Exame A Teste
@@EXAME_FULL EXAME A TESTE

@@TEMPLATE Exame A Teste (padrão)
EXAME A TESTE
Técnica: texto de teste A.

?[Opção alfa:|Opção beta:]

Considerações gerais: texto de teste A.

@@EXAME Exame C Teste
@@EXAME_FULL EXAME C TESTE

@@TEMPLATE Exame C Teste (padrão)
EXAME C TESTE
Técnica: texto de teste C.
Linha com escolha no meio: valor ?[primeiro item|segundo item].
Considerações gerais: texto de teste C.

@@EXAME Exame D Teste
@@EXAME_FULL EXAME D TESTE

@@TEMPLATE Exame D Teste (padrão)
EXAME D TESTE
Técnica: texto de teste D.

?[Lista gama:|Lista delta:]
?[Quadro norte:|Quadro sul:]

Considerações gerais: texto de teste D.

@@EXAME Exame 2 Teste
@@EXAME_FULL EXAME 2 TESTE

@@TEMPLATE Exame 2 Teste (padrão)
EXAME 2 TESTE
Técnica: texto de teste 2.
Abertura ?[tipo P|tipo Q].
Considerações gerais: texto de teste 2.
'''
R = []
ERR = []
M_A = 'Exame A Teste (padrão)'
M_B = 'Exame B Teste (padrão)'
M_C = 'Exame C Teste (padrão)'
M_D = 'Exame D Teste (padrão)'
M_B_AB = 'Exame B Abertura (padrão)'
M_2 = 'Exame 2 Teste (padrão)'


def ck(n, c, i=''):
    R.append(bool(c))
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500]))
    sys.stdout.flush()


f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False)
f.write(BANK.replace('\n', '\r\n').encode('utf-8'))
f.close()


def fresh(b, model):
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
    pg.evaluate("(n) => UFTest.useModel(UFTest.S.models.filter(function (m) { return m.name === n; })[0], true)", model)
    pg.wait_for_timeout(400)
    return pg


def empty(pg):
    pg.evaluate("""() => {
      var e = document.getElementById('editor');
      e.innerHTML = '<div><br></div>';
      e.focus();
      var r = document.createRange(); r.selectNodeContents(e); r.collapse(false);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r);
    }""")
    pg.wait_for_timeout(60)


def paste(pg, t, wait=450):
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', t)
    pg.wait_for_timeout(wait)


def info(pg):
    return pg.evaluate("""() => {
      var flds = document.querySelectorAll('#editor .fld'), opts = [], i, o;
      for (i = 0; i < flds.length; i++) {
        o = flds[i].getAttribute('data-o') || '';
        opts.push(o);
      }
      return {
        text: UFTest.reportText().replace(/\\u00a0/g, ' '),
        n: flds.length,
        html: document.getElementById('editor').innerHTML,
        opts: opts.join(' || '),
        exam: UFTest.S.activeExam,
        filled: [].map.call(flds, function (x) { return { t: x.textContent, v: x.getAttribute('data-v'), ok: /\\bf-ok\\b/.test(x.className || '') }; })
      };
    }""")


def has_a(inf):
    return inf['n'] >= 1 and u'Opção alfa' in inf['opts'] and u'Opção beta' in inf['opts'] and u'Sem achado' not in inf['opts'] and u'tipo 1' not in inf['opts']


def has_b(inf):
    return u'Sem achado' in inf['opts'] or u'tipo 1' in inf['opts'] or u'detalhe' in inf['opts']


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ['UF_BROWSER']) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # ===== 1) Exame A aberto: "escolher" usa a lista do A, nunca a do B (B vem antes no banco) =====
    pg = fresh(b, M_A)
    ck('1 exame aberto é o A', pg.evaluate('UFTest.S.activeExam') == u'Exame A Teste', pg.evaluate('UFTest.S.activeExam'))
    empty(pg)
    paste(pg, u'escolher')
    inf = info(pg)
    ck('1 colar "escolher" (1 linha) vira campo vazio do Exame A', has_a(inf) and inf['filled'] and inf['filled'][0]['t'] == u'escolher' and not inf['filled'][0]['ok'], inf)
    ck('1 colar "escolher" nunca traz opções do Exame B', not has_b(inf), inf)
    empty(pg)
    paste(pg, u'Linha comum de teste.\nescolher\nOutra linha de teste.')
    inf = info(pg)
    ck('1 bloco multilinha com "escolher" vira campo vazio do Exame A', has_a(inf), inf)
    ck('1 bloco multilinha nunca traz opções do Exame B', not has_b(inf), inf)
    ck('1 bloco multilinha mantém as linhas comuns', u'Linha comum de teste.' in inf['text'] and u'Outra linha de teste.' in inf['text'], inf['text'])
    empty(pg)
    paste(pg, u'escolher.')
    inf = info(pg)
    ck('1 colar "escolher." nunca traz opções do Exame B', not has_b(inf), inf)
    ck('1 colar "escolher." com Exame A aberto usa a lista do A', has_a(inf) and not has_b(inf), inf)
    pg.close()

    # ===== 2) Exame C sem linha só de lista: "escolher" fica texto comum =====
    pg = fresh(b, M_C)
    empty(pg)
    paste(pg, u'escolher')
    inf = info(pg)
    ck('2 Exame C: "escolher" fica texto comum, sem .fld', inf['n'] == 0 and u'escolher' in inf['text'], inf)
    pg.close()

    # ===== 3) Exame D com duas linhas só de lista: "escolher" fica texto comum (ambíguo) =====
    pg = fresh(b, M_D)
    empty(pg)
    paste(pg, u'escolher')
    inf = info(pg)
    ck('3 Exame D: "escolher" fica texto comum, sem .fld', inf['n'] == 0 and u'escolher' in inf['text'], inf)
    pg.close()

    # ===== 4) "___", "*" e "__,_" sozinhos continuam texto comum =====
    pg = fresh(b, M_A)
    for ph in (u'___', u'*', u'__,_'):
        empty(pg)
        paste(pg, ph)
        inf = info(pg)
        ck('4 colar "%s" sozinho fica texto comum, sem .fld' % ph, inf['n'] == 0 and ph in inf['text'], inf)
    pg.close()

    # ===== 5) opção já escolhida da linha só de lista continua reconhecida =====
    pg = fresh(b, M_A)
    empty(pg)
    paste(pg, u'Opção alfa:')
    inf = info(pg)
    ck('5 colar "Opção alfa:" reconhece o campo preenchido do Exame A',
       inf['n'] >= 1 and inf['filled'] and inf['filled'][0]['ok'] and u'Opção alfa' in inf['filled'][0]['t'] and u'Opção alfa' in inf['opts'], inf)
    ck('5 campo preenchido não usa opções do Exame B', not has_b(inf), inf)
    pg.close()

    # ===== 6) mesmo texto fixo, opções diferentes: prevalece o exame aberto =====
    pg = fresh(b, M_2)
    empty(pg)
    paste(pg, u'Abertura escolher.')
    inf = info(pg)
    ck('6 Exame 2 aberto: "Abertura escolher." usa tipo P|tipo Q',
       inf['n'] >= 1 and u'tipo P' in inf['opts'] and u'tipo Q' in inf['opts'] and u'tipo X' not in inf['opts'] and u'tipo Y' not in inf['opts'], inf)
    pg.close()

    pg = fresh(b, M_B_AB)
    empty(pg)
    paste(pg, u'Abertura escolher.')
    inf = info(pg)
    ck('6 Exame B abertura aberto: "Abertura escolher." usa tipo X|tipo Y',
       inf['n'] >= 1 and u'tipo X' in inf['opts'] and u'tipo Y' in inf['opts'] and u'tipo P' not in inf['opts'] and u'tipo Q' not in inf['opts'], inf)
    pg.close()

    # ===== 7) Desfazer em um passo =====
    pg = fresh(b, M_A)
    empty(pg)
    before = pg.evaluate('UFTest.reportText()')
    paste(pg, u'escolher')
    pasted = info(pg)
    ck('7 depois de colar o campo do Exame A está no laudo', has_a(pasted), pasted)
    pg.click('#editor')
    pg.keyboard.press('Control+z')
    pg.wait_for_timeout(400)
    undone = pg.evaluate('UFTest.reportText()')
    after = info(pg)
    ck('7 Ctrl+Z desfaz a colagem em um passo', after['n'] == 0 and undone == before, (undone, before, after))
    pg.close()

    ck('sem erros no console', not ERR, ERR)
    b.close()

os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
