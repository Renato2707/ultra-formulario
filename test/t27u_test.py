# -*- coding: utf-8 -*-
"""t27u: títulos dos relatórios em MAIÚSCULAS (@@EXAME_FULL e 1ª linha do @@TEMPLATE);
o app mostra o título como está no banco; colar um laudo antigo (caixa mista) continua reconhecendo os campos.
Banco genérico embutido (nada do banco real). Uso: python test/t27u_test.py (precisa playwright + chromium)."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = u'''@@EXAME Exame Teste
@@EXAME_FULL ULTRASSONOGRAFIA DE EXAME TESTE
@@TEMPLATE Exame Teste (padrão)
ULTRASSONOGRAFIA DE EXAME TESTE
Técnica: texto genérico.

Relatório:

Fígado: de teste com aspecto habitual, medindo * cm.

Baço: de teste, medindo * cm.

Hipótese diagnóstica:
Exame de teste dentro da normalidade.

##SECTION Figado

Esteatose [Esteatose hepática de teste.]:
Fígado com ecogenicidade aumentada de teste, compatível com infiltração gordurosa.
'''
PASTE = u'''ULTRASSONOGRAFIA DE EXAME TESTE
Técnica: texto genérico.

Relatório:

Fígado: de teste com aspecto habitual, medindo 12 cm.

Baço: de teste, medindo 9 cm.

Hipótese diagnóstica:
Exame de teste dentro da normalidade.'''
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:400])); sys.stdout.flush()
f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(BANK.replace('\n', '\r\n').encode('utf-8')); f.close()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER')) if os.environ.get('UF_BROWSER') else p.chromium.launch()
    c = b.new_context(viewport={'width': 1400, 'height': 900}); pg = c.new_page(); pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(400)
    # parser kept the uppercase title
    full = pg.evaluate("UFTest.S.models[0].examFull || UFTest.S.bank.exams[0].full || ''")
    # try a few likely fields
    meta = pg.evaluate("""() => { var m = UFTest.S.models[0], e = null, i;
      for (i = 0; i < (UFTest.S.bank.exams || []).length; i++) { if (UFTest.S.bank.exams[i].name === m.exam || UFTest.S.bank.exams[i].key === m.exam) { e = UFTest.S.bank.exams[i]; } }
      return { model: m.name, body0: (m.body || m.text || '').split(/\\r?\\n/)[0], exam: m.exam, full: m.full || (e && (e.full || e.examFull)) || null, keys: Object.keys(m) }; }""")
    pg.evaluate('UFTest.useModel(UFTest.S.models[0], true)'); pg.wait_for_timeout(400)
    first = pg.evaluate("UFTest.reportText().replace(/\\r/g, '').split('\\n')[0]")
    ck('título do relatório no laudo está em MAIÚSCULAS, como no banco', first == u'ULTRASSONOGRAFIA DE EXAME TESTE', (first, meta))
    # paste mixed/upper report: fields recognized
    pg.evaluate('''() => { var e = document.getElementById('editor'); e.focus(); var r = document.createRange(); r.selectNodeContents(e); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }''')
    pg.evaluate('''(t) => { var dt = new DataTransfer(); dt.setData('text/plain', t); document.getElementById('editor').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }''', PASTE)
    pg.wait_for_timeout(800)
    txt = pg.evaluate("UFTest.reportText().replace(/\\r/g, '')")
    flds = pg.evaluate("[].map.call(document.querySelectorAll('#editor .fld'), function (d) { return d.textContent; })")
    ck('após colar, o título em MAIÚSCULAS permanece a primeira linha', txt.split('\n')[0] == u'ULTRASSONOGRAFIA DE EXAME TESTE', txt.split('\n')[:4])
    ck('colar reconhece os campos (valores 12 e 9)', any('12' in x for x in flds) and any('9' in x for x in flds), flds)
    ck('sem erro de página', not ERR, ERR)
    pg.close(); b.close()
print('%d/%d passed' % (sum(R), len(R))); sys.stdout.flush(); sys.exit(0 if all(R) else 1)
