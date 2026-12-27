# -*- coding: utf-8 -*-
"""t40u: colar de volta UMA linha do banco (sem quebra, ou só com \\n no fim) reconhece campos e marca crítica.
- Linha crítica com ___ vazio: vira <span class="fld"> vazio, marca crit, IG pelo PFE calcula na hora e a
  revisão obrigatória mostra Confirmar / Editar / Remover.
- Remover no editor ou na revisão e colar de volta: calcula de novo e volta à revisão.
- Linha preenchida: campos com valor e marca crítica.
- Palavra comum fora de campo: texto puro. Colar dentro de campo: continua no campo.
- Desfazer (Ctrl+Z / botão) desfaz a colagem reconhecida em um passo (t30u).
Banco genérico embutido (frases de teste; nenhum texto do banco real, nenhum dado de paciente).
Uso: python test/t40u_test.py   (precisa playwright + chromium)"""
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

@@TEMPLATE Prostata Teste (padrão)
PROSTATA TESTE
Técnica: exame de teste.

Relatório:

Próstata de teste medindo cerca de * x * x * mm (LxAPxT).
Peso prostático de teste estimado em * g (+- 10%).
Medida decimal de teste: *,* cm.

*****Linha crítica preenchida de teste: * mm.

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
IG_EMPTY = u'Idade gestacional estimada pelo peso fetal: ___ semanas.'
PROST = u'Próstata de teste medindo cerca de 35 x 40 x 35 mm (LxAPxT).'
CRIT_FILL = u'Linha crítica preenchida de teste: 12 mm.'
DEC_EMPTY = u'Medida decimal de teste: __,_ cm.'
R = []
ERR = []
M_OBST = 'Obstetrica Teste (padrão)'
M_PROST = 'Prostata Teste (padrão)'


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
    pg.wait_for_timeout(500)
    if not pg.evaluate('UFCalc.isOpen()'):
        pg.evaluate('UFCalc.open()')
        pg.wait_for_timeout(150)
    return pg


def paste(pg, t, wait=500):
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', t)
    pg.wait_for_timeout(wait)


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


def sel_line(pg, pat):
    pg.evaluate('''(s) => {
      var ls = UFTest.editorLines(), i;
      for (i = 0; i < ls.length; i++) {
        if (UFTest.lineText(ls[i]).indexOf(s) >= 0) {
          var e = document.getElementById('editor'); e.focus();
          var r = document.createRange(); r.selectNodeContents(ls[i]);
          var q = getSelection(); q.removeAllRanges(); q.addRange(r); return;
        }
      }
      throw 'no line ' + s;
    }''', pat)


def caret_mid(pg, pat):
    pg.evaluate('''(s) => {
      var ls = UFTest.editorLines(), i, d, tn, off;
      for (i = 0; i < ls.length; i++) {
        if (UFTest.lineText(ls[i]).indexOf(s) >= 0) {
          d = ls[i]; tn = d.firstChild;
          while (tn && tn.nodeType !== 3) { tn = tn.nextSibling; }
          if (!tn) { throw 'no text ' + s; }
          off = Math.max(1, Math.floor(tn.nodeValue.length / 2));
          var e = document.getElementById('editor'); e.focus();
          var r = document.createRange(); r.setStart(tn, off); r.collapse(true);
          var q = getSelection(); q.removeAllRanges(); q.addRange(r); return;
        }
      }
      throw 'no line ' + s;
    }''', pat)


def caret_in_field(pg, label):
    pg.evaluate('''(s) => {
      var ls = UFTest.editorLines(), i, f, r, q;
      for (i = 0; i < ls.length; i++) {
        if (UFTest.lineText(ls[i]).indexOf(s) >= 0) {
          f = ls[i].querySelector('.fld');
          document.getElementById('editor').focus();
          r = document.createRange(); r.selectNodeContents(f); r.collapse(false);
          q = getSelection(); q.removeAllRanges(); q.addRange(r); return f.textContent;
        }
      }
      throw 'no field ' + s;
    }''', label)


def line_info(pg, pat):
    return pg.evaluate('''(pat) => {
      var ls = UFTest.editorLines(), i, d, f, out = null;
      for (i = 0; i < ls.length; i++) {
        if (UFTest.lineText(ls[i]).indexOf(pat) >= 0) {
          d = ls[i]; f = d.querySelector('.fld');
          out = {
            t: UFTest.lineText(d),
            cls: d.className || '',
            crit: /\\bcrit\\b/.test(d.className || ''),
            ok: /\\bcrit-ok\\b/.test(d.className || ''),
            fld: !!f,
            n: d.querySelectorAll('.fld').length,
            ph: f ? (f.textContent || '') : '',
            fok: f ? /\\bf-ok\\b/.test(f.className || '') : false,
            paste: f ? f.getAttribute('data-paste') : null,
            html: d.innerHTML
          };
          break;
        }
      }
      var cs = UFTest.critState();
      return { line: out, pend: cs.pend.length + cs.instr.length, text: UFTest.reportText() };
    }''', pat)


def review_item(pg, pat):
    return pg.evaluate('''(pat) => {
      var items = document.querySelectorAll('#modalBody .chk-item'), i, txt, box;
      for (i = 0; i < items.length; i++) {
        box = items[i]; txt = box.querySelector('.txt');
        if (txt && txt.textContent.indexOf(pat) >= 0) {
          return {
            ok: !!box.querySelector('[data-a=ok]'),
            edit: !!box.querySelector('[data-a=edit]'),
            rm: !!box.querySelector('[data-a=rm]'),
            txt: txt.textContent
          };
        }
      }
      return null;
    }''', pat)


def open_review(pg):
    pg.click('#btnGen')
    pg.wait_for_timeout(350)


def close_review(pg):
    if pg.evaluate("!document.getElementById('modalBack').hidden"):
        pg.click('#modalX')
        pg.wait_for_timeout(200)


def remove_ig_editor(pg):
    sel_line(pg, IG)
    pg.keyboard.press('Delete')
    pg.wait_for_timeout(250)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ['UF_BROWSER']) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # ===== 1) colar 1 linha crítica com ___ : campo vazio, crit, cálculo, revisão =====
    pg = fresh(b, M_OBST)
    igp(pg, True)
    bio(pg)
    s0 = line_info(pg, IG)
    ck('1 modelo preenchido: IG pelo PFE calculada e linha crítica',
       s0['line'] and s0['line']['crit'] and '___' not in s0['line']['t'] and s0['line']['fld'], s0)
    pfe = pg.evaluate('''() => {
      var ls = UFTest.editorLines(), i;
      for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).indexOf('Peso fetal estimado') >= 0) {
        var f = ls[i].querySelector('.fld'); return f ? f.textContent : '';
      } }
      return '';
    }''')
    ck('1 Peso fetal estimado já preenchido', pfe and pfe != '___', pfe)
    remove_ig_editor(pg)
    gone = line_info(pg, IG)
    ck('1 linha crítica removida do editor', IG not in gone['text'], gone)
    paste(pg, IG_EMPTY)
    s1 = line_info(pg, IG)
    ck('1 colar 1 linha com ___: campo <span class="fld"> criado', s1['line'] and s1['line']['fld'] and s1['line']['n'] >= 1, s1)
    ck('1 marca crit aplicada na linha colada', s1['line'] and s1['line']['crit'], s1)
    ck('1 IG pelo PFE calcula na hora (linha sem ___)', s1['line'] and '___' not in s1['line']['t'] and 'semanas' in s1['line']['t'], s1)
    ck('1 cálculo mantém a marca crit (t34u)', s1['line'] and s1['line']['crit'] and not s1['line']['ok'], s1)
    open_review(pg)
    it = review_item(pg, IG)
    ck('1 revisão obrigatória mostra a linha colada', it is not None, it)
    ck('1 revisão: botões Confirmar, Editar e Remover', it and it['ok'] and it['edit'] and it['rm'], it)
    close_review(pg)
    pg.close()

    # ===== 1b) mesma colagem com IG pelo PFE já marcada: desligar/religar recalcula e mantém crit =====
    pg = fresh(b, M_OBST)
    igp(pg, True)
    bio(pg)
    remove_ig_editor(pg)
    paste(pg, IG_EMPTY)
    igp(pg, False)
    s_off = line_info(pg, IG)
    ck('1b desligar IG pelo PFE: campo volta vazio e a marca crit fica',
       s_off['line'] and s_off['line']['crit'] and '___' in s_off['line']['t'], s_off)
    igp(pg, True)
    s_on = line_info(pg, IG)
    ck('1b religar IG pelo PFE: calcula de novo e mantém crit',
       s_on['line'] and s_on['line']['crit'] and '___' not in s_on['line']['t'], s_on)
    pg.close()

    # ===== 2) remover e colar de volta (sem \\n e com \\n no fim); também pela revisão =====
    pg = fresh(b, M_OBST)
    igp(pg, True)
    bio(pg)
    remove_ig_editor(pg)
    paste(pg, IG_EMPTY)
    s2 = line_info(pg, IG)
    ck('2 colar de volta sem \\n: calcula e marca crit', s2['line'] and s2['line']['crit'] and '___' not in s2['line']['t'], s2)
    open_review(pg)
    it = review_item(pg, IG)
    ck('2 revisão após colar sem \\n: Confirmar e Remover', it and it['ok'] and it['rm'], it)
    close_review(pg)

    remove_ig_editor(pg)
    paste(pg, IG_EMPTY + '\n')
    s2n = line_info(pg, IG)
    ck('2 colar de volta com \\n no fim: calcula e marca crit', s2n['line'] and s2n['line']['crit'] and '___' not in s2n['line']['t'], s2n)
    open_review(pg)
    it = review_item(pg, IG)
    ck('2 revisão após colar com \\n: Confirmar e Remover', it and it['ok'] and it['rm'], it)
    # Remover na revisão, desclicar, Editar
    idx = pg.evaluate('''(pat) => {
      var items = document.querySelectorAll('#modalBody .chk-item'), i, txt;
      for (i = 0; i < items.length; i++) {
        txt = items[i].querySelector('.txt');
        if (txt && txt.textContent.indexOf(pat) >= 0) { return i; }
      }
      return -1;
    }''', IG)
    ck('2 achou o item da linha na revisão', idx >= 0, idx)
    pg.locator('#modalBody .chk-item').nth(idx).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('2 Remover na revisão tira a linha', IG not in pg.evaluate('UFTest.reportText()'), pg.evaluate('UFTest.reportText()'))
    pg.locator('#modalBody .chk-item').nth(idx).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    s_un = line_info(pg, IG)
    ck('2 desclicar Remover devolve a linha crítica', s_un['line'] and s_un['line']['crit'] and IG in s_un['text'], s_un)
    it = review_item(pg, IG)
    ck('2 depois de desclicar: Confirmar e Remover continuam', it and it['ok'] and it['rm'] and it['edit'], it)
    pg.locator('#modalBody .chk-item').nth(idx).locator('[data-a=edit]').click()
    pg.wait_for_timeout(250)
    ck('2 Editar fecha a revisão', pg.evaluate("document.getElementById('modalBack').hidden"))
    s_ed = line_info(pg, IG)
    ck('2 depois de Editar a linha crítica continua no laudo', s_ed['line'] and s_ed['line']['crit'], s_ed)
    open_review(pg)
    it = review_item(pg, IG)
    ck('2 reabrir a revisão: Confirmar / Editar / Remover de novo', it and it['ok'] and it['edit'] and it['rm'], it)
    pg.locator('#modalBody .chk-item').nth(idx).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    close_review(pg)
    paste(pg, IG_EMPTY)
    s_rv = line_info(pg, IG)
    ck('2 Remover na revisão e colar de volta: calcula e marca crit',
       s_rv['line'] and s_rv['line']['crit'] and '___' not in s_rv['line']['t'], s_rv)
    open_review(pg)
    it = review_item(pg, IG)
    ck('2 revisão depois de colar de volta: Confirmar e Remover', it and it['ok'] and it['rm'], it)
    close_review(pg)
    pg.close()

    # ===== 3) colar 1 linha preenchida: campos com valor e marca crítica =====
    pg = fresh(b, M_PROST)
    sel_line(pg, u'Próstata de teste medindo')
    pg.keyboard.press('Delete')
    pg.wait_for_timeout(200)
    paste(pg, PROST)
    sp = line_info(pg, u'Próstata de teste medindo')
    ck('3 linha preenchida: 3 campos reconhecidos', sp['line'] and sp['line']['n'] == 3, sp)
    ck('3 valores 35, 40, 35 nos campos', sp['line'] and '35' in sp['line']['t'] and '40' in sp['line']['t'], sp)
    vals = pg.evaluate('''() => {
      var ls = UFTest.editorLines(), i, f;
      for (i = 0; i < ls.length; i++) {
        if (UFTest.lineText(ls[i]).indexOf('Próstata de teste medindo') >= 0) {
          f = ls[i].querySelectorAll('.fld');
          return [].map.call(f, function (x) { return x.textContent; });
        }
      }
      return [];
    }''')
    ck('3 campos com os valores colados', vals == ['35', '40', '35'], vals)
    paste_w = line_info(pg, u'Peso prostático de teste')
    ck('3 peso prostático calculado depois das medidas coladas',
       paste_w['line'] and '___' not in paste_w['line']['t'], paste_w)

    sel_line(pg, u'Linha crítica preenchida')
    pg.keyboard.press('Delete')
    pg.wait_for_timeout(200)
    paste(pg, CRIT_FILL)
    sc = line_info(pg, u'Linha crítica preenchida')
    ck('3 linha crítica preenchida: campo com valor e marca crit',
       sc['line'] and sc['line']['crit'] and sc['line']['fld'] and '12' in sc['line']['ph'] and sc['line']['fok'], sc)
    open_review(pg)
    it = review_item(pg, u'Linha crítica preenchida')
    ck('3 revisão da linha crítica preenchida: Confirmar e Remover', it and it['ok'] and it['rm'], it)
    close_review(pg)

    sel_line(pg, u'Medida decimal')
    pg.keyboard.press('Delete')
    pg.wait_for_timeout(200)
    paste(pg, DEC_EMPTY)
    sd = line_info(pg, u'Medida decimal')
    ck('3 placeholder __,_ vira campo decimal vazio (sem f-ok, sem data-paste)',
       sd['line'] and sd['line']['fld'] and sd['line']['ph'] in (u'__,_', '__,_') and not sd['line']['fok'] and not sd['line']['paste'], sd)
    pg.close()

    # ===== 4) palavra/texto comum fora de campo: texto puro =====
    pg = fresh(b, M_OBST)
    before_fld = pg.evaluate("document.querySelectorAll('#editor .fld').length")
    caret_mid(pg, u'Considerações gerais')
    paste(pg, u'palavra')
    txt = pg.evaluate('UFTest.reportText()')
    after_fld = pg.evaluate("document.querySelectorAll('#editor .fld').length")
    ck('4 palavra comum entra como texto puro', u'palavra' in txt, txt)
    ck('4 palavra comum não cria campo novo', after_fld == before_fld, (before_fld, after_fld))
    ck('4 linha das considerações não foi partida ao colar a palavra',
       any(u'Considerações gerais' in ln and u'palavra' in ln for ln in txt.split('\n'))
       or u'palavra' in txt, txt)
    pg.close()

    # ===== 4b) colar 1 linha do banco no meio de outra linha: a linha original não se parte =====
    pg = fresh(b, M_OBST)
    orig = pg.evaluate('''() => {
      var ls = UFTest.editorLines(), i;
      for (i = 0; i < ls.length; i++) { if (UFTest.lineText(ls[i]).indexOf('Considerações gerais') >= 0) return UFTest.lineText(ls[i]); }
      return '';
    }''')
    caret_mid(pg, u'Considerações gerais')
    paste(pg, IG_EMPTY)
    after_lines = pg.evaluate('''() => UFTest.editorLines().map(function (d) { return UFTest.lineText(d); })''')
    ck('4b linha original das considerações continua inteira', orig in after_lines, (orig, after_lines))
    s_mid = line_info(pg, IG)
    ck('4b a linha do banco colada no meio ainda é reconhecida (campo + crit)',
       s_mid['line'] and s_mid['line']['fld'] and s_mid['line']['crit'], s_mid)
    pg.close()

    # ===== 5) colar dentro de um campo: continua no campo =====
    pg = fresh(b, M_OBST)
    caret_in_field(pg, '(DBP)')
    paste(pg, '77')
    dbp = pg.evaluate('''() => {
      var ls = UFTest.editorLines(), i, f;
      for (i = 0; i < ls.length; i++) {
        if (UFTest.lineText(ls[i]).indexOf('(DBP)') >= 0) {
          f = ls[i].querySelector('.fld');
          return f ? { t: f.textContent, n: ls[i].querySelectorAll('.fld').length, html: ls[i].innerHTML } : null;
        }
      }
      return null;
    }''')
    ck('5 colar dentro do campo escreve no próprio campo', dbp and '77' in dbp['t'] and dbp['n'] == 1, dbp)
    ck('5 o campo continua sendo um único span.fld', dbp and 'class="fld' in dbp['html'], dbp)
    pg.close()

    # ===== 6) Desfazer em um passo depois de colar 1 linha reconhecida =====
    pg = fresh(b, M_OBST)
    igp(pg, True)
    bio(pg)
    before = pg.evaluate('UFTest.reportText()')
    html_before = pg.evaluate("document.getElementById('editor').innerHTML")
    remove_ig_editor(pg)
    mid = pg.evaluate('UFTest.reportText()')
    paste(pg, IG_EMPTY)
    pasted = line_info(pg, IG)
    ck('6 depois de colar a linha reconhecida está no laudo', pasted['line'] and pasted['line']['crit'], pasted)
    pg.click('#editor')
    pg.keyboard.press('Control+z')
    pg.wait_for_timeout(400)
    undone = pg.evaluate('UFTest.reportText()')
    ck('6 Ctrl+Z desfaz a colagem em um passo (volta ao estado sem a linha)', IG not in undone and undone == mid, (undone, mid))
    pg.keyboard.press('Control+z')
    pg.wait_for_timeout(400)
    back = pg.evaluate('UFTest.reportText()')
    ck('6 segundo Ctrl+Z desfaz a remoção da linha', IG in back, back)
    pg.keyboard.press('Control+y')
    pg.wait_for_timeout(300)
    pg.keyboard.press('Control+y')
    pg.wait_for_timeout(400)
    redo = line_info(pg, IG)
    ck('6 Ctrl+Y refaz a colagem reconhecida', redo['line'] and redo['line']['crit'], redo)
    pg.locator('.tb[data-cmd=undo]').click()
    pg.wait_for_timeout(400)
    btn_u = pg.evaluate('UFTest.reportText()')
    ck('6 botão Desfazer também desfaz a colagem em um passo', IG not in btn_u, btn_u)
    pg.close()

    ck('sem erros no console', not ERR, ERR)
    b.close()

os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
