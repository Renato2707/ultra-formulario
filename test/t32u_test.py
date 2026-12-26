# -*- coding: utf-8 -*-
"""t32u + t33u: "Gerar/Copiar assim mesmo" e pasta escolhida para salvar (ex.: pasta no pendrive).
- t32u: janela "Linhas críticas — revisão obrigatória" com campos vazios: "assim mesmo" fica desativado só enquanto
  houver linha crítica pendente; depois de revisar todas, fica ativo e gera (Salvar como, pasta escolhida ou janela do nome).
  Janela "Campos vazios": "assim mesmo" gera/copia. O botão tem a aparência dos outros botões (30 px, borda, 4 px, sem negrito).
- t33u: com pasta escolhida, Gerar (depois de preencher, depois de revisar críticas, depois de "assim mesmo") usa a pasta:
  Salvar como com startIn = pasta, ou grava direto nela com "salvar direto". Não baixa em Downloads sem perguntar quando
  o Salvar como falha ou quando a pasta não deixa gravar: tenta o Salvar como sem startIn, ou abre o Salvar como / a janela do nome.
- O Salvar como é chamado ainda dentro do clique (sem esperar IndexedDB / queryPermission).
Banco genérico embutido. Uso: python test/t32u_test.py (precisa playwright + chromium)."""
import os, sys, json, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Exame Teste
@@EXAME_FULL EXAME TESTE
@@TEMPLATE Exame Teste (padrão)
EXAME TESTE
Técnica: texto genérico.

Relatório:

Fígado de teste com aspecto habitual.
Medida de teste: * mm.
Outra medida: * mm.

*****Linha crítica de teste: ___.

Considerações gerais: texto final.

Assinatura:
@@SEMPRE
@@ABAIXO_DE = Considerações gerais
*****ASSINATURA DE TESTE
*****LINHA DOIS
'''
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:400])); sys.stdout.flush()
f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(BANK.replace('\n', '\r\n').encode('utf-8')); f.close()

MOCK = r"""(cfg) => {
  window.__pick = []; window.__files = {}; window.__req = 0; window.__pickAct = [];
  function dirHandle(name, perm) {
    var st = perm;
    return { kind: 'directory', name: name,
      queryPermission: function () { if (cfg.slowQ) { return new Promise(function (r) { setTimeout(function () { r(st); }, 50); }); } return Promise.resolve(st); },
      requestPermission: function () { window.__req++; st = cfg.grantOnRequest === false ? 'denied' : 'granted'; return Promise.resolve(st); },
      getFileHandle: function (n, o) {
        if (cfg.writeFail) { return Promise.reject(new Error('falha')); }
        return Promise.resolve({ name: n, createWritable: function () { return Promise.resolve({
          write: function (b) { return b.arrayBuffer().then(function (a) { window.__files[n] = Array.prototype.join.call(new Uint8Array(a), ','); }); },
          close: function () { return Promise.resolve(); }, abort: function () { return Promise.resolve(); } }); } });
      } };
  }
  var picker = function (o) {
    var act = navigator.userActivation ? navigator.userActivation.isActive : null;
    window.__pick.push({ startIn: o.startIn ? (o.startIn.name || true) : null, id: o.id, sync: window.__inClick === true, act: act });
    if (cfg.strict && act === false) { return Promise.reject(Object.assign(new Error('gesture'), { name: 'SecurityError' })); }
    if (o.startIn && cfg.failStartIn) { return Promise.reject(Object.assign(new Error('startIn'), { name: cfg.failStartIn })); }
    if (cfg.failPicker) { return Promise.reject(Object.assign(new Error('x'), { name: cfg.failPicker })); }
    if (cfg.abortPicker) { return Promise.reject(Object.assign(new Error('a'), { name: 'AbortError' })); }
    return Promise.resolve({ name: o.suggestedName, createWritable: function () { return Promise.resolve({ write: function () { return Promise.resolve(); }, close: function () { return Promise.resolve(); } }); } });
  };
  Object.defineProperty(window, 'showSaveFilePicker', { configurable: true, writable: true, value: cfg.noPicker ? undefined : picker });
  window.showDirectoryPicker = function (o) { return Promise.resolve(window.__lastDir = dirHandle(cfg.dirName || 'rascunho', cfg.perm || 'granted')); };
  /* marca se a chamada acontece ainda dentro do tratamento do clique */
  window.__inClick = false;
  document.addEventListener('click', function () { window.__inClick = true; setTimeout(function () { window.__inClick = false; }, 0); }, true);
}"""

def fresh(b, cfg=None):
    c = b.new_context(viewport={'width': 1400, 'height': 900}, accept_downloads=True, permissions=['clipboard-read', 'clipboard-write'])
    pg = c.new_page(); pg.set_default_timeout(8000); pg.downloads = []
    pg.on('download', lambda d: pg.downloads.append(d.suggested_filename))
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.add_init_script('(' + MOCK + ')(' + json.dumps(cfg or {}) + ')')
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(300)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(300)
    pg.evaluate('UFTest.useModel(UFTest.S.models[0], true)'); pg.wait_for_timeout(400)
    return pg
def settings(pg): pg.click('#btnSettings'); pg.wait_for_timeout(400)
def save_settings(pg): pg.click('#stSave'); pg.wait_for_timeout(300)
def choose_folder(pg, direct=False):
    settings(pg); pg.click('#stSavePick'); pg.wait_for_timeout(600)
    if direct: pg.check('#st_saveToFolder')
    save_settings(pg)
def title(pg): return pg.evaluate("document.getElementById('modalBack').hidden ? '' : document.getElementById('modalTitle').textContent")
def gen(pg, btn='#btnGen'): pg.click(btn); pg.wait_for_timeout(700)
def confirm_all(pg):
    """t37u: Confirmar/Remover continuam clicáveis depois de usados; só resolve o que ainda está pendente."""
    for k in range(8):
        pending = '#modalBody .chk-item:not([data-st="ok"]):not([data-st="rm"])'
        ok = pg.query_selector(pending + ' [data-a=ok]')
        rm = pg.query_selector(pending + ' [data-a=rm]')
        if ok:
            ok.click(); pg.wait_for_timeout(300)
        elif rm:
            rm.click(); pg.wait_for_timeout(300)
        else:
            break
def fill_fields(pg):
    pg.evaluate("""() => { var f = document.querySelectorAll('#editor .fld'); for (var i = 0; i < f.length; i++) { f[i].textContent = '10'; }
      var c = document.querySelectorAll('#editor .crit-field, #editor [data-crit]'); }""")
    pg.wait_for_timeout(200)
def anyway(pg):
    return pg.query_selector('#modalBody [data-a=anyway]') or pg.query_selector('xpath=//*[@id="modalFoot"]//button[contains(., "assim mesmo")]')
def picks(pg): return pg.evaluate('window.__pick')
def files(pg): return pg.evaluate('Object.keys(window.__files)')
def style(el):
    return el.evaluate("e => { var s = getComputedStyle(e); return [s.height, s.borderTopWidth, s.borderTopStyle, s.borderTopColor, s.borderRadius, s.fontWeight, s.opacity]; }")
def resolve_crit_keep_fields(pg):
    """abre Gerar, revisa as críticas e deixa os campos vazios: 'assim mesmo' fica ativo"""
    gen(pg); confirm_all(pg)
def finish_go(pg):
    """t37u: sem campos vazios a revisão fica aberta; o Gerar/Copiar do rodapé conclui"""
    go = pg.query_selector('#modalBody [data-a=go]')
    if go and not go.is_disabled():
        go.click(); pg.wait_for_timeout(500)
def review_and_finish(pg):
    confirm_all(pg); finish_go(pg)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ['UF_BROWSER']) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # ===== t32u =====
    # A) críticas + campos vazios: desativado enquanto há crítica pendente; depois ativo e gera (Salvar como)
    pg = fresh(b)
    gen(pg)
    ck('A janela de revisão obrigatória abre', title(pg).startswith('Linhas críticas'), title(pg))
    ab = anyway(pg)
    ck('A "Gerar assim mesmo" desativado enquanto há linha crítica pendente', ab is not None and ab.is_disabled())
    if ab: ab.click(force=True); pg.wait_for_timeout(300)
    ck('A clique no botão desativado não gera nada', title(pg).startswith('Linhas críticas') and not picks(pg), (title(pg), picks(pg)))
    sd = style(ab) if ab else None
    confirm_all(pg)
    ab = anyway(pg)
    ck('A depois de revisar todas as críticas, a janela continua aberta (campos vazios) e "Gerar assim mesmo" fica ativo',
       title(pg).startswith('Linhas críticas') and ab is not None and not ab.is_disabled(), title(pg))
    se = style(ab) if ab else None
    ck('A botão ativo: 30 px, borda 1px visível, canto 4px, sem negrito', se and se[0] == '30px' and se[1] == '1px' and se[2] != 'none' and 'rgba(0, 0, 0, 0)' not in se[3] and se[4] == '4px' and se[5] in ('400', 'normal'), se)
    ck('A botão desativado: mesma altura e borda, só esmaecido', sd and sd[0] == '30px' and sd[1] == '1px' and float(sd[6]) < 1, sd)
    if ab: ab.click(); pg.wait_for_timeout(800)
    pk = picks(pg)
    ck('A "Gerar assim mesmo" gera: abre o Salvar como e fecha a janela', len(pk) == 1 and title(pg) == '', (pk, title(pg)))
    ck('A Salvar como chamado ainda dentro do clique', len(pk) == 1 and pk[0]['sync'] is True, pk)
    pg.close()

    # B) só campos vazios
    pg = fresh(b)
    gen(pg); confirm_all(pg)
    # remove criticals? Instead: confirm criticals leaves fields; use "Voltar"? Simpler: disable warning? Build state: criticals confirmed, fields empty.
    ck('B (preparo) revisão com campos vazios', anyway(pg) is not None and not anyway(pg).is_disabled())
    pg.close()
    pg = fresh(b)
    # resolve criticals by confirming, generate, then new report? Use copy path later. Here: confirm all critical lines via review, back? 
    # Generate once reviewing: confirm criticals, click anyway -> saved. Then change a field back to empty and generate again: criticals already confirmed.
    resolve_crit_keep_fields(pg); anyway(pg).click(); pg.wait_for_timeout(800)
    gen(pg)
    ck('B só campos vazios: janela "Campos vazios"', title(pg) == 'Campos vazios', title(pg))
    ab = anyway(pg); sb = style(ab) if ab else None
    ck('B "Gerar assim mesmo" ativo', ab is not None and not ab.is_disabled())
    ck('B "Gerar assim mesmo" com aparência de botão (30 px, borda visível, 4 px, sem negrito)', sb and sb[0] == '30px' and sb[1] == '1px' and 'rgba(0, 0, 0, 0)' not in sb[3] and sb[4] == '4px' and sb[5] in ('400', 'normal'), sb)
    n0 = len(picks(pg))
    if ab: ab.click(); pg.wait_for_timeout(800)
    ck('B "Gerar assim mesmo" gera: abre o Salvar como', len(picks(pg)) == n0 + 1 and title(pg) == '', (picks(pg), title(pg)))
    pg.close()

    # C) Copiar assim mesmo
    pg = fresh(b)
    gen(pg, '#btnCopy')
    ab = anyway(pg)
    ck('C Copiar: "Copiar assim mesmo" desativado com crítica pendente', title(pg).startswith('Linhas críticas') and ab is not None and ab.is_disabled() and ab.inner_text().startswith('Copiar'), title(pg))
    confirm_all(pg); ab = anyway(pg)
    ck('C Copiar: ativo depois de revisar as críticas', ab is not None and not ab.is_disabled())
    if ab: ab.click(); pg.wait_for_timeout(600)
    clip = pg.evaluate('navigator.clipboard.readText()')
    ck('C "Copiar assim mesmo" copia o laudo', 'Fígado de teste' in clip and title(pg) == '', (clip[:80], title(pg)))
    gen(pg, '#btnCopy')
    ck('C Copiar só com campos vazios: janela "Campos vazios"', title(pg) == 'Campos vazios', title(pg))
    pg.evaluate("navigator.clipboard.writeText('')")
    ab = anyway(pg)
    if ab: ab.click(); pg.wait_for_timeout(600)
    clip = pg.evaluate('navigator.clipboard.readText()')
    ck('C "Copiar assim mesmo" (só campos vazios) copia', 'Fígado de teste' in clip and title(pg) == '', (clip[:80], title(pg)))
    pg.close()

    # ===== t33u =====
    # D) pasta escolhida, sem salvar direto: startIn = pasta em todos os caminhos
    for flow in ('fill', 'crit_auto', 'anyway_crit', 'anyway_fields'):
        pg = fresh(b, {'dirName': 'rascunho'})
        choose_folder(pg, direct=False)
        if flow == 'fill':
            fill_fields(pg)
            # críticas continuam: resolve pela revisão; sem campos vazios o Gerar do rodapé conclui
            gen(pg); review_and_finish(pg); pg.wait_for_timeout(500)
        elif flow == 'crit_auto':
            gen(pg); confirm_all(pg)
            ab = anyway(pg)
            if ab: ab.click(); pg.wait_for_timeout(800)
        elif flow == 'anyway_crit':
            resolve_crit_keep_fields(pg); anyway(pg).click(); pg.wait_for_timeout(800)
        else:
            resolve_crit_keep_fields(pg); anyway(pg).click(); pg.wait_for_timeout(800)
            if pg.query_selector('#genName'): pg.click('#genCancel'); pg.wait_for_timeout(300)
            gen(pg); anyway(pg).click(); pg.wait_for_timeout(800)
        pk = picks(pg)
        ck('D %s: Salvar como abre com startIn = pasta escolhida (rascunho), nada em Downloads' % flow,
           len(pk) >= 1 and pk[-1]['startIn'] == 'rascunho' and not pg.downloads, (pk, pg.downloads, title(pg)))
        ck('D %s: Salvar como chamado ainda dentro do clique' % flow, len(pk) >= 1 and pk[-1]['sync'] is True, pk)
        pg.close()

    # E) pasta escolhida + salvar direto: janela do nome e gravação na pasta
    for flow in ('fill', 'anyway_crit', 'anyway_fields'):
        pg = fresh(b, {'dirName': 'rascunho'})
        choose_folder(pg, direct=True)
        if flow == 'fill':
            fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(500)
        elif flow == 'anyway_crit':
            resolve_crit_keep_fields(pg); anyway(pg).click(); pg.wait_for_timeout(800)
        else:
            resolve_crit_keep_fields(pg); anyway(pg).click(); pg.wait_for_timeout(800)
            if pg.query_selector('#genName'): pg.click('#genCancel'); pg.wait_for_timeout(300)
            gen(pg); anyway(pg).click(); pg.wait_for_timeout(800)
        ck('E %s: salvar direto abre a janela do nome' % flow, pg.query_selector('#genName') is not None, title(pg))
        if pg.query_selector('#genName'): pg.click('#genOk'); pg.wait_for_timeout(800)
        ck('E %s: arquivo gravado na pasta escolhida, nada em Downloads' % flow, len(files(pg)) == 1 and not pg.downloads, (files(pg), pg.downloads))
        pg.close()

    # F) salvar direto, permissão volta a "perguntar" (reabrir navegador): pede no clique em Gerar da janela do nome
    pg = fresh(b, {'dirName': 'rascunho', 'perm': 'prompt'})
    choose_folder(pg, direct=True)
    gen(pg); confirm_all(pg); anyway(pg).click(); pg.wait_for_timeout(800)
    if pg.query_selector('#genName'): pg.click('#genOk'); pg.wait_for_timeout(800)
    ck('F salvar direto com permissão a pedir: permissão pedida e gravado na pasta', pg.evaluate('window.__req') >= 1 and len(files(pg)) == 1 and not pg.downloads, (pg.evaluate('window.__req'), files(pg), pg.downloads))
    pg.close()

    # G) salvar direto, permissão negada ou erro de gravação: abre o Salvar como, não baixa em Downloads
    for cfg, lab in (({'perm': 'prompt', 'grantOnRequest': False}, 'permissão negada'), ({'writeFail': True}, 'erro de gravação')):
        pg = fresh(b, dict(cfg, dirName='rascunho'))
        choose_folder(pg, direct=True)
        fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(500)
        if pg.query_selector('#genName'): pg.click('#genOk'); pg.wait_for_timeout(900)
        pk = picks(pg)
        ck('G salvar direto, %s: abre o Salvar como em vez de baixar em Downloads' % lab, len(pk) == 1 and not pg.downloads, (pk, pg.downloads, title(pg)))
        pg.close()

    # H) Salvar como com startIn falha (SecurityError / TypeError / NotAllowedError): tenta sem startIn
    for err in ('SecurityError', 'TypeError', 'NotAllowedError'):
        pg = fresh(b, {'dirName': 'rascunho', 'failStartIn': err})
        choose_folder(pg, direct=False)
        fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(800)
        pk = picks(pg)
        ck('H startIn falha (%s): Salvar como tentado de novo sem startIn, nada em Downloads' % err,
           len(pk) == 2 and pk[0]['startIn'] == 'rascunho' and pk[1]['startIn'] is None and not pg.downloads and title(pg) == '', (pk, pg.downloads, title(pg)))
        pg.close()

    # I) Salvar como falha (sem startIn também): janela do nome oferecendo gravar na pasta escolhida
    pg = fresh(b, {'dirName': 'rascunho', 'failPicker': 'SecurityError'})
    choose_folder(pg, direct=False)
    fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(800)
    ck('I Salvar como falha: abre a janela do nome, nada em Downloads', pg.query_selector('#genName') is not None and not pg.downloads, (title(pg), pg.downloads))
    if pg.query_selector('#genName'): pg.click('#genOk'); pg.wait_for_timeout(800)
    ck('I janela do nome grava na pasta escolhida, nada em Downloads', len(files(pg)) == 1 and not pg.downloads, (files(pg), pg.downloads))
    pg.close()

    # J) cancelar o Salvar como: nada é baixado
    pg = fresh(b, {'dirName': 'rascunho', 'abortPicker': True})
    choose_folder(pg, direct=False)
    fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(800)
    ck('J cancelar o Salvar como: nada baixado e nenhuma janela', not pg.downloads and title(pg) == '' and len(picks(pg)) == 1, (pg.downloads, title(pg), picks(pg)))
    pg.close()

    # K) sem Salvar como (navegador sem a API), com pasta escolhida: janela do nome grava na pasta
    pg = fresh(b, {'dirName': 'rascunho', 'noPicker': True})
    ck('K (preparo) showSaveFilePicker ausente', pg.evaluate("typeof window.showSaveFilePicker") == 'undefined')
    choose_folder(pg, direct=False)
    fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(800)
    ck('K sem Salvar como: janela do nome', pg.query_selector('#genName') is not None, title(pg))
    if pg.query_selector('#genName'): pg.click('#genOk'); pg.wait_for_timeout(800)
    ck('K sem Salvar como: grava na pasta escolhida, nada em Downloads', len(files(pg)) == 1 and not pg.downloads, (files(pg), pg.downloads))
    pg.close()

    # L) sem Salvar como e sem pasta: janela do nome e download normal (como antes)
    pg = fresh(b, {'noPicker': True})
    fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(800)
    ck('L sem Salvar como e sem pasta: janela do nome', pg.query_selector('#genName') is not None, title(pg))
    if pg.query_selector('#genName'):
        with pg.expect_download() as d: pg.click('#genOk')
        ck('L download normal com o nome', d.value.suggested_filename.endswith('.txt'))
    pg.close()

    # M) ativação estrita simulada + queryPermission lenta: continua dentro do clique
    pg = fresh(b, {'dirName': 'rascunho', 'strict': True, 'slowQ': True})
    choose_folder(pg, direct=False)
    fill_fields(pg); gen(pg); review_and_finish(pg); pg.wait_for_timeout(800)
    pk = picks(pg)
    ck('M ativação estrita: Salvar como com startIn chamado com ativação e dentro do clique', len(pk) == 1 and pk[0]['startIn'] == 'rascunho' and pk[0]['act'] is True and pk[0]['sync'] is True, pk)
    pg.close()

    ck('sem erros de página', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
