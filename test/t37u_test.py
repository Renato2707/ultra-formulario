# -*- coding: utf-8 -*-
"""t37u: revisão de linhas críticas com contorno e desclicar; peso prostático calculado no laudo.
- Confirmar/Remover: o botão clicado ganha contorno discreto; clicar de novo desfaz; dá para
  trocar Confirmar <-> Remover; Remover desfeito devolve o texto e a marca; o rodapé e o
  "assim mesmo" acompanham; a janela fica aberta depois do último item, com Copiar/Gerar/Imprimir
  explícito; Desfazer/Refazer do laudo continua.
- Peso prostático: mesmo elipsoide da C2 (L x AP x T x 0,523), medidas em mm ou cm, na linha
  da próstata e o campo em g na linha seguinte; atualiza ao mudar a medida.
Banco genérico embutido (nenhum texto do banco real, nenhum dado de paciente).
Uso: python test/t37u_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Revisao Teste
@@EXAME_FULL REVISAO TESTE

@@TEMPLATE Revisao Teste (padrão)
REVISAO TESTE
Técnica: texto genérico.

Relatório:

Linha comum de teste.
Medida de teste: * mm.

*****Linha crítica alfa de teste.

Linha comum entre as críticas.

*****Linha crítica beta de teste.

Considerações gerais: texto final.

@@TEMPLATE Revisao Sem Campo Teste
REVISAO SEM CAMPO TESTE
Técnica: texto genérico.

Relatório:

Linha comum de teste.

*****Linha crítica alfa de teste.

Linha comum entre as críticas.

*****Linha crítica beta de teste.

Considerações gerais: texto final.

@@EXAME Prostata Teste
@@EXAME_FULL PROSTATA TESTE

@@TEMPLATE Prostata Abdominal Teste (padrão)
PROSTATA TESTE
Técnica: exame de teste.

Relatório:

Bexiga de teste.
Próstata medindo cerca de * x * x * mm (LxAPxT).
Peso prostático estimado em * g (+- 10%).

Considerações gerais: texto de teste.

@@TEMPLATE Prostata Cm Teste
PROSTATA CM TESTE
Técnica: exame de teste.

Relatório:

Próstata medindo cerca de *,* x *,* x *,* cm (LxAPxT).
Peso prostático estimado em * g (+- 10%).

Considerações gerais: texto de teste.

@@TEMPLATE Prostata Mesma Linha Teste
PROSTATA MESMA LINHA TESTE
Técnica: exame de teste.

Relatório:

Próstata medindo cerca de * x * x * mm (LxAPxT). Peso prostático estimado em * g (+- 10%).

Considerações gerais: texto de teste.
'''
R = []
ERR = []
MREV = 'Revisao Teste (padrão)'
MPR = 'Prostata Abdominal Teste (padrão)'
MPRCM = 'Prostata Cm Teste'
MPRSL = 'Prostata Mesma Linha Teste'
MSEM = 'Revisao Sem Campo Teste'
ALFA = u'Linha crítica alfa de teste.'
BETA = u'Linha crítica beta de teste.'


def ck(n, c, i=''):
    R.append(bool(c))
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500]))
    sys.stdout.flush()


f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False)
f.write(BANK.replace('\n', '\r\n').encode('utf-8'))
f.close()


def peso(l, ap, t, cm=False):
    mm = 10 if cm else 1
    return int(round(l * mm * ap * mm * t * mm * 0.523 / 1000.0))


def fresh(b, model):
    c = b.new_context(viewport={'width': 1400, 'height': 900}, permissions=['clipboard-read', 'clipboard-write'])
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
    return pg


def report(pg):
    return pg.evaluate('UFTest.reportText()').replace('\r', '')


def pend(pg):
    return pg.evaluate('UFTest.critState().pend.length + UFTest.critState().instr.length')


def footer(pg):
    return pg.evaluate("""() => { var b = document.getElementById('btnCritCount'); return b && !b.hidden ? b.textContent : ''; }""")


def crit_info(pg, pat):
    return pg.evaluate('''(p) => {
      var ls = UFTest.editorLines(), i;
      for (i = 0; i < ls.length; i++) {
        var t = UFTest.lineText(ls[i]);
        if (t.indexOf(p) >= 0) {
          return { t: t, crit: /\\bcrit\\b/.test(ls[i].className || ''), ok: /\\bcrit-ok\\b/.test(ls[i].className || '') };
        }
      }
      return null;
    }''', pat)


def item(pg, n):
    return pg.locator('#modalBody .chk-item').nth(n)


def btn_on(pg, n, act):
    return pg.evaluate('''(a) => {
      var box = document.querySelectorAll('#modalBody .chk-item')[a[0]];
      var b = box && box.querySelector('[data-a="' + a[1] + '"]');
      return !!(b && (' ' + b.className + ' ').indexOf(' on ') >= 0);
    }''', [n, act])


def outline_w(pg, n, act):
    return item(pg, n).locator('[data-a="%s"]' % act).evaluate(
        "e => { var s = getComputedStyle(e); return [s.outlineStyle, s.outlineWidth, s.outlineColor]; }")


def open_copy(pg):
    pg.evaluate("navigator.clipboard.writeText('VAZIO')")
    pg.click('#btnCopy')
    pg.wait_for_timeout(300)


def line_of(pg, start):
    for ln in report(pg).split('\n'):
        if ln.startswith(start) or start in ln:
            return ln
    return ''


def nflds(pg, start):
    return pg.evaluate('''(s) => { var all = [].slice.call(document.querySelectorAll('#editor .fld')), out = [];
      all.forEach(function (f, i) { var n = f; while (n && n.nodeName !== 'DIV') { n = n.parentNode; }
        if ((n.textContent || '').indexOf(s) >= 0) { out.push(i); } }); return out; }''', start)


def typ(pg, idx, txt):
    bb = pg.locator('#editor .fld').nth(idx).bounding_box()
    pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2)
    pg.wait_for_timeout(60)
    pg.keyboard.type(txt)
    pg.wait_for_timeout(120)


def retyp(pg, idx, txt):
    pg.evaluate('''(i) => { var f = document.querySelectorAll('#editor .fld')[i], r = document.createRange(); r.selectNodeContents(f);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''', idx)
    pg.keyboard.type(txt)
    pg.wait_for_timeout(150)


def fill_triple(pg, start, vals):
    ix = nflds(pg, start)
    for k, v in enumerate(vals):
        typ(pg, ix[k], v)
    pg.wait_for_timeout(200)
    return ix


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ['UF_BROWSER']) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # ===== 1) Confirmar + contorno + desclicar =====
    pg = fresh(b, MREV)
    ck('1 duas críticas pendentes no modelo', pend(pg) == 2, pend(pg))
    n0 = pend(pg)
    ft0 = footer(pg)
    open_copy(pg)
    ck('1 janela de revisão abre', pg.inner_text('#modalTitle').startswith(u'Linhas críticas'), pg.inner_text('#modalTitle'))
    ck('1 dois itens na revisão', pg.locator('#modalBody .chk-item').count() == 2)
    ck('1 "assim mesmo" começa desativado', pg.locator('[data-a=anyway]').is_disabled())
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('1 item continua visível depois de Confirmar', pg.locator('#modalBody .chk-item').count() == 2 and item(pg, 0).is_visible())
    ck('1 Confirmar ganha a classe on', btn_on(pg, 0, 'ok'))
    ow = outline_w(pg, 0, 'ok')
    ck('1 Confirmar fica com contorno discreto', ow[0] not in ('none', '') and ow[1] not in ('0px', ''), ow)
    ck('1 botões do item continuam clicáveis', not item(pg, 0).locator('[data-a=ok]').is_disabled() and not item(pg, 0).locator('[data-a=rm]').is_disabled())
    ck('1 Remover do mesmo item sem contorno', not btn_on(pg, 0, 'rm'))
    ca = crit_info(pg, ALFA)
    ck('1 linha alfa confirmada no laudo', ca and ca['ok'] and ca['crit'], ca)
    ck('1 rodapé perde uma pendência', pend(pg) == n0 - 1, (pend(pg), footer(pg), ft0))
    ck('1 "assim mesmo" ainda bloqueado', pg.locator('[data-a=anyway]').is_disabled())
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('1 desclicar Confirmar tira o contorno', not btn_on(pg, 0, 'ok'))
    ow = outline_w(pg, 0, 'ok')
    ck('1 desclicar Confirmar tira o outline visível', ow[0] in ('none', '') or ow[1] in ('0px', ''), ow)
    ca = crit_info(pg, ALFA)
    ck('1 desclicar Confirmar devolve a linha a pendente', ca and ca['crit'] and not ca['ok'] and pend(pg) == n0, (ca, pend(pg)))
    ck('1 texto da linha alfa permanece', ALFA in report(pg), report(pg))
    ck('1 rodapé volta a 2 críticas', '2' in footer(pg), footer(pg))
    pg.close()

    # ===== 2) Remover + contorno + desclicar restaura texto e marca =====
    pg = fresh(b, MREV)
    open_copy(pg)
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('2 item continua visível depois de Remover', item(pg, 0).is_visible() and ALFA in item(pg, 0).inner_text())
    ck('2 Remover ganha a classe on', btn_on(pg, 0, 'rm'))
    ow = outline_w(pg, 0, 'rm')
    ck('2 Remover fica com contorno discreto', ow[0] not in ('none', '') and ow[1] not in ('0px', ''), ow)
    ck('2 linha alfa sai do laudo', ALFA not in report(pg), report(pg))
    ck('2 beta continua no laudo', BETA in report(pg), report(pg))
    ck('2 pendências caem para 1', pend(pg) == 1, pend(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('2 desclicar Remover tira o contorno', not btn_on(pg, 0, 'rm'))
    ow = outline_w(pg, 0, 'rm')
    ck('2 desclicar Remover tira o outline visível', ow[0] in ('none', '') or ow[1] in ('0px', ''), ow)
    ck('2 desclicar Remover devolve o texto da linha', ALFA in report(pg), report(pg))
    ca = crit_info(pg, ALFA)
    ck('2 linha restaurada volta marcada e pendente', ca and ca['crit'] and not ca['ok'] and pend(pg) == 2, (ca, pend(pg)))
    ck('2 ordem: alfa antes de beta', report(pg).find(ALFA) < report(pg).find(BETA), report(pg))
    pg.close()

    # ===== 3) alternar Confirmar / Remover =====
    pg = fresh(b, MREV)
    open_copy(pg)
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('3 Confirmar depois Remover: só Remover com contorno', btn_on(pg, 0, 'rm') and not btn_on(pg, 0, 'ok'))
    ck('3 Confirmar depois Remover: linha sai do laudo', ALFA not in report(pg), report(pg))
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('3 Remover depois Confirmar: só Confirmar com contorno', btn_on(pg, 0, 'ok') and not btn_on(pg, 0, 'rm'))
    ca = crit_info(pg, ALFA)
    ck('3 Remover depois Confirmar: texto volta e fica confirmado', ca and ca['ok'] and ALFA in report(pg), (ca, report(pg)))
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    ck('3 desclicar no fim deixa pendente de novo', pend(pg) == 2 and not btn_on(pg, 0, 'ok'), pend(pg))
    pg.close()

    # ===== 4) liberação do botão de ação; desclicar volta a bloquear =====
    pg = fresh(b, MREV)
    open_copy(pg)
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    item(pg, 1).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('4 revisadas as duas, "Copiar assim mesmo" libera', pg.is_visible('#modalBack') and not pg.locator('[data-a=anyway]').is_disabled())
    ck('4 nada copiado antes da escolha', pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    ck('4 rodapé sem crítica pendente', pend(pg) == 0, (pend(pg), footer(pg)))
    item(pg, 1).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('4 desclicar Remover da segunda volta a bloquear "assim mesmo"', pg.locator('[data-a=anyway]').is_disabled() and pend(pg) == 1, pend(pg))
    ck('4 beta restaurada ao desclicar', BETA in report(pg), report(pg))
    item(pg, 1).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('4 confirmar a segunda libera de novo', not pg.locator('[data-a=anyway]').is_disabled())
    pg.locator('[data-a=anyway]').click()
    pg.wait_for_timeout(300)
    copied = pg.evaluate('navigator.clipboard.readText()')
    ck('4 Copiar assim mesmo copia o laudo revisado', ALFA in copied and BETA in copied, copied)
    pg.close()

    # ===== 4b) sem campos vazios: janela fica aberta; Copiar explícito; desclicar o último item =====
    pg = fresh(b, MSEM)
    open_copy(pg)
    ck('4b sem campos: botão Copiar no rodapé, ainda desativado', pg.locator('[data-a=go]').count() == 1 and pg.locator('[data-a=go]').is_disabled() and pg.locator('[data-a=go]').inner_text().strip() == 'Copiar')
    ck('4b sem campos: não há "assim mesmo"', pg.locator('[data-a=anyway]').count() == 0)
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    item(pg, 1).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('4b último Confirmar mantém a revisão aberta', pg.is_visible('#modalBack') and pg.inner_text('#modalTitle').startswith(u'Linhas críticas'))
    ck('4b nada copiado só por revisar o último item', pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    ck('4b Copiar fica ativo e o último Confirmar continua com contorno', not pg.locator('[data-a=go]').is_disabled() and btn_on(pg, 1, 'ok'))
    item(pg, 1).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('4b desclicar o último item volta a pendente e desativa Copiar', pend(pg) == 1 and pg.locator('[data-a=go]').is_disabled() and not btn_on(pg, 1, 'ok'), pend(pg))
    item(pg, 1).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('4b Remover o último item também mantém a janela e libera Copiar', pg.is_visible('#modalBack') and not pg.locator('[data-a=go]').is_disabled() and BETA not in report(pg), report(pg))
    item(pg, 1).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('4b desclicar Remover do último item restaura texto e marca', BETA in report(pg) and pend(pg) == 1 and pg.locator('[data-a=go]').is_disabled(), (report(pg), pend(pg)))
    item(pg, 1).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    pg.locator('[data-a=go]').click()
    pg.wait_for_timeout(300)
    copied = pg.evaluate('navigator.clipboard.readText()')
    ck('4b Copiar no rodapé copia e fecha a janela', ALFA in copied and BETA in copied and pg.evaluate("document.getElementById('modalBack').hidden"), copied)
    pg.close()

    # ===== 4c) aviso de campos vazios desligado: mesmo botão explícito =====
    pg = fresh(b, MREV)
    pg.evaluate('UFTest.S.settings.warnFields = false')
    open_copy(pg)
    ck('4c aviso desligado: Copiar explícito, sem "assim mesmo"', pg.locator('[data-a=go]').count() == 1 and pg.locator('[data-a=anyway]').count() == 0)
    item(pg, 0).locator('[data-a=ok]').click(); pg.wait_for_timeout(150)
    item(pg, 1).locator('[data-a=ok]').click(); pg.wait_for_timeout(200)
    ck('4c último item não copia sozinho', pg.is_visible('#modalBack') and pg.evaluate('navigator.clipboard.readText()') == 'VAZIO' and not pg.locator('[data-a=go]').is_disabled())
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ck('4c Cancelar/Escape fecha sem copiar', pg.evaluate("document.getElementById('modalBack').hidden") and pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    pg.close()

    # ===== 4d) Gerar e Imprimir usam o mesmo botão explícito =====
    pg = fresh(b, MSEM)
    pg.click('#btnGen'); pg.wait_for_timeout(300)
    ck('4d Gerar: botão do rodapé diz Gerar e começa desativado', pg.locator('[data-a=go]').inner_text().strip() == 'Gerar' and pg.locator('[data-a=go]').is_disabled())
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
    pg.click('#btnPrint'); pg.wait_for_timeout(300)
    ck('4d Imprimir: botão do rodapé diz Imprimir e começa desativado', pg.locator('[data-a=go]').inner_text().strip() == 'Imprimir' and pg.locator('[data-a=go]').is_disabled())
    pg.close()

    # ===== 5) Editar =====
    pg = fresh(b, MREV)
    open_copy(pg)
    item(pg, 0).locator('[data-a=edit]').click()
    pg.wait_for_timeout(250)
    ck('5 Editar fecha a revisão e vai à linha', pg.evaluate("document.getElementById('modalBack').hidden") and ALFA in report(pg))
    pg.close()
    pg = fresh(b, MREV)
    open_copy(pg)
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(200)
    item(pg, 0).locator('[data-a=edit]').click()
    pg.wait_for_timeout(250)
    ck('5 Editar depois de Remover devolve a linha e fecha a revisão',
       pg.evaluate("document.getElementById('modalBack').hidden") and ALFA in report(pg) and pend(pg) == 2, (report(pg), pend(pg)))
    pg.close()

    # ===== 6) Desfazer / Refazer =====
    pg = fresh(b, MREV)
    a0 = report(pg)
    open_copy(pg)
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(200)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    ck('6 Confirmar tira a pendência', pend(pg) == 1, pend(pg))
    pg.click('#editor')
    pg.keyboard.press('Control+z')
    pg.wait_for_timeout(250)
    ck('6 Ctrl+Z desfaz a confirmação', pend(pg) == 2 and crit_info(pg, ALFA) and not crit_info(pg, ALFA)['ok'], (pend(pg), crit_info(pg, ALFA)))
    pg.keyboard.press('Control+y')
    pg.wait_for_timeout(250)
    ck('6 Ctrl+Y refaz a confirmação', pend(pg) == 1 and crit_info(pg, ALFA) and crit_info(pg, ALFA)['ok'], (pend(pg), crit_info(pg, ALFA)))
    pg.close()
    pg = fresh(b, MREV)
    open_copy(pg)
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(200)
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(200)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    ck('6 desclicar Remover deixa o laudo como no início', ALFA in report(pg) and pend(pg) == 2, report(pg))
    pg.click('#editor')
    pg.keyboard.press('Control+z')
    pg.wait_for_timeout(250)
    ck('6 Ctrl+Z depois de desclicar volta a tirar a linha (passo do desfazer)', ALFA not in report(pg), report(pg))
    pg.keyboard.press('Control+y')
    pg.wait_for_timeout(250)
    ck('6 Ctrl+Y devolve a linha restaurada', ALFA in report(pg) and pend(pg) == 2, (report(pg), pend(pg)))
    pg.close()

    # ===== 7) peso prostático em mm (duas linhas, como na captura) =====
    pg = fresh(b, MPR)
    ck('7 peso em branco antes das medidas', 'Peso prostático estimado em ___ g' in report(pg), report(pg))
    fill_triple(pg, u'Próstata medindo', ['35', '40'])
    ck('7 falta uma medida: peso continua em branco', 'estimado em ___ g' in report(pg), line_of(pg, u'Peso'))
    ix = nflds(pg, u'Próstata medindo')
    typ(pg, ix[2], '35')
    pg.wait_for_timeout(250)
    w = peso(35, 40, 35)
    ck('7 35x40x35 mm -> %d g' % w, ('estimado em %d g' % w) in report(pg), line_of(pg, u'Peso'))
    retyp(pg, ix[0], '40')
    pg.wait_for_timeout(250)
    w2 = peso(40, 40, 35)
    ck('7 mudar a medida recalcula o peso (-> %d g)' % w2, ('estimado em %d g' % w2) in report(pg), line_of(pg, u'Peso'))
    pg.evaluate('''(i) => { var f = document.querySelectorAll('#editor .fld')[i], r = document.createRange(); r.selectNodeContents(f);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''', ix[0])
    pg.keyboard.press('Backspace')
    pg.wait_for_timeout(250)
    ck('7 apagar medida devolve o peso ao campo vazio', 'estimado em ___ g' in report(pg), line_of(pg, u'Peso'))
    pg.close()

    # ===== 8) peso prostático em cm =====
    pg = fresh(b, MPRCM)
    fill_triple(pg, u'Próstata medindo', ['3,5', '4,0', '3,5'])
    pg.wait_for_timeout(250)
    wc = peso(3.5, 4.0, 3.5, cm=True)
    ck('8 3,5x4,0x3,5 cm -> %d g' % wc, ('estimado em %d g' % wc) in report(pg), line_of(pg, u'Peso'))
    ck('8 cm e mm equivalentes (mesmo 35x40x35)', wc == peso(35, 40, 35), (wc, peso(35, 40, 35)))
    ix = nflds(pg, u'Próstata medindo')
    retyp(pg, ix[1], '4,5')
    pg.wait_for_timeout(250)
    wc2 = peso(3.5, 4.5, 3.5, cm=True)
    ck('8 mudar medida em cm recalcula (-> %d g)' % wc2, ('estimado em %d g' % wc2) in report(pg), line_of(pg, u'Peso'))
    pg.close()

    # ===== 9) medidas e peso na mesma linha =====
    pg = fresh(b, MPRSL)
    fill_triple(pg, u'Próstata medindo', ['35', '40', '35'])
    pg.wait_for_timeout(250)
    ck('9 mesma linha: peso %d g' % w, ('estimado em %d g' % w) in report(pg), report(pg))
    pg.close()

    # ===== 10) volume em cm³ continua igual; peso fetal não é confundido =====
    pg = fresh(b, MPR)
    fill_triple(pg, u'Próstata medindo', ['35', '40', '35'])
    ck('10 próstata não inventa campo de volume', 'cm³' not in report(pg), report(pg))
    pg.evaluate('UFCalc.open()')
    pg.uncheck('#ucAuto')
    pg.wait_for_timeout(150)
    ck('10 desligar o cálculo limpa o peso automático', 'estimado em ___ g' in report(pg), line_of(pg, u'Peso'))
    pg.check('#ucAuto')
    pg.wait_for_timeout(150)
    ck('10 religar recalcula o peso', ('estimado em %d g' % w) in report(pg), line_of(pg, u'Peso'))
    pg.close()

    ck('sem erros no console', not ERR, ERR)
    b.close()

os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
