"""ZEN-9: hierarquia visual da lista da esquerda (Exames / Modelos / Frases).
Escala única (14 cabeçalho de grupo > 13 título de cartão > 12 prévia > 11 contagem), cartões de mesma altura,
um estilo comum e um estilo (padrão) iguais em todas as listas, estados hover/seleção/foco sem conflito.
Banco genérico embutido (nenhum texto do banco real). Uso: python test/visual_test.py"""
import os, sys, tempfile
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); IDX = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BANK = '''@@EXAME Doppler Teste
@@EXAME_FULL DOPPLER TESTE

@@TEMPLATE Doppler Teste (padrão)
DOPPLER TESTE
Artéria Umbilical: padrão habitual de teste.

@@TEMPLATE Doppler Teste (gemelar)
DOPPLER TESTE GEMELAR
Artéria Umbilical: padrão habitual de teste.

@@TEMPLATE Um modelo com um nome bem comprido que não cabe numa linha só da coluna da esquerda
DOPPLER TESTE COMPRIDO
Artéria Umbilical: padrão habitual de teste.

##SECTION ARTÉRIA UMBILICAL

Umbilical (padrão):
Artéria umbilical: padrão de teste curto.

Umbilical alta:
Artéria umbilical: curta.

Umbilical zero:
Artéria umbilical: fluxo diastólico final ausente ao Doppler espectral de teste, com texto longo o bastante para quebrar em várias linhas dentro da coluna estreita da esquerda e passar de duas linhas.

Umbilical reversa com um título muito comprido que não cabe numa única linha da coluna:
Artéria umbilical: primeira linha de teste.
Segunda linha de teste.
Terceira linha de teste.

Hipótese Umbilical (padrão):
- Artéria umbilical com padrão de teste habitual, texto longo o bastante para quebrar em várias linhas dentro da coluna.

Hipótese Umbilical alta:
- Curta.

Hipótese Umbilical zero:
- Artéria umbilical com diástole zero.
- Segunda linha da hipótese de teste.
- Terceira linha da hipótese de teste.

##SECTION OUTROS

Outra (padrão):
- Artéria umbilical com padrão de teste habitual.

Outra comum:
- Texto curto.
'''
R = []; ERR = []
def ck(n, c, i=''):
    R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + ('' if c else '  -> ' + str(i)[:500])); sys.stdout.flush()
f = tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False); f.write(BANK.replace('\n', '\r\n').encode('utf-8')); f.close()
def fresh(b, w=1400):
    c = b.new_context(viewport={'width': w, 'height': 1200}); pg = c.new_page(); pg.set_default_timeout(6000)
    pg.on('console', lambda m: m.type == 'error' and ERR.append(m.text)); pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(IDX); pg.evaluate('localStorage.clear(); sessionStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    pg.set_input_files('#bankFile0', f.name); pg.wait_for_timeout(300)
    pg.locator('[data-exam]').first.click(); pg.wait_for_timeout(600)
    return pg
def phrases(pg):
    pg.evaluate('''() => { var m = UFTest.S.models.filter(function (x) { return x.name === 'Doppler Teste (padrão)'; })[0]; UFTest.useModel(m, true); }'''); pg.wait_for_timeout(400)
    for k in pg.evaluate("[].map.call(document.querySelectorAll('[data-sec]'), function (e) { return e.getAttribute('data-sec'); })"):
        if pg.locator('.sec.open [data-sec="%s"]' % k).count() == 0: pg.locator('[data-sec="%s"]' % k).click(); pg.wait_for_timeout(150)
    pg.mouse.move(900, 900); pg.wait_for_timeout(250)
CARDS = '''() => [].map.call(document.querySelectorAll('#navList .pcard'), function (c) { var t = c.querySelector('.ph1 b'), p = c.querySelector('.pb'), cs = getComputedStyle(c), ts = getComputedStyle(t);
  return { t: t.textContent, pad: /\\bpad\\b/.test(c.className), sel: /\\bsel\\b/.test(c.className), h: c.offsetHeight, fs: parseFloat(ts.fontSize), fw: ts.fontWeight, pfs: parseFloat(getComputedStyle(p).fontSize),
    bg: cs.backgroundColor, bl: cs.borderLeftWidth, blc: cs.borderLeftColor, bt: cs.borderTopWidth, btc: cs.borderTopColor, mt: cs.marginTop, mb: cs.marginBottom, sh: cs.boxShadow, pl: cs.paddingLeft + (cs.borderLeftWidth), tx: t.getBoundingClientRect().left - c.getBoundingClientRect().left }; })'''
HEADS = '''() => [].map.call(document.querySelectorAll('#navList .sec > .card .ct'), function (e) { return parseFloat(getComputedStyle(e).fontSize); })'''
def uniq(a): return sorted(set(a))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('UF_BROWSER') or None)
    for w, label in ((1400, 'painel estreito'), (1400, 'painel largo')):
        pg = fresh(b, w); phrases(pg)
        if label == 'painel largo':
            pg.evaluate("document.getElementById('left').style.width = '460px'"); pg.wait_for_timeout(250)
        cs = pg.evaluate(CARDS); hs = pg.evaluate(HEADS)
        ck(label + ': 9 cartões de frase', len(cs) == 9, len(cs))
        ck(label + ': todos os cartões têm a mesma altura (offsetHeight)', len(uniq([c['h'] for c in cs])) == 1, uniq([c['h'] for c in cs]))
        ck(label + ': mesma altura da prévia e mesmo título nos cartões (padrão) e comuns', uniq([c['fs'] for c in cs]) == [13.0] and uniq([c['pfs'] for c in cs]) == [12.0], (uniq([c['fs'] for c in cs]), uniq([c['pfs'] for c in cs])))
        ck(label + ': nenhum título de cartão é maior que o cabeçalho do grupo', max(c['fs'] for c in cs) < min(hs), (max(c['fs'] for c in cs), hs))
        ck(label + ': cabeçalhos de grupo todos com 14px', uniq(hs) == [14.0], uniq(hs))
        pads = [c for c in cs if c['pad']]; norm = [c for c in cs if not c['pad']]
        ck(label + ': há cartões (padrão) e comuns, incluindo Hipótese', len(pads) == 3 and len(norm) == 6, (len(pads), len(norm)))
        ck(label + ': um só estilo comum (fundo, borda, margem, sombra iguais em todos)', len(set((c['bg'], c['bt'], c['btc'], c['mt'], c['mb'], c['sh'], c['fw']) for c in norm)) == 1, norm[:2])
        ck(label + ': um só estilo (padrão), igual nas listas de frase e de Hipótese', len(set((c['bg'], c['bl'], c['blc'], c['bt'], c['btc'], c['mt'], c['mb'], c['sh'], c['fw']) for c in pads)) == 1, pads[:2])
        ck(label + ': (padrão) = mesma cor de fundo/margem/sombra do comum, só a barra à esquerda (t26u: sem negrito)', pads[0]['bg'] == norm[0]['bg'] and pads[0]['mt'] == norm[0]['mt'] and pads[0]['mb'] == norm[0]['mb'] and pads[0]['sh'] == norm[0]['sh'] and pads[0]['bl'] == '4px' and norm[0]['bl'] == '1px' and pads[0]['fw'] == '400' and norm[0]['fw'] == '400', (pads[0], norm[0]))
        ck(label + ': o texto começa no mesmo ponto em todos os cartões (barra não desloca)', len(uniq([round(c['tx']) for c in cs])) == 1, uniq([c['tx'] for c in cs]))
        ck(label + ': margem igual entre todos (sem espaço extra em volta do padrão)', uniq([c['mt'] for c in cs]) == ['0px'] and uniq([c['mb'] for c in cs]) == ['6px'], (uniq([c['mt'] for c in cs]), uniq([c['mb'] for c in cs])))
        # estados
        first = pg.locator('#navList .pcard').nth(1)
        base = pg.evaluate("(function(){var c=document.querySelectorAll('#navList .pcard')[1],s=getComputedStyle(c);return {bg:s.backgroundColor,bc:s.borderTopColor}})()")
        first.hover(); pg.wait_for_timeout(150)
        hv = pg.evaluate("(function(){var c=document.querySelectorAll('#navList .pcard')[1],s=getComputedStyle(c);return {bg:s.backgroundColor,bc:s.borderTopColor,h:c.offsetHeight}})()")
        ck(label + ': hover muda só o fundo (borda igual, mesma altura)', hv['bg'] != base['bg'] and hv['bc'] == base['bc'] and hv['h'] == cs[1]['h'], (base, hv))
        first.click(); pg.wait_for_timeout(250); pg.mouse.move(900, 900); pg.wait_for_timeout(150)
        sl = pg.evaluate("(function(){var c=document.querySelector('#navList .pcard.sel'),s=getComputedStyle(c);return {bg:s.backgroundColor,bc:s.borderTopColor,ol:s.outlineStyle}})()")
        acc = pg.evaluate("getComputedStyle(document.body).getPropertyValue('--accent').trim()")
        ck(label + ': selecionado = borda de destaque + fundo de destaque (distinto de hover) e sem anel de foco ao clicar', sl['bg'] != base['bg'] and sl['bc'] != base['bc'] and sl['bg'] != hv['bg'] and sl['ol'] == 'none', (sl, base, hv))
        ck(label + ': só 1 cartão selecionado', pg.locator('#navList .pcard.sel').count() == 1)
        hh = pg.evaluate("(function(){var c=document.querySelectorAll('#navList .sec > .card');return [].map.call(c,function(e){return {ol:getComputedStyle(e).outlineStyle,bg:getComputedStyle(e).backgroundColor,open:/open/.test(e.parentNode.className)}})})()")
        ck(label + ': cabeçalho de grupo clicado não fica com caixa de foco (mouse)', pg.evaluate("(function(){var h=document.querySelector('#navList .sec > .card');h.focus();return getComputedStyle(h).outlineStyle})()") == 'none')
        pg.locator('#navList .sec > .card').first.focus(); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(150)
        kb = pg.evaluate("(function(){var a=document.activeElement,s=getComputedStyle(a);return {ol:s.outlineStyle,w:s.outlineWidth,hasCard:/card/.test(a.className),usekbd:/usekbd/.test(document.body.className)}})()")
        ck(label + ': com o teclado o foco aparece como anel (e só aí)', kb['usekbd'] and kb['ol'] == 'solid' and kb['hasCard'], kb)
        pg.locator('#navList .pcard').nth(2).click(); pg.wait_for_timeout(200)
        ck(label + ': clique do mouse volta a tirar o anel', pg.evaluate("/usekbd/.test(document.body.className)") is False)
        pg.close()
    # ZEN-9b: 2 linhas no total, selecionado não abre, texto inteiro só no hover, cantos de 2 px, pouco recuo, clique fora recolhe
    pg = fresh(b); phrases(pg)
    L = "(function(){return [].map.call(document.querySelectorAll('#navList .pcard'),function(c){var a=c.querySelector('.ph1'),p=c.querySelector('.pb'),r=c.querySelector('.raw');return {h:c.offsetHeight,a:a.offsetHeight,p:p.offsetHeight,pv:getComputedStyle(p).display,rv:r?getComputedStyle(r).display:'none',sel:/\\bsel\\b/.test(c.className)}})})()"
    cs = pg.evaluate(L)
    ck('ZEN-9b: cartão recolhido = 2 linhas (título 18px + prévia de 1 linha 16px)', all(c['a'] == 18 and c['p'] == 16 and c['h'] <= 18 + 16 + 12 for c in cs), cs[:3])
    h0 = cs[1]['h']; pg.locator('#navList .pcard').nth(1).click(); pg.wait_for_timeout(250); pg.mouse.move(900, 900); pg.wait_for_timeout(150)
    sc = [c for c in pg.evaluate(L) if c['sel']]
    ck('ZEN-9b: selecionado não abre por extenso (mesma altura, prévia de 1 linha, texto cru escondido)', len(sc) == 1 and sc[0]['h'] == h0 and sc[0]['p'] == 16 and sc[0]['pv'] != 'none' and sc[0]['rv'] == 'none', (h0, sc))
    ck('ZEN-9b: sem mouse em cima, nada de texto inteiro', pg.evaluate("document.getElementById('phTip').style.display") == 'none')
    pg.locator('#navList .pcard.sel').hover(); pg.wait_for_timeout(200)
    tip = pg.evaluate("(function(){var t=document.getElementById('phTip'),c=document.querySelector('#navList .pcard.sel'),k=UFTest.S.phraseIndex[c.getAttribute('data-ph')];return {d:t.style.display,t:t.textContent,src:k.src}})()")
    ck('ZEN-9b: hover no selecionado mostra o texto inteiro (tooltip)', tip['d'] == 'block' and tip['t'].replace('\r', '').split('\n')[-1].strip() != '' and tip['t'].strip()[:20] == tip['src'].strip()[:20], tip)
    pg.locator('#navList .pcard').nth(3).hover(); pg.wait_for_timeout(200)
    ck('ZEN-9b: hover em outro cartão também mostra o texto inteiro', pg.evaluate("document.getElementById('phTip').style.display") == 'block')
    rad = pg.evaluate("(function(){var q=['#navList .pcard','#navList .sec > .card','button','.uc-sec','.uc-calc','.pill'],o={},i,e;for(i=0;i<q.length;i++){e=document.querySelector(q[i]);if(e){o[q[i]]=getComputedStyle(e).borderTopLeftRadius}}return o})()")
    ck('t26u: cantos de 4 px (um valor só) em cartões, botões, calculadoras e painéis', all(v in ('4px', '0px') for v in rad.values()) and rad.get('#navList .pcard') == '4px' and rad.get('.uc-sec') == '4px' and rad.get('button') == '4px', rad)
    big = pg.evaluate("(function(){var r=[],l=document.styleSheets,i,j,c;for(i=0;i<l.length;i++){try{c=l[i].cssRules}catch(x){continue}for(j=0;j<c.length;j++){var m=/border-radius:\\s*([^;]+)/.exec(c[j].cssText||'');if(m&&/([5-9]|\\d\\d)px/.test(m[1]))r.push(c[j].selectorText+' '+m[1])}}return r})()")
    ck('t26u: nenhum canto acima de 4 px na folha de estilos (só o ponto redondo de 50%)', big == [], big)
    ind = pg.evaluate("(function(){var c=document.querySelector('#navList .pcard'),l=document.getElementById('navList'),a=c.getBoundingClientRect(),b=l.getBoundingClientRect();return {left:a.left-b.left,right:b.right-a.right,w:a.width,lw:b.width}})()")
    ck('ZEN-9b: cartão usa a largura do painel (recuo total de no máximo 10 px de cada lado)', ind['left'] <= 10 and ind['right'] <= 22, ind)
    nopen = "document.querySelectorAll('#navList .sec.open').length"
    o1 = pg.evaluate(nopen); pg.mouse.click(700, 300); pg.wait_for_timeout(250)
    ck('ZEN-9b: clique fora do campo de pesquisa (no editor) recolhe todos os grupos', o1 > 1 and pg.evaluate(nopen) == 0, (o1, pg.evaluate(nopen)))
    pg.locator('[data-sec]').first.click(); pg.wait_for_timeout(200)
    ck('ZEN-9b: clicar num cabeçalho ainda abre o grupo (não conta como clique fora)', pg.evaluate(nopen) == 1)
    pg.locator('#navList .pcard').first.click(); pg.wait_for_timeout(200)
    ck('ZEN-9b: clicar num cartão não recolhe a lista', pg.evaluate(nopen) == 1)
    pg.fill('#navSearch', 'a'); pg.wait_for_timeout(400); o2 = pg.evaluate(nopen)
    pg.locator('#navSearch').click(); pg.wait_for_timeout(150)
    ck('ZEN-9b: clicar no próprio campo de pesquisa não recolhe', o2 > 1 and pg.evaluate(nopen) == o2, (o2, pg.evaluate(nopen)))
    pg.mouse.click(700, 300); pg.wait_for_timeout(250)
    ck('t26u: com pesquisa digitada, clique fora mantém abertos os grupos com resultado (cartões à vista)', pg.evaluate(nopen) == o2 and pg.locator('#navList .pcard').count() > 0, (o2, pg.evaluate(nopen)))
    pg.click('#navSearchX'); pg.wait_for_timeout(300)
    ck('t26u: limpar a pesquisa recolhe tudo', pg.evaluate(nopen) == 0, pg.evaluate(nopen))
    pg.locator('#navSearch').click(); pg.keyboard.type('b'); pg.wait_for_timeout(400)
    ck('ZEN-9b: digitar de novo na pesquisa volta a abrir os grupos encontrados', pg.evaluate(nopen) > 0)
    pg.close()
    # busca: mesmos cartões e mesma altura
    pg = fresh(b); phrases(pg); pg.fill('#navSearch', 'umbilical'); pg.wait_for_timeout(500)
    cs = pg.evaluate(CARDS)
    ck('busca: cartões com a mesma altura', len(cs) > 3 and len(uniq([c['h'] for c in cs])) == 1, uniq([c['h'] for c in cs]))
    pg.close()
    # tema escuro
    pg = fresh(b); pg.evaluate("document.body.className = 'theme-dark'"); phrases(pg)
    cs = pg.evaluate(CARDS)
    ck('tema escuro: mesma altura e mesma escala', len(uniq([c['h'] for c in cs])) == 1 and uniq([c['fs'] for c in cs]) == [13.0], (uniq([c['h'] for c in cs]), uniq([c['fs'] for c in cs])))
    pg.close()
    # Modelos e Exames
    pg = fresh(b)
    ex = pg.evaluate("[].map.call(document.querySelectorAll('#navList .card'), function (c) { return [c.offsetHeight, parseFloat(getComputedStyle(c.querySelector('.ct')).fontSize), c.querySelector('.ct').offsetHeight]; })")
    pg.locator('#left').get_by_text('Modelos', exact=True).first.click(); pg.wait_for_timeout(300)
    md = pg.evaluate('''() => [].map.call(document.querySelectorAll('#navList .card'), function (c) { var s = getComputedStyle(c), t = getComputedStyle(c.querySelector('.ct')); return { t: c.querySelector('.ct').textContent.slice(0, 20), h: c.offsetHeight, fs: parseFloat(t.fontSize), fw: t.fontWeight, pad: /\\bpad\\b/.test(c.className), mt: s.marginTop, mb: s.marginBottom, sh: s.boxShadow, bl: s.borderLeftWidth, th: c.querySelector('.ct').offsetHeight }; })''')
    ck('Modelos: 3 cartões, mesma altura (mesmo o de nome comprido) e título de 13px em 1 linha', len(md) == 3 and len(uniq([m['h'] for m in md])) == 1 and uniq([m['fs'] for m in md]) == [13.0] and uniq([m['th'] for m in md]) == [18], md)
    ck('Modelos: (padrão) com barra e sem negrito (t26u); comum sem barra e sem negrito; mesma margem/sombra', [m['fw'] for m in md if m['pad']] == ['400'] and uniq([m['fw'] for m in md if not m['pad']]) == ['400'] and uniq([m['mt'] for m in md]) == ['0px'] and uniq([m['mb'] for m in md]) == ['6px'] and len(uniq([m['sh'] for m in md])) == 1, md)
    ck('Exames: cartões de mesma altura e título de 13px', len(uniq([e[0] for e in ex])) == 1 and uniq([e[1] for e in ex]) == [13.0], ex)
    ck('Calculadoras: cabeçalhos dos grupos com 14px (mesma escala)', pg.evaluate("[].every.call(document.querySelectorAll('.uc-h'), function (h) { return getComputedStyle(h).fontSize === '14px'; })"))
    # t26u: um só sistema de botões (altura, fonte, borda, canto, cor), rodapé simétrico, setas/alinhamento/configurações padronizados
    pg.close(); pg = fresh(b); phrases(pg); pg.evaluate("UFTest.useModel(UFTest.S.models[0], true)"); pg.wait_for_timeout(400)
    BT = """() => [].map.call(document.querySelectorAll('#centerHead button, #navTools button, #right .rhead button, #ucReset, .trocar'), function (e) { var s = getComputedStyle(e), r = e.getBoundingClientRect();
      return { id: e.id || e.className, vis: r.width > 0, h: Math.round(r.height), w: Math.round(r.width), top: Math.round(r.top), fs: s.fontSize, fw: s.fontWeight, br: s.borderTopLeftRadius, bw: s.borderTopWidth, bc: s.borderTopColor, ff: s.fontFamily }; })"""
    bt = [x for x in pg.evaluate(BT) if x['vis']]
    main = [x for x in bt if x['id'] not in ('trocar', 'navBack')]
    ck('t26u: todos os botões com a mesma altura (30px)', uniq([x['h'] for x in main]) == [30], [(x['id'], x['h']) for x in main if x['h'] != 30])
    ck('t26u: todos os botões com o mesmo canto (4px), borda de 1px e fonte', uniq([x['br'] for x in bt]) == ['4px'] and uniq([x['bw'] for x in bt]) == ['1px'] and len(uniq([x['ff'] for x in bt])) == 1, [(x['id'], x['br'], x['bw']) for x in bt])
    ck('t26u: mesmo tamanho de letra nos botões de texto (13px), sem negrito', uniq([x['fs'] for x in main if x['id'] not in ('btnSettings', 'rightToggle', 'repPrev', 'repNext') and 'tb' not in x['id']]) == ['13px'] and uniq([x['fw'] for x in bt]) == ['400'], uniq([(x['id'], x['fs'], x['fw']) for x in main]))
    ck('t26u: botões pequenos de voltar/trocar iguais entre si (24px)', len(uniq([x['h'] for x in bt if x['id'] in ('trocar', 'navBack')])) <= 1, [x for x in bt if x['id'] in ('trocar', 'navBack')])
    ck('t26u: Limpar da calculadora igual aos outros botões (altura, letra, borda)', any(x['id'] == 'ucReset' and x['h'] == 30 and x['fs'] == '13px' for x in bt), [x for x in bt if x['id'] == 'ucReset'])
    icons = [x for x in bt if x['id'] in ('repPrev', 'repNext', 'btnSettings', 'rightToggle') or x['id'] == 'tb']
    ck('t26u: botões de ícone (setas, configurações, recolher, barra do editor) são quadrados de 30x30 com borda', len(icons) >= 4 and uniq([(x['w'], x['h']) for x in icons]) == [(30, 30)] and uniq([x['bw'] for x in icons]) == ['1px'], [(x['id'], x['w'], x['h']) for x in icons])
    ck('t26u: setas anterior/próximo desenhadas (sem os triângulos ▲▼ soltos)', pg.evaluate("document.querySelectorAll('#repPrev .chev-u, #repNext .chev-d').length") == 2 and pg.evaluate("(document.getElementById('repPrev').textContent + document.getElementById('repNext').textContent).replace(/\\s/g, '')") == '')
    fb = pg.evaluate("""() => [].map.call(document.querySelectorAll('#fmtBar .tb'), function (e) { var r = e.getBoundingClientRect(), i = e.querySelector('.ali'); return { w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), ali: !!i, iw: i ? Math.round(i.getBoundingClientRect().width) : 0, cx: i ? Math.round((i.getBoundingClientRect().left + i.getBoundingClientRect().right) / 2 - (r.left + r.right) / 2) : 0 }; })""")
    al = [x for x in fb if x['ali']]
    ck('t26u: barra do editor: botões do mesmo tamanho na mesma linha', uniq([(x['w'], x['h']) for x in fb]) == [(30, 30)] and len(uniq([x['top'] for x in fb])) == 1, fb)
    ck('t26u: 4 botões de alinhamento com ícone de linhas do mesmo tamanho, centrado', len(al) == 4 and uniq([x['iw'] for x in al]) == [14] and all(abs(x['cx']) <= 1 for x in al), al)
    pg.click('#tabFrases'); pg.wait_for_timeout(300)
    nt = [x for x in pg.evaluate(BT) if x['vis'] and x['id'] in ('tPAdd', 'tPImp', 'tPEdit')]
    ck('t26u: rodapé das frases: três botões iguais na mesma linha', len(nt) == 3 and len(uniq([x['w'] for x in nt])) == 1 and len(uniq([x['top'] for x in nt])) == 1, nt)
    pg.evaluate("UFTest.S.settings.leftW = 210; UFTest.S && document.getElementById('splitL') && window.dispatchEvent(new Event('resize'))"); pg.wait_for_timeout(300)
    nt = [x for x in pg.evaluate(BT) if x['vis'] and x['id'] in ('tPAdd', 'tPImp', 'tPEdit')]
    ck('t26u: painel estreito: continuam três botões iguais numa linha só', len(nt) == 3 and len(uniq([x['w'] for x in nt])) == 1 and len(uniq([x['top'] for x in nt])) == 1, nt)
    cw = pg.evaluate("[].map.call(document.querySelectorAll('#navList .card .ct, #navList .pcard .ph1 b, #right .uc-h'), function (e) { return getComputedStyle(e).fontWeight; })")
    ck('t26u: nenhum cartão em negrito (inclusive os padrão)', len(cw) > 0 and uniq(cw) == ['400'], uniq(cw))
    # t27u: engrenagem desenhada; janela de Configurações no mesmo padrão de botões
    ck('t27u: botão Configurações com engrenagem desenhada (sem o caractere ⚙)', pg.evaluate("!!document.querySelector('#btnSettings .gear i')") and '⚙' not in pg.evaluate("document.getElementById('btnSettings').textContent"), pg.evaluate("document.getElementById('btnSettings').innerHTML"))
    gs = pg.evaluate("""() => { var e = document.getElementById('btnSettings'), s = getComputedStyle(e), r = e.getBoundingClientRect(), g = e.querySelector('.gear');
      return { h: Math.round(r.height), w: Math.round(r.width), br: s.borderTopLeftRadius, bw: s.borderTopWidth, bc: s.borderTopColor, fw: s.fontWeight, gw: g ? Math.round(g.getBoundingClientRect().width) : 0, gh: g ? Math.round(g.getBoundingClientRect().height) : 0 }; }""")
    ck('t27u: Configurações é um quadrado 30x30, canto 4px, borda visível, sem negrito', gs['h'] == 30 and gs['w'] == 30 and gs['br'] == '4px' and gs['bw'] == '1px' and gs['bc'] != 'rgba(0, 0, 0, 0)' and gs['fw'] == '400' and gs['gw'] == 14 and gs['gh'] == 14, gs)
    pg.click('#btnSettings'); pg.wait_for_timeout(400)
    mb = pg.evaluate("""() => [].map.call(document.querySelectorAll('#modal button, #modal .btn, #modalX'), function (e) { var s = getComputedStyle(e), r = e.getBoundingClientRect();
      return { id: e.id || e.className, h: Math.round(r.height), w: Math.round(r.width), vis: r.width > 0, fs: s.fontSize, fw: s.fontWeight, br: s.borderTopLeftRadius, bw: s.borderTopWidth, bc: s.borderTopColor }; }).filter(function (x) { return x.vis; })""")
    mx = [x for x in mb if x['id'] == 'modalX']
    ck('t27u: fechar da janela Configurações é 30x30 com borda visível', len(mx) == 1 and mx[0]['h'] == 30 and mx[0]['w'] == 30 and mx[0]['br'] == '4px' and mx[0]['bw'] == '1px' and mx[0]['bc'] != 'rgba(0, 0, 0, 0)', mx)
    bodybt = [x for x in mb if x['id'] != 'modalX']
    ck('t27u: botões dentro de Configurações com 30px, letra 13px, canto 4px, sem negrito', len(bodybt) >= 4 and uniq([x['h'] for x in bodybt]) == [30] and uniq([x['fs'] for x in bodybt]) == ['13px'] and uniq([x['br'] for x in bodybt]) == ['4px'] and uniq([x['fw'] for x in bodybt]) == ['400'], bodybt)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ck('sem erros no console', not ERR, ERR)
    b.close()
print('%d/%d passed' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
