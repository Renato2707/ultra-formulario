# -*- coding: utf-8 -*-
"""t31u: Gerar lembra a última pasta; pasta para salvar nas Configurações.
- showSaveFilePicker recebe id fixo 'ultra-formulario-laudo' (o navegador lembra a última pasta).
- Configurações: escolher pasta (showDirectoryPicker), nome da pasta, remover pasta, opção "Salvar direto na pasta escolhida".
- Salvar direto: janela do nome do arquivo; Gerar grava na pasta escolhida; Cancelar não grava nada.
- Sem a opção: a pasta escolhida é o startIn do "Salvar como".
- Navegador sem as APIs: volta ao comportamento anterior.
- t32u: permissão negada ou erro de gravação com "salvar direto": abre o Salvar como em vez de baixar em Downloads sem perguntar.
Banco genérico embutido. Uso: python test/t31u_test.py (precisa playwright + chromium)."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Exame Teste
@@EXAME_FULL EXAME TESTE
@@TEMPLATE Exame Teste (padrão)
EXAME TESTE
Técnica: texto genérico.

Relatório:

Fígado de teste com aspecto habitual.

Considerações gerais: texto final.
'''
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:400])); sys.stdout.flush()
f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(BANK.replace('\n', '\r\n').encode('utf-8')); f.close()

MOCK = r"""(cfg) => {
  window.__pick = []; window.__written = null; window.__dirCalls = 0; window.__files = {}; window.__req = 0;
  function dirHandle(name, perm) {
    var st = perm;
    return { kind: 'directory', name: name,
      queryPermission: function () { return Promise.resolve(cfg.noQuery ? 'granted' : st); },
      requestPermission: function () { window.__req++; st = cfg.grantOnRequest === false ? 'denied' : 'granted'; return Promise.resolve(st); },
      getFileHandle: function (n, o) {
        if (cfg.writeFail) { return Promise.reject(new Error('falha')); }
        return Promise.resolve({ name: n, createWritable: function () { return Promise.resolve({
          write: function (b) { return b.arrayBuffer().then(function (a) { window.__files[n] = Array.prototype.join.call(new Uint8Array(a), ','); }); },
          close: function () { return Promise.resolve(); }, abort: function () { return Promise.resolve(); } }); } });
      } };
  }
  window.showSaveFilePicker = function (o) { window.__pick.push(o); return Promise.resolve({ name: o.suggestedName,
    createWritable: function () { return Promise.resolve({ write: function (b) { window.__written = b; return Promise.resolve(); }, close: function () { return Promise.resolve(); } }); } }); };
  window.showDirectoryPicker = function (o) { window.__dirCalls++; window.__dirOpt = o; return Promise.resolve(window.__lastDir = dirHandle(cfg.dirName || 'Laudos', cfg.perm || 'granted')); };
  if (cfg.noPicker) { try { window.showSaveFilePicker = undefined; } catch (e) {} try { delete window.showSaveFilePicker; } catch (e) {} }
  if (cfg.noDir) { try { window.showDirectoryPicker = undefined; } catch (e) {} try { delete window.showDirectoryPicker; } catch (e) {} }
}"""
def fresh(b, cfg=None, ctx=None):
    c = ctx or b.new_context(viewport={'width': 1400, 'height': 900}, accept_downloads=True)
    pg = c.new_page(); pg.set_default_timeout(8000); pg.downloads = []
    pg.on('download', lambda d: pg.downloads.append(d))
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.add_init_script('(' + MOCK + ')(' + __import__('json').dumps(cfg or {}) + ')')
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(300)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(300)
    pg.evaluate('UFTest.useModel(UFTest.S.models[0], true)'); pg.wait_for_timeout(300)
    return pg
def settings(pg):
    pg.click('#btnSettings'); pg.wait_for_timeout(400)
def save_settings(pg):
    pg.click('#stSave'); pg.wait_for_timeout(300)
def gen(pg):
    pg.click('#btnGen'); pg.wait_for_timeout(600)
def modal_open(pg): return pg.evaluate("!document.getElementById('modalBack').hidden")
def expected(pg):
    return pg.evaluate("""async () => { var t = UFTest.reportText(); var b = new Blob(['\\ufeff' + t], { type: 'text/plain;charset=utf-8' });
      var a = new Uint8Array(await b.arrayBuffer()); return Array.prototype.join.call(a, ','); }""")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()

    # 1) id fixo no Salvar como; sem pasta configurada, sem startIn
    pg = fresh(b); gen(pg)
    pick = pg.evaluate('window.__pick')
    ck('1 showSaveFilePicker chamado com id fixo ultra-formulario-laudo', len(pick) == 1 and pick[0].get('id') == 'ultra-formulario-laudo', pick)
    ck('1 sem pasta configurada: sem startIn', len(pick) == 1 and 'startIn' not in pick[0], pick)
    ck('1 nome sugerido continua o padrão', len(pick) == 1 and pick[0]['suggestedName'].endswith('.txt'), pick)
    settings(pg)
    ck('1 Configurações mostra "Pasta para salvar" e Escolher pasta', pg.query_selector('#stSavePick') is not None and 'Escolher pasta' in (pg.inner_text('#stSavePick') if pg.query_selector('#stSavePick') else ''), pg.inner_text('#modalBody')[-300:])
    ck('1 sem pasta: opção salvar direto desabilitada e sem Remover pasta', pg.evaluate("document.getElementById('st_saveToFolder').disabled") and pg.query_selector('#stSaveClear') is None)
    pg.close()

    # 2) escolher pasta nas Configurações
    pg = fresh(b); settings(pg)
    pg.click('#stSavePick'); pg.wait_for_timeout(500)
    ck('2 Escolher pasta chama showDirectoryPicker', pg.evaluate('window.__dirCalls') == 1)
    ck('2 nome da pasta escolhida aparece', pg.inner_text('#stSaveDirName').strip() == 'Laudos', pg.inner_text('#stSaveDirName'))
    ck('2 botão vira Trocar pasta e aparece Remover pasta', pg.inner_text('#stSavePick') == 'Trocar pasta' and pg.query_selector('#stSaveClear') is not None)
    ck('2 opção salvar direto habilitada', not pg.evaluate("document.getElementById('st_saveToFolder').disabled"))
    sty = pg.evaluate("""() => { var b = document.getElementById('stSavePick'), s = getComputedStyle(b); return [s.height, s.borderTopWidth, s.borderTopLeftRadius, s.fontWeight]; }""")
    ck('2 botão no padrão visual (30 px, borda, 4 px, sem negrito)', sty[0] == '30px' and sty[1] == '1px' and sty[2] == '4px' and sty[3] in ('400', 'normal'), sty)
    save_settings(pg)
    st = pg.evaluate("JSON.parse(localStorage.getItem('settings') || '{}')") if pg.evaluate("!!localStorage.getItem('settings')") else pg.evaluate("UFTest.S.settings")
    ck('2 nome da pasta guardado nas configurações', pg.evaluate("UFTest.S.settings.saveFolderName") == 'Laudos', st)
    # sem a opção: startIn = pasta escolhida
    gen(pg); pick = pg.evaluate('window.__pick')
    ck('2 pasta escolhida sem salvar direto: Salvar como abre com startIn = pasta', len(pick) == 1 and isinstance(pick[0].get('startIn'), dict) and pick[0]['startIn'].get('name') == 'Laudos' and pick[0].get('id') == 'ultra-formulario-laudo', pick)

    # 3) salvar direto na pasta, editando o nome
    settings(pg); pg.check('#st_saveToFolder'); save_settings(pg)
    ck('3 opção salva nas configurações', pg.evaluate("UFTest.S.settings.saveToFolder") is True)
    exp = expected(pg)
    gen(pg)
    ck('3 Gerar abre a janela do nome, sem Salvar como', modal_open(pg) and pg.query_selector('#genName') is not None and pg.evaluate('window.__pick.length') == 1)
    pg.fill('#genName', 'laudo pasta')
    pg.click('#genOk'); pg.wait_for_timeout(600)
    files = pg.evaluate('window.__files')
    ck('3 arquivo gravado na pasta escolhida com o nome editado (.txt)', list(files.keys()) == ['laudo pasta.txt'], files.keys())
    ck('3 conteúdo igual ao gerado antes (BOM + texto)', files.get('laudo pasta.txt') == exp)
    ck('3 nada baixado pelo download normal', not pg.downloads, len(pg.downloads))
    # cancelar
    gen(pg); pg.click('#genCancel'); pg.wait_for_timeout(400)
    ck('3 Cancelar na janela do nome não grava nada', pg.evaluate('Object.keys(window.__files).length') == 1 and not pg.downloads and not modal_open(pg))
    # opção desmarcada por Salvar alterações
    settings(pg); ck('3 opção continua marcada ao reabrir', pg.evaluate("document.getElementById('st_saveToFolder').checked"))
    pg.uncheck('#st_saveToFolder'); save_settings(pg)
    gen(pg); ck('3 opção desmarcada: volta ao Salvar como com startIn', pg.evaluate('window.__pick.length') == 2 and not modal_open(pg), pg.evaluate('window.__pick.length'))

    # 4) remover pasta
    settings(pg); pg.click('#stSaveClear'); pg.wait_for_timeout(400)
    ck('4 Remover pasta limpa o nome e o botão Remover', pg.inner_text('#stSaveDirName').strip() == '' and pg.query_selector('#stSaveClear') is None)
    save_settings(pg)
    ck('4 nome da pasta apagado das configurações', pg.evaluate("UFTest.S.settings.saveFolderName") == '')
    gen(pg); pick = pg.evaluate('window.__pick')
    ck('4 depois de remover: Salvar como sem startIn, com id', len(pick) >= 1 and 'startIn' not in pick[-1] and pick[-1].get('id') == 'ultra-formulario-laudo', pick)
    pg.close()

    # 5) permissão ainda não dada: pede no Gerar da janela do nome
    pg = fresh(b, {'perm': 'prompt'}); settings(pg); pg.click('#stSavePick'); pg.wait_for_timeout(500)
    pg.check('#st_saveToFolder'); save_settings(pg)
    gen(pg); ck('5 janela do nome aberta', pg.query_selector('#genName') is not None)
    pg.click('#genOk'); pg.wait_for_timeout(600)
    ck('5 permissão pedida e arquivo gravado na pasta', pg.evaluate('window.__req') >= 1 and len(pg.evaluate('window.__files')) == 1, (pg.evaluate('window.__req'), pg.evaluate('window.__files')))
    pg.close()

    # 6) permissão negada: t32u não baixa mais em Downloads sem perguntar; abre o Salvar como
    pg = fresh(b, {'perm': 'prompt', 'grantOnRequest': False}); settings(pg); pg.click('#stSavePick'); pg.wait_for_timeout(500)
    pg.check('#st_saveToFolder'); save_settings(pg)
    gen(pg); pg.click('#genOk'); pg.wait_for_timeout(800)
    pick = pg.evaluate('window.__pick')
    ck('6 permissão negada: abre o Salvar como (nada baixado em Downloads sem perguntar)', len(pick) == 1 and not pg.downloads and len(pg.evaluate('window.__files')) == 0, (pick, len(pg.downloads)))
    pg.close()

    # 7) erro ao gravar na pasta: t32u abre o Salvar como em vez de baixar sem perguntar
    pg = fresh(b, {'writeFail': True}); settings(pg); pg.click('#stSavePick'); pg.wait_for_timeout(500)
    pg.check('#st_saveToFolder'); save_settings(pg)
    gen(pg); pg.click('#genOk'); pg.wait_for_timeout(800)
    pick = pg.evaluate('window.__pick')
    ck('7 falha ao gravar na pasta: abre o Salvar como (nada baixado em Downloads sem perguntar)', len(pick) == 1 and not pg.downloads, (pick, len(pg.downloads)))
    pg.close()

    # 8) pasta sem permissão e sem salvar direto: Salvar como sem startIn
    pg = fresh(b, {'perm': 'prompt'}); settings(pg); pg.click('#stSavePick'); pg.wait_for_timeout(500); save_settings(pg)
    pg.evaluate("window.__lastDir.queryPermission = function () { return Promise.resolve('prompt'); }"); pg.wait_for_timeout(200)
    gen(pg); pick = pg.evaluate('window.__pick')
    ck('8 pasta sem permissão agora (reabrir aba): Salvar como ainda com startIn = pasta, e id', len(pick) >= 1 and (pick[-1].get('startIn') or {}).get('name') == 'Laudos' and pick[-1].get('id') == 'ultra-formulario-laudo', pick)
    pg.close()

    # 9) navegador sem showDirectoryPicker (IE11 etc.): Configurações sem a opção, sem erro
    pg = fresh(b, {'noDir': True, 'noPicker': True}); settings(pg)
    ck('9 sem showDirectoryPicker: Configurações abre sem os controles de pasta', modal_open(pg) and pg.query_selector('#stSavePick') is None and pg.query_selector('#st_saveToFolder') is None)
    pg.click('#st_ascii'); save_settings(pg)
    ck('9 Salvar alterações funciona sem os controles de pasta', pg.evaluate("UFTest.S.settings.ascii") is True and not modal_open(pg))
    gen(pg)
    ck('9 sem seletor: janela do nome como antes', pg.query_selector('#genName') is not None)
    with pg.expect_download() as d: pg.click('#genOk')
    ck('9 download normal', d.value.suggested_filename.endswith('.txt'))
    pg.close()

    ck('sem erros de página', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
