# -*- coding: utf-8 -*-
"""t35u: inserir frase abaixo de um parágrafo não pode apagar o campo de preenchimento.
Causa: o clique no campo vazio (ou o duplo clique no preenchido) seleciona o texto do campo;
insertBlock apagava essa seleção e o Chromium/Edge tirava o <span class="fld">.
Banco genérico embutido (frases de teste, nenhum texto do banco real).
Uso: python test/t35u_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Transvaginal Teste
@@EXAME_FULL ULTRASSONOGRAFIA TRANSVAGINAL TESTE

@@TEMPLATE Transvaginal Teste (padrão)
ULTRASSONOGRAFIA TRANSVAGINAL TESTE
Técnica: exame de teste.

Relatório:

Colo de teste normal.
Útero de teste em anteversão.

Endométrio de teste, conjunto medindo cerca de * mm de espessura máxima.

Linha com dois campos: * mm e * mm.

Texto de teste: **.
Decimal de teste: *,* cm.
Opcao de teste: ?[alfa|beta].

*****Linha crítica de teste medindo * mm.

Ovários de teste não visualizados.

Considerações gerais: texto de teste.

##SECTION Endometrio
@@SUBSTITUI = Endométrio
Frase endometrio local:
Endométrio substituído de teste.

Frase endometrio abaixo:
@@ABAIXO_DE = Endométrio
Frase abaixo do endometrio de teste.

@@EXAME Transvaginal Obstetrica Teste
@@EXAME_FULL TRANSVAGINAL OBSTETRICA TESTE

@@TEMPLATE Transvaginal Obstetrica Teste (padrão)
TRANSVAGINAL OBSTETRICA TESTE
Técnica: exame obstétrico de teste.

Relatório:

Saco gestacional de teste.

Considerações gerais: texto de teste.

##SECTION Saco gestacional
Saco 0:
Não foi identificada imagem sugestiva de gestação tópica de teste neste exame.

Saco medida:
Saco de teste medindo * mm.
'''
R = []
ERR = []
M = 'Transvaginal Teste (padrão)'
SACO = u'Não foi identificada imagem sugestiva de gestação tópica de teste neste exame.'
ENDO = u'Endométrio de teste, conjunto medindo cerca de'


def ck(n, c, i=''):
    R.append(bool(c))
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500]))
    sys.stdout.flush()


f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False)
f.write(BANK.replace('\n', '\r\n').encode('utf-8'))
f.close()

DUMP = '''() => {
  var ed = document.getElementById('editor'), ds = ed.querySelectorAll('div'), i, lines = [], fields = [];
  for (i = 0; i < ds.length; i++) {
    if (ds[i].querySelector('div')) { continue; }
    lines.push({ t: (ds[i].textContent || '').replace(/\\u00a0/g, ' '), html: ds[i].innerHTML,
                 fld: ds[i].querySelectorAll('.fld').length, cls: ds[i].className || '' });
  }
  var fs = ed.querySelectorAll('.fld');
  for (i = 0; i < fs.length; i++) {
    fields.push({ t: fs[i].textContent, html: fs[i].outerHTML, ok: /\\bf-ok\\b/.test(fs[i].className || ''),
                  typ: fs[i].getAttribute('data-t') });
  }
  return { nFld: fs.length, fields: fields, lines: lines, place: UFTest.S.lastPlacement,
           text: UFTest.reportText() };
}'''


def st(pg):
    return pg.evaluate(DUMP)


def find_line(d, start):
    for ln in d['lines']:
        if ln['t'].startswith(start):
            return ln
    return None


def has_phrase(d, text):
    for ln in d['lines']:
        if text in ln['t']:
            return True
    return False


def field_in(ln):
    return ln and ln['fld'] >= 1 and 'class="fld' in ln['html']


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
    pg.wait_for_timeout(400)
    return pg


def insert_title(pg, title):
    pg.evaluate('''(t) => {
      var T = UFTest, names = T.examNames(), e, i, j, secs;
      for (e = 0; e < names.length; e++) {
        secs = T.examSections(names[e]);
        for (i = 0; i < secs.length; i++) {
          for (j = 0; j < secs[i].cards.length; j++) {
            var c = secs[i].cards[j];
            if (c.ph.title === t) { c.dispSec = secs[i].name; T.S.phraseIndex[c.id] = c; T.insertCard(c.id); return; }
          }
        }
      }
    }''', title)
    pg.wait_for_timeout(280)


def click_fld(pg, n=0):
    pg.locator('#editor .fld').nth(n).click()
    pg.wait_for_timeout(140)


def caret_end(pg, start):
    pg.evaluate('''(t) => {
      var ds = document.querySelectorAll('#editor div'), i, d = null;
      for (i = 0; i < ds.length; i++) {
        if (!ds[i].querySelector('div') && (ds[i].textContent || '').indexOf(t) === 0) { d = ds[i]; break; }
      }
      var r = document.createRange(); r.selectNodeContents(d); r.collapse(false);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r);
      document.getElementById('editor').focus(); UFTest.S.userCaret = true;
    }''', start)
    pg.wait_for_timeout(40)


def caret_start(pg, start):
    pg.evaluate('''(t) => {
      var ds = document.querySelectorAll('#editor div'), i, d = null;
      for (i = 0; i < ds.length; i++) {
        if (!ds[i].querySelector('div') && (ds[i].textContent || '').indexOf(t) === 0) { d = ds[i]; break; }
      }
      var r = document.createRange(); r.selectNodeContents(d); r.collapse(true);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r);
      document.getElementById('editor').focus(); UFTest.S.userCaret = true;
    }''', start)
    pg.wait_for_timeout(40)


def idx_line(d, start):
    for i, ln in enumerate(d['lines']):
        if ln['t'].startswith(start):
            return i
    return -1


with sync_playwright() as p:
    b = p.chromium.launch()

    # 1) cenário da captura: campo vazio clicado, frase de outro exame inserida abaixo
    pg = fresh(b)
    d0 = st(pg)
    ck('1 modelo carrega com o campo vazio do parágrafo', field_in(find_line(d0, ENDO)) and d0['nFld'] == 7, d0)
    click_fld(pg, 0)
    ck('1 clique no campo vazio seleciona o placeholder', pg.evaluate('getSelection().toString()') in ('___',), pg.evaluate('getSelection().toString()'))
    pg.click('#tabFrases'); pg.wait_for_timeout(150)
    pg.fill('#navSearch', 'saco 0'); pg.wait_for_timeout(250)
    pg.locator('button.pcard').first.dblclick(); pg.wait_for_timeout(300)
    d = st(pg)
    endo = find_line(d, ENDO)
    ck('1 campo vazio permanece depois de inserir a frase abaixo', field_in(endo) and '___' in (endo['html'] if endo else ''), d)
    ck('1 texto do parágrafo continua com o campo entre as palavras vizinhas', endo and 'cerca de' in endo['t'] and 'mm de espessura' in endo['t'] and endo['fld'] == 1, endo)
    ck('1 frase entra logo abaixo do parágrafo', has_phrase(d, SACO) and idx_line(d, SACO) == idx_line(d, ENDO) + 1, d)
    ck('1 demais campos do laudo permanecem', d['nFld'] == 7, d)
    pg.close()

    # 2) caret no fim do parágrafo (sem clicar no campo): inserir abaixo
    pg = fresh(b)
    caret_end(pg, ENDO)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    ck('2 caret no fim do parágrafo: campo permanece e a frase entra abaixo', field_in(find_line(d, ENDO)) and idx_line(d, SACO) == idx_line(d, ENDO) + 1, d)
    pg.close()

    # 3) caret no início da linha seguinte: frase acima dessa linha, abaixo do parágrafo com campo
    pg = fresh(b)
    caret_start(pg, u'Ovários de teste')
    insert_title(pg, 'Saco 0')
    d = st(pg)
    ck('3 inserir acima da linha seguinte: campo do parágrafo de cima permanece', field_in(find_line(d, ENDO)) and has_phrase(d, SACO), d)
    pg.close()

    # 4) campo já preenchido: clique simples não seleciona o valor; inserir mantém o valor
    pg = fresh(b)
    click_fld(pg, 0); pg.keyboard.type('12'); pg.wait_for_timeout(120)
    click_fld(pg, 0)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    endo = find_line(d, ENDO)
    ck('4 campo preenchido (clique simples) permanece com o valor', endo and endo['fld'] == 1 and '12' in endo['html'] and 'f-ok' in endo['html'], endo)
    pg.close()

    # 5) campo preenchido: duplo clique seleciona o valor; inserir não pode apagar o campo
    pg = fresh(b)
    click_fld(pg, 0); pg.keyboard.type('12'); pg.wait_for_timeout(120)
    pg.locator('#editor .fld').first.dblclick(); pg.wait_for_timeout(100)
    ck('5 duplo clique no campo preenchido seleciona o valor', pg.evaluate('getSelection().toString()') == '12', pg.evaluate('getSelection().toString()'))
    insert_title(pg, 'Saco 0')
    d = st(pg)
    endo = find_line(d, ENDO)
    ck('5 campo preenchido (duplo clique) permanece com o valor', endo and endo['fld'] == 1 and '>12<' in endo['html'], endo)
    pg.close()

    # 6) dois campos no mesmo parágrafo: clicar o primeiro e inserir
    pg = fresh(b)
    click_fld(pg, 1)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    two = find_line(d, u'Linha com dois campos')
    ck('6 dois campos no mesmo parágrafo: os dois permanecem', two and two['fld'] == 2, two)
    ck('6 o campo do parágrafo de cima também permanece', field_in(find_line(d, ENDO)), d)
    pg.close()

    # 7) campo em linha crítica
    pg = fresh(b)
    click_fld(pg, 6)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    crit = find_line(d, u'Linha crítica de teste')
    ck('7 campo da linha crítica permanece', crit and crit['fld'] == 1 and 'crit' in crit['cls'], crit)
    pg.close()

    # 8) frase com @@ABAIXO_DE depois de clicar o campo
    pg = fresh(b)
    click_fld(pg, 0)
    insert_title(pg, u'Frase endometrio abaixo')
    d = st(pg)
    ck('8 @@ABAIXO_DE: campo permanece e a frase entra abaixo', field_in(find_line(d, ENDO)) and has_phrase(d, u'Frase abaixo do endometrio de teste.'), d)
    pg.close()

    # 9) @@SUBSTITUI do parágrafo padrão ainda troca o texto (o campo do modelo sai com o parágrafo)
    pg = fresh(b)
    click_fld(pg, 0)
    insert_title(pg, u'Frase endometrio local')
    d = st(pg)
    ck('9 @@SUBSTITUI troca o parágrafo padrão', find_line(d, ENDO) is None and has_phrase(d, u'Endométrio substituído de teste.'), d)
    ck('9 @@SUBSTITUI não apaga os campos das outras linhas', d['nFld'] == 6, d)
    pg.close()

    # 10) desfazer / refazer
    pg = fresh(b)
    click_fld(pg, 0)
    insert_title(pg, 'Saco 0')
    pg.keyboard.press('Control+z'); pg.wait_for_timeout(220)
    d = st(pg)
    ck('10 desfazer tira a frase e mantém o campo', field_in(find_line(d, ENDO)) and not has_phrase(d, SACO), d)
    pg.keyboard.press('Control+y'); pg.wait_for_timeout(220)
    d = st(pg)
    ck('10 refazer recoloca a frase e o campo continua', field_in(find_line(d, ENDO)) and has_phrase(d, SACO), d)
    pg.close()

    # 11) frase inserida que também tem campo
    pg = fresh(b)
    click_fld(pg, 0)
    insert_title(pg, 'Saco medida')
    d = st(pg)
    ck('11 campo do parágrafo permanece', field_in(find_line(d, ENDO)), d)
    ck('11 a frase nova entra com o próprio campo', find_line(d, u'Saco de teste medindo') and find_line(d, u'Saco de teste medindo')['fld'] == 1, d)
    ck('11 total de campos = 8', d['nFld'] == 8, d)
    pg.close()

    # 12) campo de texto, decimal e escolha
    pg = fresh(b)
    click_fld(pg, 3)  # texto
    insert_title(pg, 'Saco 0')
    d = st(pg)
    tx = find_line(d, u'Texto de teste')
    ck('12 campo de texto vazio permanece', tx and tx['fld'] == 1, tx)
    pg.close()

    pg = fresh(b)
    click_fld(pg, 4)  # decimal
    insert_title(pg, 'Saco 0')
    d = st(pg)
    dc = find_line(d, u'Decimal de teste')
    ck('12 campo decimal vazio permanece', dc and dc['fld'] == 1, dc)
    pg.close()

    pg = fresh(b)
    click_fld(pg, 5)  # escolha
    pg.keyboard.press('Escape'); pg.wait_for_timeout(80)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    op = find_line(d, u'Opcao de teste')
    ck('12 campo de escolha vazio permanece', op and op['fld'] == 1 and 'f-sel' in op['html'], op)
    pg.close()

    pg = fresh(b)
    click_fld(pg, 3); pg.keyboard.type('abc'); pg.wait_for_timeout(100)
    pg.locator('#editor .fld').nth(3).dblclick(); pg.wait_for_timeout(80)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    tx = find_line(d, u'Texto de teste')
    ck('12 campo de texto preenchido (duplo clique) permanece', tx and tx['fld'] == 1 and 'abc' in tx['html'], tx)
    pg.close()

    # 13) inserção de linhas (calculadora) com o campo selecionado
    pg = fresh(b)
    click_fld(pg, 0)
    pg.evaluate("() => UFInsertLines(['Linha inserida de teste da calculadora.'])")
    pg.wait_for_timeout(200)
    d = st(pg)
    ck('13 UFInsertLines com campo selecionado não apaga o campo', field_in(find_line(d, ENDO)) and has_phrase(d, u'Linha inserida de teste da calculadora.'), d)
    pg.close()

    # 14) campo esvaziado de novo (placeholder) + clique + inserir
    pg = fresh(b)
    click_fld(pg, 0); pg.keyboard.type('9'); pg.wait_for_timeout(80)
    pg.locator('#editor .fld').first.click(); pg.wait_for_timeout(60)
    pg.keyboard.press('Backspace'); pg.wait_for_timeout(120)
    html_f = pg.evaluate('document.querySelector("#editor .fld") && document.querySelector("#editor .fld").outerHTML')
    click_fld(pg, 0)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    endo = find_line(d, ENDO)
    ck('14 campo esvaziado volta a placeholder e permanece após inserir', endo and endo['fld'] == 1 and '___' in endo['html'], [html_f, endo])
    pg.close()

    # 15) selecionar uma palavra do parágrafo (fora do campo) e inserir: o campo continua
    pg = fresh(b)
    pg.evaluate('''(t) => {
      var ds = document.querySelectorAll('#editor div'), i, d = null;
      for (i = 0; i < ds.length; i++) {
        if (!ds[i].querySelector('div') && (ds[i].textContent || '').indexOf(t) === 0) { d = ds[i]; break; }
      }
      var tn = d.firstChild, r = document.createRange(); r.setStart(tn, 0); r.setEnd(tn, 10);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r);
      document.getElementById('editor').focus(); UFTest.S.userCaret = true;
    }''', ENDO)
    insert_title(pg, 'Saco 0')
    d = st(pg)
    kept = None
    for ln in d['lines']:
        if 'cerca de' in ln['t'] and 'mm de espessura' in ln['t']:
            kept = ln
            break
    ck('15 seleção de palavra fora do campo: o campo permanece', field_in(kept), [kept, d])
    pg.close()

    ck('sem erros no console', not ERR, ERR)
    b.close()

os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
