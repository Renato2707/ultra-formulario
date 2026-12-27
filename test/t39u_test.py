# -*- coding: utf-8 -*-
"""t39u: rodapé da revisão obrigatória acompanha a contagem de campos vazios.
- Remover uma linha crítica com campo vazio pode zerar a contagem: somem
  "0 campo(s) vazio(s)." e "Voltar e preencher"; aparece Copiar/Gerar/Imprimir.
- Desclicar Remover devolve a linha e o rodapé de campos vazios.
- Campos vazios fora da linha removida: a contagem cai, mas o aviso permanece.
- Aviso de campos vazios desligado: rodapé limpo da ação, como no t37u.
- Preserva t37u: contorno, desclicar, janela aberta depois do último item,
  Cancelar e × fecham sem executar a ação.
Banco genérico embutido (nenhum texto do banco real, nenhum dado de paciente).
Uso: python test/t39u_test.py   (precisa playwright + chromium)"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Revisao Campos Teste
@@EXAME_FULL REVISAO CAMPOS TESTE

@@TEMPLATE Critica Com Campo Teste (padrão)
REVISAO CAMPOS TESTE
Técnica: texto genérico.

Relatório:

Linha comum de teste.

*****Linha crítica alfa de teste: *.

Considerações gerais: texto final.

@@TEMPLATE Duas Criticas Campo Teste
DUAS CRITICAS CAMPO TESTE
Técnica: texto genérico.

Relatório:

Linha comum de teste.

*****Linha crítica alfa de teste: *.

Linha comum entre as críticas.

*****Linha crítica beta de teste.

Considerações gerais: texto final.

@@TEMPLATE Campo Fora Da Critica Teste
CAMPO FORA DA CRITICA TESTE
Técnica: texto genérico.

Relatório:

Medida de teste: * mm.

*****Linha crítica alfa de teste: *.

Considerações gerais: texto final.
'''
R = []
ERR = []
M1 = 'Critica Com Campo Teste (padrão)'
M2 = 'Duas Criticas Campo Teste'
M3 = 'Campo Fora Da Critica Teste'
ALFA = u'Linha crítica alfa de teste'
BETA = u'Linha crítica beta de teste'


def ck(n, c, i=''):
    R.append(bool(c))
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500]))
    sys.stdout.flush()


f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False)
f.write(BANK.replace('\n', '\r\n').encode('utf-8'))
f.close()


def fresh(b, model):
    c = b.new_context(viewport={'width': 1400, 'height': 900}, permissions=['clipboard-read', 'clipboard-write'], accept_downloads=True)
    pg = c.new_page()
    pg.set_default_timeout(15000)
    pg.downloads = []
    pg.on('download', lambda d: pg.downloads.append(d.suggested_filename))
    pg.on('console', lambda m: m.type == 'error' and ERR.append(m.text))
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.add_init_script('window.__printed = 0; window.print = function () { window.__printed++; };'
                       'window.__saved = null; window.showSaveFilePicker = function (o) {'
                       '  window.__saved = (o && o.suggestedName) || true;'
                       '  return Promise.resolve({ name: (o && o.suggestedName) || "laudo.txt", createWritable: function () {'
                       '    return Promise.resolve({ write: function () { return Promise.resolve(); }, close: function () { return Promise.resolve(); } });'
                       '  }});'
                       '};')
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


def nempty(pg):
    return pg.evaluate("""() => { var f = document.querySelectorAll('#editor .fld'), n = 0, i, t;
      for (i = 0; i < f.length; i++) {
        t = (f[i].textContent || '').replace(/^\\s+|\\s+$/g, '');
        if (!t || t === '___' || /^\\*+$/.test(t)) { n++; }
      }
      return n; }""")


def item(pg, n):
    return pg.locator('#modalBody .chk-item').nth(n)


def btn_on(pg, n, act):
    return pg.evaluate('''(a) => {
      var box = document.querySelectorAll('#modalBody .chk-item')[a[0]];
      var b = box && box.querySelector('[data-a="' + a[1] + '"]');
      return !!(b && (' ' + b.className + ' ').indexOf(' on ') >= 0);
    }''', [n, act])


def foot_txt(pg):
    return pg.evaluate("""() => { var cf = document.querySelector('#modalBody .chk-fields'); return cf ? cf.textContent : ''; }""")


def modal_open(pg):
    return pg.evaluate("!document.getElementById('modalBack').hidden")


def open_act(pg, sel):
    if sel == '#btnCopy':
        pg.evaluate("navigator.clipboard.writeText('VAZIO')")
    pg.click(sel)
    pg.wait_for_timeout(300)


def clean_go(pg, verb):
    go = pg.locator('[data-a=go]')
    return (go.count() == 1 and go.inner_text().strip() == verb
            and pg.locator('[data-a=anyway]').count() == 0
            and pg.locator('[data-a=fill]').count() == 0
            and u'campo(s) vazio' not in foot_txt(pg)
            and u'Voltar e preencher' not in foot_txt(pg))


def empty_foot(pg, n, verb, reviewed=False):
    txt = foot_txt(pg)
    anyb = pg.locator('[data-a=anyway]')
    want = (u'Linhas críticas revisadas. ' if reviewed else u'') + (u'%d campo(s) vazio(s).' % n)
    return (want in txt
            and pg.locator('[data-a=fill]').count() == 1
            and anyb.count() == 1
            and anyb.inner_text().strip() == (verb + u' assim mesmo')
            and pg.locator('[data-a=go]').count() == 0
            and u'0 campo(s) vazio' not in txt)


def finish_gen(pg):
    pg.locator('[data-a=go]').click()
    pg.wait_for_timeout(500)
    if pg.query_selector('#genName'):
        pg.click('#genOk')
        pg.wait_for_timeout(600)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ['UF_BROWSER']) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # ===== 1) campo vazio só na linha crítica: Remover zera e troca o rodapé =====
    pg = fresh(b, M1)
    ck('1 um campo vazio e uma crítica pendente', nempty(pg) == 1 and pend(pg) == 1, (nempty(pg), pend(pg), report(pg)))
    open_act(pg, '#btnCopy')
    ck('1 janela de revisão abre com aviso de campo vazio',
       pg.inner_text('#modalTitle').startswith(u'Linhas críticas') and empty_foot(pg, 1, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled(),
       foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('1 Remover tira a linha e zera os campos vazios', ALFA not in report(pg) and nempty(pg) == 0 and pend(pg) == 0, (report(pg), nempty(pg), pend(pg)))
    ck('1 depois de Remover: some 0 campo(s) e Voltar e preencher; aparece Copiar ativo',
       modal_open(pg) and clean_go(pg, u'Copiar') and not pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    ck('1 Remover ganha o contorno do t37u', btn_on(pg, 0, 'rm'))
    ck('1 nada copiado só por revisar', pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('1 desclicar Remover devolve a linha com o campo vazio', ALFA in report(pg) and nempty(pg) == 1 and pend(pg) == 1, (report(pg), nempty(pg)))
    ck('1 desclicar Remover volta o rodapé de campos vazios, com Copiar assim mesmo desativado',
       empty_foot(pg, 1, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled() and not btn_on(pg, 0, 'rm'), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('1 Remover de novo volta o Copiar limpo e ativo', clean_go(pg, u'Copiar') and not pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    pg.locator('[data-a=go]').click()
    pg.wait_for_timeout(300)
    copied = pg.evaluate('navigator.clipboard.readText()')
    ck('1 Copiar no rodapé copia o laudo sem a linha removida e fecha a janela',
       ALFA not in copied and u'Linha comum de teste.' in copied and not modal_open(pg), copied)
    pg.close()

    # ===== 1b) duas críticas: Remover a do campo zera vazios, Copiar ainda desativado =====
    pg = fresh(b, M2)
    ck('1b campo vazio só na crítica alfa', nempty(pg) == 1 and pend(pg) == 2, (nempty(pg), pend(pg)))
    open_act(pg, '#btnCopy')
    ck('1b abre com 1 campo vazio e Copiar assim mesmo desativado', empty_foot(pg, 1, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('1b Remover alfa zera campos vazios e deixa beta pendente', nempty(pg) == 0 and pend(pg) == 1 and ALFA not in report(pg), (nempty(pg), pend(pg), report(pg)))
    ck('1b Copiar limpo aparece desativado enquanto beta pende',
       clean_go(pg, u'Copiar') and pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    item(pg, 1).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('1b confirmar beta ativa Copiar e mantém a janela',
       modal_open(pg) and clean_go(pg, u'Copiar') and not pg.locator('[data-a=go]').is_disabled() and btn_on(pg, 1, 'ok'), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('1b desclicar Remover de alfa devolve o campo e o aviso, com assim mesmo desativado',
       nempty(pg) == 1 and pend(pg) == 1 and empty_foot(pg, 1, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled(),
       (nempty(pg), pend(pg), foot_txt(pg)))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('1b Remover alfa de novo: Copiar ativo, sem aviso de campo',
       nempty(pg) == 0 and clean_go(pg, u'Copiar') and not pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    pg.close()

    # ===== 2) Confirmar a crítica com campo vazio mantém o aviso; desclicar Confirmar também =====
    pg = fresh(b, M1)
    open_act(pg, '#btnCopy')
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('2 Confirmar não tira o campo vazio: aviso e Copiar assim mesmo ativo',
       nempty(pg) == 1 and empty_foot(pg, 1, u'Copiar', reviewed=True) and not pg.locator('[data-a=anyway]').is_disabled() and btn_on(pg, 0, 'ok'),
       (nempty(pg), foot_txt(pg)))
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('2 desclicar Confirmar volta a pendente e desativa assim mesmo',
       pend(pg) == 1 and empty_foot(pg, 1, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled() and not btn_on(pg, 0, 'ok'),
       (pend(pg), foot_txt(pg)))
    pg.close()

    # ===== 3) Gerar e Imprimir: mesmo rodapé dinâmico e ação explícita =====
    pg = fresh(b, M1)
    open_act(pg, '#btnGen')
    ck('3 Gerar abre com Gerar assim mesmo', empty_foot(pg, 1, u'Gerar') and pg.locator('[data-a=anyway]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('3 Gerar: Remover troca para o botão Gerar ativo', clean_go(pg, u'Gerar') and not pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('3 Gerar: desclicar Remover volta Gerar assim mesmo desativado',
       empty_foot(pg, 1, u'Gerar') and pg.locator('[data-a=anyway]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    finish_gen(pg)
    ck('3 Gerar no rodapé fecha a revisão e gera o arquivo',
       not modal_open(pg) and pg.evaluate('window.__saved'), (pg.evaluate('window.__saved'), report(pg)))
    ck('3 depois de Gerar a linha crítica continua fora do laudo', ALFA not in report(pg), report(pg))
    pg.close()

    pg = fresh(b, M1)
    open_act(pg, '#btnPrint')
    ck('3 Imprimir abre com Imprimir assim mesmo', empty_foot(pg, 1, u'Imprimir') and pg.locator('[data-a=anyway]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('3 Imprimir: Remover troca para o botão Imprimir ativo', clean_go(pg, u'Imprimir') and not pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('3 Imprimir: desclicar Remover volta Imprimir assim mesmo', empty_foot(pg, 1, u'Imprimir'), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    pg.locator('[data-a=go]').click()
    pg.wait_for_timeout(400)
    ck('3 Imprimir no rodapé imprime e fecha a janela',
       not modal_open(pg) and pg.evaluate('window.__printed') >= 1, pg.evaluate('window.__printed'))
    pg.close()

    # ===== 4) campo vazio fora da linha crítica: contagem cai, aviso permanece =====
    pg = fresh(b, M3)
    ck('4 dois campos vazios: um comum e um na crítica', nempty(pg) == 2 and pend(pg) == 1, (nempty(pg), pend(pg), report(pg)))
    open_act(pg, '#btnCopy')
    ck('4 abre com 2 campo(s) vazio(s)', empty_foot(pg, 2, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('4 Remover a crítica deixa 1 campo vazio fora dela', nempty(pg) == 1 and pend(pg) == 0 and ALFA not in report(pg), (nempty(pg), report(pg)))
    ck('4 rodapé atualiza para 1 campo, com Voltar e preencher e Copiar assim mesmo ativo',
       empty_foot(pg, 1, u'Copiar', reviewed=True) and not pg.locator('[data-a=anyway]').is_disabled()
       and u'2 campo(s) vazio' not in foot_txt(pg), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('4 desclicar Remover volta a 2 campos e desativa assim mesmo',
       nempty(pg) == 2 and pend(pg) == 1 and empty_foot(pg, 2, u'Copiar') and pg.locator('[data-a=anyway]').is_disabled(),
       (nempty(pg), foot_txt(pg)))
    pg.close()

    # ===== 5) aviso de campos vazios desligado =====
    pg = fresh(b, M1)
    pg.evaluate('UFTest.S.settings.warnFields = false')
    open_act(pg, '#btnCopy')
    ck('5 aviso desligado: Copiar limpo, sem assim mesmo, mesmo com campo vazio',
       nempty(pg) == 1 and clean_go(pg, u'Copiar') and pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('5 aviso desligado: Remover ativa Copiar, sem texto de campo vazio',
       nempty(pg) == 0 and clean_go(pg, u'Copiar') and not pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(250)
    ck('5 aviso desligado: desclicar Remover desativa Copiar de novo, ainda sem aviso de campo',
       nempty(pg) == 1 and clean_go(pg, u'Copiar') and pg.locator('[data-a=go]').is_disabled(), foot_txt(pg))
    item(pg, 0).locator('[data-a=ok]').click()
    pg.wait_for_timeout(250)
    ck('5 aviso desligado: Confirmar o último item ativa Copiar e não copia sozinho',
       modal_open(pg) and not pg.locator('[data-a=go]').is_disabled() and pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    pg.close()

    # ===== 6) t37u: Cancelar e × fecham sem executar a ação =====
    pg = fresh(b, M1)
    open_act(pg, '#btnCopy')
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(200)
    ck('6 depois de Remover a janela continua aberta', modal_open(pg) and clean_go(pg, u'Copiar'))
    pg.click('#modalFoot .btn')
    pg.wait_for_timeout(200)
    ck('6 Cancelar fecha sem copiar', not modal_open(pg) and pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    pg.close()
    pg = fresh(b, M1)
    open_act(pg, '#btnCopy')
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(200)
    pg.click('#modalX')
    pg.wait_for_timeout(200)
    ck('6 × fecha sem copiar', not modal_open(pg) and pg.evaluate('navigator.clipboard.readText()') == 'VAZIO')
    pg.close()

    # ===== 7) Editar depois de Remover devolve a linha (t37u) =====
    pg = fresh(b, M1)
    open_act(pg, '#btnCopy')
    item(pg, 0).locator('[data-a=rm]').click()
    pg.wait_for_timeout(200)
    item(pg, 0).locator('[data-a=edit]').click()
    pg.wait_for_timeout(250)
    ck('7 Editar depois de Remover devolve a linha com o campo e fecha a revisão',
       not modal_open(pg) and ALFA in report(pg) and nempty(pg) == 1 and pend(pg) == 1, (report(pg), nempty(pg), pend(pg)))
    pg.close()

    ck('sem erros no console', not ERR, ERR)
    b.close()

os.unlink(f.name)
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
