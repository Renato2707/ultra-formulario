# -*- coding: utf-8 -*-
"""t28u: Gerar deixa escolher a pasta e o nome do arquivo.
- Com window.showSaveFilePicker: abre o seletor "Salvar como" com o nome padrão (suggestedName) e grava o mesmo conteúdo
  de antes (BOM UTF-8 + texto do laudo). Cancelar no seletor não baixa nada nem mostra erro.
- Sem o seletor, ou se ele falhar (não por cancelamento): janela com o nome editável antes do download normal.
Banco genérico embutido. Uso: python test/t28u_test.py (precisa playwright + chromium)."""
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
MOCK_OK = """() => { window.__pick = []; window.__written = null; window.__closed = false;
  window.showSaveFilePicker = function (o) { window.__pick.push(o); return Promise.resolve({ name: 'escolhido.txt',
    createWritable: function () { return Promise.resolve({ write: function (b) { window.__written = b; return Promise.resolve(); }, close: function () { window.__closed = true; return Promise.resolve(); } }); } }); }; }"""
def mock_rej(name):
    return """() => { window.__pick = []; window.showSaveFilePicker = function (o) { window.__pick.push(o); var e = new Error('x'); e.name = '%s'; return Promise.reject(e); }; }""" % name
NO_PICKER = "() => { try { window.showSaveFilePicker = undefined; } catch (e) {} try { delete window.showSaveFilePicker; } catch (e) {} }"
def fresh(b):
    c = b.new_context(viewport={'width': 1400, 'height': 900}, accept_downloads=True); pg = c.new_page(); pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.downloads = []
    pg.on('download', lambda d: pg.downloads.append(d))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(300)
    pg.evaluate('UFTest.useModel(UFTest.S.models[0], true)'); pg.wait_for_timeout(300)
    return pg
def expected(pg):
    return pg.evaluate("""async () => { var t = UFTest.reportText(); var b = new Blob(['\\ufeff' + t], { type: 'text/plain;charset=utf-8' });
      var a = new Uint8Array(await b.arrayBuffer()); return Array.prototype.join.call(a, ','); }""")
def written(pg):
    return pg.evaluate("""async () => { var b = window.__written; if (!b) { return null; } var a = new Uint8Array(await b.arrayBuffer()); return Array.prototype.join.call(a, ','); }""")
def modal_open(pg): return pg.evaluate("!document.getElementById('modalBack').hidden")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()
    # 1) seletor disponível: nome padrão sugerido, conteúdo idêntico, sem download paralelo, sem janela extra
    pg = fresh(b); pg.evaluate(MOCK_OK); exp = expected(pg)
    pg.click('#btnGen'); pg.wait_for_timeout(800)
    pick = pg.evaluate('window.__pick')
    ck('seletor chamado uma vez com o nome padrão atual', len(pick) == 1 and pick[0].get('suggestedName', '').startswith('Exame Teste (padrão)_') and pick[0]['suggestedName'].endswith('.txt'), pick)
    ck('conteúdo gravado idêntico ao gerado antes (BOM + texto)', written(pg) == exp and pg.evaluate('window.__closed'), (written(pg) or '')[:60])
    ck('sem download normal e sem janela extra quando o seletor grava', not pg.downloads and not modal_open(pg), (len(pg.downloads), modal_open(pg)))
    pg.close()
    # 2) cancelar no seletor: nada baixado, sem erro, sem janela
    pg = fresh(b); pg.evaluate(mock_rej('AbortError'))
    pg.click('#btnGen'); pg.wait_for_timeout(800)
    ck('cancelar no seletor não baixa nada', len(pg.evaluate('window.__pick')) == 1 and not pg.downloads, len(pg.downloads))
    ck('cancelar no seletor não abre a janela do nome nem dá erro', not modal_open(pg) and not ERR, (modal_open(pg), ERR))
    pg.close()
    # 3) seletor falha (não cancelamento): janela com nome editável, depois download normal
    pg = fresh(b); pg.evaluate(mock_rej('SecurityError'))
    pg.click('#btnGen'); pg.wait_for_timeout(600)
    ck('falha do seletor abre a janela com o nome editável', modal_open(pg) and pg.evaluate("(document.getElementById('genName') || {}).value || ''").startswith('Exame Teste (padrão)_'), modal_open(pg))
    pg.fill('#genName', 'laudo editado'); 
    with pg.expect_download() as d:
        pg.click('#genOk')
    dl = d.value
    ck('nome editado usado no download (com .txt)', dl.suggested_filename == 'laudo editado.txt', dl.suggested_filename)
    data = open(dl.path(), 'rb').read()
    exp_b = bytes(int(x) for x in exp.split(','))
    ck('conteúdo do download idêntico', data == exp_b, (len(data), len(exp_b)))
    pg.close()
    # 4) sem seletor (IE11 / navegador antigo): janela do nome; Cancelar não baixa
    pg = fresh(b); pg.evaluate(NO_PICKER)
    ck('sem seletor nesta página', pg.evaluate("typeof window.showSaveFilePicker") != 'function', pg.evaluate("typeof window.showSaveFilePicker"))
    pg.click('#btnGen'); pg.wait_for_timeout(500)
    ck('sem seletor: janela com o nome padrão preenchido', modal_open(pg) and pg.input_value('#genName').endswith('.txt'), modal_open(pg))
    pg.click('#genCancel'); pg.wait_for_timeout(500)
    ck('Cancelar na janela do nome não baixa nada', not pg.downloads and not modal_open(pg), len(pg.downloads))
    pg.click('#btnGen'); pg.wait_for_timeout(500)
    pg.fill('#genName', 'outro/nome')
    with pg.expect_download() as d:
        pg.click('#genOk')
    ck('caractere inválido no nome vira hífen', d.value.suggested_filename == 'outro-nome.txt', d.value.suggested_filename)
    # 5) msSaveOrOpenBlob (IE11): usado pelo download normal com o nome escolhido
    pg.evaluate("""() => { window.__ms = null; window.navigator.msSaveOrOpenBlob = function (b, n) { window.__ms = n; return true; }; }""")
    pg.click('#btnGen'); pg.wait_for_timeout(500)
    pg.fill('#genName', 'ie11 nome'); pg.click('#genOk'); pg.wait_for_timeout(400)
    ck('IE11: msSaveOrOpenBlob recebe o nome escolhido', pg.evaluate('window.__ms') == 'ie11 nome.txt', pg.evaluate('window.__ms'))
    ck('sem erro de página', not ERR, ERR)
    pg.close(); b.close()
print('%d/%d passed' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
