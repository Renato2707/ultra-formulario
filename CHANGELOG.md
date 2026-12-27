# Histórico de mudanças — Ultra Formulário

Editor de laudos de ultrassonografia (HTML/JS estático, ES5, sem dependências).
O banco de frases **nunca** faz parte do repositório.

> Marcadores de rodada: o conector usado para publicar não cria tags git, e as
> rodadas anteriores a este repositório não têm commit próprio. Cada rodada
> abaixo tem um marcador `[etapa-XX]` que faz o papel de tag. O primeiro backup
> publicado (estado B25) está nos commits iniciais de `main`; D1 entra nos
> commits seguintes.
>
> Descrições de B15–B20 são um resumo a partir dos registros disponíveis.

## [etapa-t41u] t41u: colar "escolher" usa só a lista do exame aberto — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Queixa**: colar uma linha que é só `escolher` (sozinha ou no meio de um bloco) podia montar o campo de lista de **outro** exame. Linhas com o mesmo texto fixo e opções diferentes (ex.: abertura com listas distintas em dois exames) ficavam com a primeira do banco, não com o exame aberto.
- **Causa** (`js/ui-import.js`): o `lit` da linha era calculado com `\?\+?\[[^\]]*\]`, que corta no primeiro `]` e deixa letras de `?[ ]` aninhados; essa linha só de lista ia para o início da busca. `rgTry` aceitava `escolher` em qualquer `rgSelOnly` e, no empate, ficava com o primeiro padrão.
- **Mudança**: o `lit` remove `?[…]` / `?+[…]` de dentro para fora e só então conta as letras fixas. Cada padrão guarda os exames de origem e se é só lista (`TODOS` vale para qualquer exame). `escolher` (com ou sem `. : ; ,` no fim) só vira campo se o exame aberto tiver **exatamente uma** linha só de lista compatível; senão fica texto comum. `___`, `*` e `__,_` sozinhos continuam texto comum. A junção de linhas quebradas não começa nem inclui essas linhas. Em `rgTry`, os padrões do exame aberto (e de `TODOS`) são testados antes dos demais.
- **Testes**: `test/t41u_test.py` (banco genérico): Exame A com uma lista e Exame B (antes no banco) com lista aninhada; `escolher` / bloco / `escolher.`; exame sem lista; exame com duas listas; `___` / `*` / `__,_`; opção já escolhida; mesmo texto fixo com listas diferentes; Ctrl+Z.
- **Suíte**: `t41u_test.py` 20/20; `t40u_test.py` 44/44; `colar_test.py` 54/54; `colar2_test.py` 17/17; `colar3_test.py` 22/22.

## [etapa-t40u] t40u: colar de volta uma linha do banco reconhece campos, cálculo e marca crítica — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Queixa** (Edge, `t40u`): no modelo obstétrico de 2º/3º trimestre, remover a linha crítica da IG pelo peso fetal e colá-la de volta (uma linha só) deixava o texto puro: os `___` não viravam campo, a calculadora **IG pelo PFE** não preenchia (ponto cinza) e a linha saía da revisão obrigatória (sumiam **Confirmar** / **Remover**).
- **Causa** (`js/ui-import.js`): o reconhecimento do texto colado (`recognizeText`) só rodava quando havia quebra de linha (`/\n/`), isto é, 2 ou mais linhas. Uma linha única do banco entrava com `insertText`, sem `<span class="fld">` e sem `crit`.
- **Mudança**: fora de um campo, qualquer colagem passa pelo reconhecimento, inclusive uma linha só (com ou sem `\n` no fim). Se a linha inteira corresponde a uma linha do banco, voltam os campos e a marca crítica (`crit` / `crit-instr`); `___`, `__,_`, `escolher` e `texto` viram campo **vazio** (sem `f-ok` e sem `data-paste`), para as calculadoras preencherem na hora. Texto comum (uma palavra, um trecho) continua texto puro. Colar dentro de um campo continua no campo. Depois da colagem reconhecida, as calculadoras (biometria, volume, Doppler, TI-RADS) rodam no mesmo passo; Desfazer continua um passo só (`t30u`). A marca crítica da IG pelo PFE permanece depois do cálculo (`t34u`). Os botões **Confirmar** / **Editar** / **Remover** da revisão seguem o `critState` de sempre: com a marca de volta, a linha reaparece.
- **Testes**: `test/t40u_test.py` (banco genérico): colar 1 linha crítica com `___` e PFE já preenchido; remover no editor ou na revisão e colar de volta (sem `\n` e com `\n`); linha preenchida; `__,_` vazio; palavra comum; colar no meio de outra linha sem parti-la; colar dentro de campo; Ctrl+Z / botão Desfazer; revisão com Confirmar / Editar / Remover, inclusive Remover + desclicar e Editar.
- **Suíte**: `t40u_test.py` 44/44; `t39u_test.py` 42/42; `t37u_test.py` 75/75; `t34u_test.py` 24/24; `c6e_test.py` 45/45; `c6p_test.py` 55/55; `c7_test.py` 136/136; `c9_test.py` 60/60; `colar_test.py` 54/54; `colar2_test.py` 17/17; `colar3_test.py` 22/22; `lote_test.py` 52/52; `c6o_test.py` 43/43; `c6b_test.py` 61/61; `t30u_test.py` 43/43.

## [etapa-t39u] t39u: rodapé da revisão de críticas acompanha os campos vazios — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Queixa** (Edge, `t39u`): na janela "Linhas críticas — revisão obrigatória", com campo vazio só numa linha crítica, clicar **Remover** zerava os campos vazios, mas o rodapé continuava com `0 campo(s) vazio(s).`, **Voltar e preencher** e **Copiar/Gerar/Imprimir assim mesmo**.
- **Causa** (`js/ui-output.js`): os botões do rodapé eram montados uma vez, ao abrir a janela. O `syncFoot` só ligava/desligava o botão já existente e, com pendência, reescrevia a contagem antiga. Quando a contagem passava de `> 0` para `0` (ou voltava ao desclicar **Remover**), o rodapé não trocava de modo.
- **Mudança**: a cada Confirmar, Remover, desclicar ou Editar (se a linha removida volta antes de fechar), o rodapé é remontado com a contagem atual. Sem campo vazio, ou com "Avisar quando houver campos não preenchidos" desligado: some o aviso e **Voltar e preencher**; aparece **Copiar**, **Gerar** ou **Imprimir**, desativado enquanto houver crítica pendente. Com campo vazio e o aviso ligado: `<N> campo(s) vazio(s).` (e `Linhas críticas revisadas. ` quando não há pendência), **Voltar e preencher** e `<Ação> assim mesmo`. Se ainda restar campo vazio fora da linha removida, a contagem cai e o aviso permanece. O t37u segue igual: contorno, desclicar, janela aberta depois do último item, Cancelar e × sem executar a ação.
- **Testes**: `test/t39u_test.py` (banco genérico): Remover zera campos e troca o rodapé; desclicar devolve o aviso; Copiar/Gerar/Imprimir explícitos; duas críticas; Confirmar/desclicar Confirmar; campo vazio fora da linha removida; aviso desligado; Cancelar, × e Editar.
- **Suíte**: `t39u_test.py` 42/42; `t37u_test.py` 75/75; `t32u_test.py` 48/48; `d3_test.py` 36/36; ES5 (`c7_test.py` 136/136, `c9_test.py` 60/60).

## [etapa-t37u] t37u: revisão de críticas com contorno e desclicar; peso prostático calculado no laudo — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Queixa 1**: na janela "Linhas críticas — revisão obrigatória", depois de Confirmar ou Remover, o botão não mostrava o clique e não dava para desfazer na hora.
- **Causa** (`js/ui-output.js`): o clique marcava o item como feito, desativava Confirmar/Editar/Remover e, na última linha, copiava/gerava (ou liberava "assim mesmo"). Não havia como desclicar.
- **Mudança**: o item permanece na janela. Confirmar ou Remover deixa um contorno discreto no botão clicado. Clicar de novo no mesmo botão desfaz: a confirmação cai, ou a linha removida volta com o texto e a marca. Clicar no outro botão desfaz o anterior e aplica o novo. Editar continua fechando a janela; se a linha tinha sido removida, ela volta antes. O rodapé de pendências e o "assim mesmo" acompanham o que ainda falta revisar.
- **Último item**: a janela não fecha e não copia/gera/imprime sozinha, mesmo sem campos vazios ou com o aviso de campos vazios desligado. Sem campos vazios (ou com o aviso desligado), o rodapé mostra Copiar, Gerar ou Imprimir, desativado enquanto houver item pendente e ativado quando todos estiverem resolvidos; desclicar desativa de novo. Com campos vazios e o aviso ligado, continuam "Voltar e preencher" e "assim mesmo". Cancelar e × fecham sem copiar/gerar/imprimir.
- **Queixa 2**: no modelo de próstata, "Peso prostático estimado em ___ g" não era preenchido depois das medidas `35 x 40 x 35 mm`.
- **Causa** (`js/calc-vol.js`): o cálculo só reconhecia campo seguido de `cm³` e texto com "volume" ou "~". A linha do peso está em gramas, na linha seguinte às medidas, e começa com "Peso".
- **Mudança**: reconhece "Peso prostático … ___ g" (ou gramas), pega o trio de medidas na mesma frase, na frase anterior ou na linha anterior, e preenche com o mesmo elipsoide já usado no volume (L × AP × T × 0,523; g ≈ cm³). Aceita medidas em mm ou cm. Volume em cm³ e as outras calculadoras ficam iguais.
- **Testes**: `test/t37u_test.py` (banco genérico): confirmar + contorno + desclicar, remover + restaurar texto/marca, alternar, liberação do "assim mesmo", último item sem fechar a janela, Copiar/Gerar/Imprimir explícitos, aviso de campos desligado, Editar, Desfazer/Refazer, peso em mm/cm, mesma linha, mudança de medida. `d3_test.py` e `t32u_test.py` passam a clicar o botão do rodapé depois da última revisão.
- **Suíte**: `t37u_test.py` 75/75; `t32u_test.py` 48/48; ES5 (`c7_test.py` 136/136, `c9_test.py` 60/60). Na rodada completa, 42/45 arquivos. `c6f_test.py` 26/27 (duas abas; o mesmo caso falha em `main` neste ambiente). `c6o_test.py` falhou ao recarregar a pasta. `d3_test.py` passou 36/36 sozinho numa rodada e oscilou nos casos de pasta/abas noutra. Os casos da revisão de críticas em `d3_test.py` passaram em todas as rodadas.

## [etapa-t35u] t35u: o campo de preenchimento não some ao inserir frase abaixo do parágrafo — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Queixa**: no modelo Transvaginal (padrão), o parágrafo do endométrio tinha um campo vazio entre "de" e "mm". Depois de inserir a frase "Saco 0" logo abaixo, o campo desaparecia e ficava só o espaço ("de   mm").
- **Causa** (`js/ui-editor.js`, `insertBlock`): o clique no campo vazio seleciona o placeholder inteiro (D3c); o duplo clique no campo preenchido seleciona o valor. Inserir a frase no cursor chamava `execCommand('delete')` nessa seleção. No Chromium/Edge, apagar o texto inteiro do campo tira o `<span class="fld">`. O mesmo acontecia com campo de texto, decimal, escolha, linha crítica, dois campos no mesmo parágrafo e com a inserção de linhas da calculadora.
- **Mudança**: se a seleção está só dentro de um campo (texto do campo ou o chip da escolha), a inserção recolhe o cursor e não apaga o campo. Seleção de texto comum e `@@SUBSTITUI` do parágrafo padrão continuam como antes.
- **Testes**: `test/t35u_test.py` (banco genérico): cenário da captura (campo vazio + frase de outro exame abaixo), caret no fim/início, campo preenchido, dois campos, linha crítica, `@@ABAIXO_DE`, `@@SUBSTITUI`, desfazer/refazer, frase com campo, texto/decimal/escolha, inserção da calculadora, campo esvaziado de novo.
- **Suíte**: `t35u_test.py` 30/30. Na rodada completa, 43/44 arquivos; `c6o_test.py` falhou ao recarregar a pasta (`srcLines` ainda indefinido) e passou 43/43 sozinho. Casos da rodada completa: 2139/2139 nos arquivos que imprimiram contagem.

## [etapa-t34u] t34u: a calculadora não tira a marca da linha crítica ao preencher a IG pelo peso fetal — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Queixa**: no modelo Obstétrica de 2º ou 3º trimestre, com "IG pelo PFE" ligada, a linha "Idade gestacional estimada pelo peso fetal" ficava preenchida e o rodapé mostrava menos linhas críticas do que o modelo tem. O azul na linha era a seleção do texto, não a marca crítica (sublinhado vermelho).
- **Causa** (`js/ui-fields.js`, `critFix`): ao completar a biometria, a calculadora reescreve várias linhas no mesmo passo (peso, IG composta, IG pelo PFE, percentis). A correção das marcas tratava isso como Enter ou colar (2 ou mais linhas mudadas). A linha crítica da IG pelo PFE já não tinha o texto antigo, e o único trecho igual no fim era o ponto final, que não conta como palavra. A marca `crit` era tirada. A linha preenchida deixava de ser pendente e podia sair no laudo sem a revisão obrigatória. O mesmo acontecia ao mudar uma medida depois, e também se a linha já tinha sido confirmada: a confirmação caía e a marca sumia, em vez de a linha voltar a pendente.
- **Mudança**: se o número de linhas e as próprias linhas (`<div>`) são os mesmos, a edição foi só de texto (calculadora ou digitação). As marcas ficam. Enter, colar e apagar linhas continuam com a regra anterior.
- **Testes**: `test/t34u_test.py` (banco genérico): preencher com a calculadora ligada, mudar medida, digitar no campo, confirmar e recalcular, desfazer/refazer, colar, recarregar o modelo, linha vazia, ligar a calculadora depois de preencher.
- **Suíte**: `t34u_test.py` 24/24. Na rodada completa, 42/43 arquivos; `c6f_test.py` 26/27 (oscila na rodada completa e passa 27/27 sozinho, como já ocorria) e `d3_test.py` 32/34 na rodada completa, 34/34 sozinho. Casos da rodada completa: 2149/2152.

## [etapa-t32u] t32u + t33u: "Gerar/Copiar assim mesmo" e pasta escolhida para salvar — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **t32u** (`js/ui-output.js`, `css/app.css`): "Gerar/Copiar assim mesmo" deixa de usar o estilo discreto (sem borda, cinza, fonte 12px), que parecia desativado mesmo quando podia ser clicado, principalmente na janela "Campos vazios". Passa a ter a aparência dos outros botões (30 px, borda, canto 4px, sem negrito). Continua desativado só enquanto houver linha crítica pendente (a revisão obrigatória não pode ser pulada); depois de revisar todas, fica ativo e gera/copia.
- **t33u** (`js/ui-output.js`): com pasta escolhida nas Configurações, o Gerar esperava a consulta de permissão da pasta antes de abrir o "Salvar como" ou a janela do nome. Agora usa a pasta guardada em memória (carregada ao abrir o app e ao escolher a pasta) e abre o "Salvar como" / a janela do nome dentro do próprio clique.
- **t33u**: quando não dava para gravar na pasta escolhida com "salvar direto" (permissão negada ou erro de gravação), o arquivo era baixado em Downloads sem perguntar. Agora abre o "Salvar como" (começando na pasta escolhida). Quando o "Salvar como" falha, a janela do nome passa a oferecer gravar na pasta escolhida, em vez de baixar. Sem o "Salvar como", com pasta escolhida, a janela do nome grava na pasta. Se o "Salvar como" com a pasta inicial falhar, continua tentando sem a pasta inicial. Cancelar o "Salvar como" continua sem baixar nada.
- **Testes**: `test/t32u_test.py` novo; `test/t31u_test.py` ajustado aos casos de permissão negada / erro de gravação (agora abrem o "Salvar como").

## [etapa-t31u] t31u: Gerar e a última pasta; pasta para salvar o laudo nas Configurações — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Gerar** (`js/ui-output.js`): o "Salvar como" (`showSaveFilePicker`) passa a receber o `id` fixo `ultra-formulario-laudo`, para o navegador lembrar a última pasta em que um laudo foi salvo. No Chromium 157 do Linux, aberto por `file://` e com as janelas de arquivo do sistema, o "Salvar como" voltou a abrir na pasta pessoal mesmo depois de salvar em outra pasta (na mesma sessão e depois de reabrir o navegador). Por isso a forma garantida de abrir sempre na mesma pasta é escolher a pasta nas Configurações.
- **Configurações** (`js/ui-settings.js`): na seção "Copiar / Gerar", linha "Pasta para salvar:" com os botões "Escolher pasta" (depois "Trocar pasta") e "Remover pasta", o nome da pasta escolhida, e a opção "Salvar direto na pasta escolhida" (desabilitada enquanto não há pasta). Mesmo padrão visual dos outros botões. A pasta escolhida (`showDirectoryPicker`, permissão de gravar) fica guardada no IndexedDB do app, chave `saveDir`, separada da pasta de dados; o nome da pasta e a opção ficam nas configurações (`saveFolderName`, `saveToFolder`), junto com as demais.
- **Comportamento do Gerar**: com pasta escolhida e a opção marcada, abre a janela do nome do arquivo; "Gerar" grava o arquivo nessa pasta com o nome editado, e "Cancelar" não grava nada. Com pasta escolhida e a opção desmarcada, abre o "Salvar como" já nessa pasta (`startIn`), mesmo quando o navegador volta a pedir permissão depois de reabrir. Sem pasta escolhida, o "Salvar como" abre como antes, com o `id`. Se a permissão for negada, se a gravação falhar ou se o "Salvar como" falhar com `startIn`, o app volta ao caminho anterior (Salvar como sem `startIn`, ou download normal). Navegador sem `showDirectoryPicker` (IE11): a linha da pasta não aparece e as Configurações funcionam como antes.
- **Limite**: ao reabrir o navegador, a permissão de gravar na pasta escolhida volta a "perguntar"; com "salvar direto", o navegador pede permissão de novo no clique em "Gerar" da janela do nome.
- **Testes**: `test/t31u_test.py` novo.

## [etapa-t30u] t30u: Desfazer/Refazer do laudo recupera as frases críticas e volta ao laudo anterior depois de trocar de template ou de Limpar — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Causas**: o Desfazer usava o desfazer do próprio navegador, misturado com pilhas próprias de um passo só (inserção de frase, escolha, remoção de linha). Carregar um modelo são vários passos do navegador, e o último é a inserção das frases `@@SEMPRE` (assinatura, linhas críticas): Ctrl+Z desfazia só essa inserção, as linhas críticas da assinatura sumiam e o laudo anterior nunca voltava. O Limpar, com modelo carregado, recarrega o modelo pelo mesmo caminho, então depois de "template novo + Limpar" não dava para recuperar o laudo anterior. As pilhas próprias eram zeradas por outras operações e comparavam só o texto, não a marcação das linhas críticas.
- **Mudança** (`js/ui-fields.js`): o laudo passa a ter histórico próprio. Cada estado guarda o HTML do laudo (com as marcações das linhas críticas, confirmações, campos e hipóteses) e o modelo/exame ativo. Desfazer/Refazer (botões, Ctrl+Z, Ctrl+Y, Ctrl+Shift+Z, com o foco no laudo) voltam a esses estados inteiros. Cada ação do usuário é um passo: carregar modelo + `@@SEMPRE`, Limpar, inserir frase + hipótese, colar laudo e inserções das calculadoras (com o que elas reescrevem logo depois) contam como um passo só. Confirmar uma linha crítica na revisão também é um passo. O histórico não é apagado ao trocar de template nem ao Limpar; depois de Desfazer/Refazer, o que as calculadoras reescrevem sozinhas entra no estado restaurado, sem criar passo novo. Nos campos fora do laudo (pesquisa, banco etc.) o Ctrl+Z continua sendo o do navegador.
- **Testes**: `test/t30u_test.py` novo (banco genérico): digitação, apagar linha crítica, frase crítica, confirmar crítica, hipótese, troca de template por cima do laudo, template novo + Limpar, Limpar direto, botões da barra, colar laudo, refazer, escolha de lista, Escape na lista, calculadora.

## [etapa-t28u] t28u: Gerar deixa escolher a pasta e o nome do arquivo; frase de histerectomia no banco — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

- **Gerar** (`js/ui-output.js`): se o navegador tem `window.showSaveFilePicker` (Edge/Chrome), abre a janela "Salvar como" com o nome padrão atual (`suggestedName`), onde dá para escolher a pasta e mudar o nome; o conteúdo gravado é o mesmo de antes (BOM UTF-8 + texto do laudo). Cancelar nessa janela não baixa nada nem mostra erro. Se o seletor não existe (IE11) ou falha por outro motivo, abre uma janela "Gerar" com o campo "Nome do arquivo" já preenchido com o nome padrão; "Gerar" faz o download normal (ou `msSaveOrOpenBlob` no IE11) com o nome escolhido, e "Cancelar" não baixa nada. Chamadas com `.then`, sem async/await.
- **Banco de frases** (fora do repositório): cartão "Histerectomia" no fim da seção Útero da Pélvica Ginecológica (também usado pela Transvaginal), com o texto do útero dos templates "Histerectomia 1" e "Histerectomia 2", palavra por palavra.
- **Testes**: `test/t28u_test.py` novo (seletor, cancelamento, falha, sem seletor, IE11, conteúdo idêntico).

## [etapa-t27u] t27u: engrenagem das configurações desenhada no padrão dos outros botões; títulos dos relatórios de volta em MAIÚSCULAS — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Pedido: o botão de configurações “não mexeu” (t26u); os títulos dos relatórios devem ficar em maiúsculas (`@@EXAME_FULL` e a 1ª linha de cada `@@TEMPLATE`).

- **Botão Configurações** (`index.html`, `css/app.css`): a caixa já estava no padrão (30×30, borda, canto 4 px) — a cópia do pendrive era a de `main`. O que não tinha mudado era o ícone: continuava o caractere ⚙, que muda de cara conforme a fonte (no Edge do Windows costuma virar emoji). A engrenagem passou a ser desenhada em CSS, como as setas, nítida em qualquer fonte. O fechar da janela (×) e os botões de dentro das Configurações (que estavam com 34 px e o × sem borda) ficam no mesmo padrão de 30 px, borda e canto 4 px.
- **Banco de frases** (fora do repositório): 81 linhas restauradas do original de antes da conversão (29 `@@EXAME_FULL` e 52 títulos de template, inclusive o exemplo do cabeçalho). 1 título que no original já estava em “Inicial maiúscula” foi posto em maiúsculas e listado no relatório: linha 10, o exemplo “Título do segundo template” → “TÍTULO DO SEGUNDO TEMPLATE”. O resto do banco permanece em Inicial maiúscula; `@@EXAME` (nome curto) não muda. O app mostra o título como está no banco; colar um laudo antigo continua reconhecendo os campos (`test/t27u_test.py`).
- **Testes**: `test/t27u_test.py` novo; `test/visual_test.py` confere a engrenagem desenhada e os botões da janela.
- **Suíte**: 38/38 arquivos, 1990 casos (Chromium automatizado, bancos embutidos); colocação do banco real idêntica à do banco anterior (`placement_test.py`, 422 frases).

## [etapa-t26u] t26u: hipótese não some ao reescrever a frase, pesquisa mostra as frases, visual unificado e banco em "Inicial maiúscula" — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Pedido em 11 itens (hipótese sumindo, frase da pesquisa escondida, cantos, rodapé assimétrico, setas, configurações, banco em maiúsculas, negrito dos cartões, botão Limpar da calculadora, botões de alinhamento, "tá tudo feio").

- **Hipótese que sumia** (`js/ui-placement.js`, `js/ui-layout.js`): ao selecionar o parágrafo de uma frase e apagar para reescrever, a linha ficava vazia por um instante e a limpeza automática (roda a cada alteração) achava que a frase tinha saído do laudo, apagando a linha da hipótese e o título "Hipótese/Impressão diagnóstica"; ao digitar o texto novo ela não voltava. Agora a linha da frase em que está o cursor continua valendo como frase; a hipótese só sai quando a linha vazia é deixada (clique/teclas fora dela) ou a frase é desfeita.
- **Pesquisa de frases** (`js/ui-nav.js`, `js/ui-layout.js`): com texto na pesquisa, todos os grupos com resultado ficam abertos (o "3 frases" aparece com as 3 à vista). O clique fora (ZEN-9b) só recolhe quando a pesquisa está vazia; limpar a pesquisa (× ou apagar tudo) recolhe os grupos.
- **Cantos**: um valor só, 4 px (antes 2 px), em botões, cartões, calculadoras, painéis e campos.
- **Botões** (`css/app.css`): um padrão só para todos — 30 px de altura, letra 13 px sem negrito, borda de 1 px, canto de 4 px, mesmas cores de passar o mouse/pressionar (Gerar escuro e a confirmação de apagar continuam com cor própria). Botões de ícone (setas do "Buscar no laudo", configurações, recolher calculadoras, barra do editor) são quadrados de 30×30 com borda. "Limpar" das calculadoras igual aos demais.
- **Rodapé do painel das frases/modelos**: três botões de mesma largura numa linha, cada um com ícone (+ Nova frase, ↓ Importar, ✎ Editar; + Novo modelo, ✎ Editar, ❐ Clonar); em painel muito estreito os ícones saem para caber.
- **Setas** anterior/próximo e **botões de alinhamento**: ícones desenhados em CSS (chevron e linhas), do mesmo tamanho e centrados, no lugar de caracteres ▲▼/≡ que variavam com a fonte.
- **Negrito**: nenhum cartão em negrito (frases, modelos, (padrão), cabeçalhos de grupo e cartões das calculadoras); o (padrão) mantém a barra à esquerda.
- **Banco de frases** (fora do repositório; só pendrive, Drive e repositório privado): 303 linhas com palavras em MAIÚSCULAS passaram a "Inicial maiúscula", preservando siglas (BI-RADS, TI-RADS, ACR, CCN, OBST., ...), nomes próprios (Doppler, Tessler) e a assinatura. O app não depende de maiúsculas (diretivas, reconhecimento ao colar, linhas críticas e calculadoras comparam sem caixa); colocação de todas as frases do banco real idêntica antes/depois e laudo antigo em MAIÚSCULAS colado é reconhecido igual (`test/t26u_test.py`).
- **Testes**: `test/t26u_test.py` novo (hipótese ao reescrever, pesquisa com grupos abertos, banco antigo × novo); `test/visual_test.py` atualizado (4 px, sem negrito, padrão único de botões, rodapé simétrico, setas/alinhamento); `test/c9_test.py` aceita os ícones do rodapé.
- **Suíte**: 37/37 arquivos, 1982 casos (Chromium automatizado, bancos embutidos); colocação do banco real (`placement_test.py`) idêntica com o banco antigo e o novo.

## [etapa-zen11] ZEN-11: revisão completa do projeto, limpeza e README com todos os arquivos

Pedido: escanear todas as pastas e arquivos (repositório e pasta do app no pendrive), corrigir erros, limpar o que não serve, pôr o nome e o propósito de cada arquivo num lugar só e sincronizar as três cópias.

- **Revisão do repositório** (76 arquivos): todas as referências do `index.html` existem (1 CSS, 23 JS) e todo JS de `js/` é carregado; nenhum arquivo do repositório é inútil, então nenhum foi apagado do GitHub nem do Drive.
- **Código morto removido**: o texto cru por extenso dentro de cada cartão de frase (`<div class="raw">`, sem uso desde a ZEN-9b: o texto inteiro vem do balão) e as regras CSS que só serviam a ele e à prévia de 2 linhas (`css/app.css`, `js/ui-nav.js`); funções nunca chamadas `joinList` (`js/ui-fields.js`), `selectionPlain` (`js/ui-import.js`) e `secFirstWords` (`js/ui-nav.js`).
- **Documentos**: `README.md` reescrito com todos os arquivos e pastas (também os que só existem no pendrive) e para que serve cada um, em português simples; `LEIA-ME-frases.txt`: a dica "salvar do Word como texto" estava solta no fim de "Seções repetidas" e foi para "Dicas"; descrição do `test/c6g_test.py` estava copiada da `c6e` e foi corrigida; `docs/ESTADO-DO-PROJETO.md`: "Próximos passos" atualizado (colar já tolera diferenças desde a ZEN-10; a linha de IG pelo PFE já existe no banco; o que falta testar no Edge).
- **Pendrive** (pasta do app): as pastas antigas `anterior-C7a` e `anterior-C9d` e 4 arquivos temporários vazios do navegador (`dados.json*.crswap`, de 20/11) saem da pasta do app e vão para `Trampo\Ultra-formulario (backups)\anterior-limpeza_<data>` (copiados e conferidos antes de sair). Banco, templates, `dados.json`, `configuracoes.json`, `rascunhos\` e `backups\` não são tocados.
- **Tamanho**: o que o navegador carrega (`index.html` + `css/` + `js/`) tem 0,54 MB; a pasta inteira com `test/`, `CHANGELOG.md` e documentos tem 1,16 MB.

## [etapa-zen10c] ZEN-10c: editar livremente depois de colar (Backspace/Delete nas marcas da calculadora) e clique triplo na linha inteira — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Queixa (laudo obstétrico colado no modelo de 2º/3º trimestre): Backspace em "e 2 dias " na linha da Hipótese não fazia nada; o clique triplo não selecionava a frase inteira.

- **Causa** (reproduzida no Chromium com clique e teclas reais): as marcas escritas pela calculadora ou trazidas pela colagem (" e 2 dias", " (p50)", " (abaixo do p5)") eram trechos `contenteditable=false`. O clique em cima delas punha o cursor dentro de um trecho não editável, onde Backspace/Delete não fazem nada; e o clique triplo do navegador para na borda desse trecho (selecionava só "Biometria ... 36 semanas" ou só " e 2 dias").
- **Correção** (`js/calc-bio.js`, `js/calc-dop.js`, `js/ui-import.js`): as marcas viram texto comum, editável letra a letra (Backspace, Delete, digitar). A calculadora guarda o que escreveu (`data-cv`); se o médico edita a marca, ela fica como ele escreveu; se apaga a marca inteira, ela não volta enquanto o valor do campo for o mesmo (volta com o novo cálculo quando a medida muda). Marcas não editáveis de rascunhos antigos viram texto editável ao abrir.
- **Clique triplo** (`js/ui-layout.js`): seleciona sempre a linha inteira, como num editor comum, também em linhas com uma escolha ainda não feita (que continua um bloco não editável).
- **Assinatura** (3 linhas: nome, CRM, RQE): entra como texto comum, sem campos, e não muda o reconhecimento das outras linhas (o mesmo número de linhas com campos com e sem ela). Nenhuma mudança necessária.
- Sem mudança nas fórmulas, no banco ou nos modelos.
- **Teste**: `test/colar3_test.py` (22 casos, banco genérico e assinatura fictícia; clique, clique triplo, Backspace e Delete reais).
- **Suíte**: 36/36 arquivos, 1952 casos com os bancos embutidos (`c6f` oscila numa rodada completa e passa 27/27 sozinho, como em `main`).

## [etapa-zen9b] ZEN-9b: cartões de frase em 2 linhas, texto inteiro só ao apontar o mouse, cantos de 2 px, clique fora recolhe — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Pedido: cartão de frase recolhido com no máximo duas linhas; selecionado não abre por extenso (texto só ao apontar o mouse); bordas minimamente arredondadas e cartões usando a largura do painel, sem recuo excessivo (botões, calculadoras e painéis idem); clicar fora do campo de pesquisa de frases recolhe tudo.

- **Duas linhas** (`css/app.css`): título + 1 linha de prévia (antes título + 2 linhas). O cartão selecionado continua com as mesmas 2 linhas e a mesma altura (o texto cru por extenso não aparece mais dentro dele).
- **Texto inteiro só no hover** (`js/ui-layout.js`): o balão que já existia ao apontar o mouse (`#phTip`) agora aparece também no cartão selecionado. Nenhum texto explicativo novo.
- **Cantos e recuo** (`css/app.css`): todos os cantos arredondados passam a 2 px (cartões, cabeçalhos de grupo, botões, calculadoras, BI-RADS/TI-RADS, janela de diálogo, contadores); só o ponto redondo de status (50%) fica. Recuo menor: lista 4 px, corpo do grupo 4 px à esquerda (antes 16), cartão 6 px (antes 12 à esquerda e 30 à direita; os 30 px só aparecem no hover/selecionado, onde fica a seta de inserir). A barra do "(padrão)" continua igual e o texto começa no mesmo ponto em todos os cartões.
- **Clique fora recolhe** (`js/ui-layout.js`, `js/ui-nav.js`): na lista de frases, um clique fora do campo de pesquisa e fora dos cartões/cabeçalhos (no laudo, nas calculadoras, no espaço vazio da lista) recolhe todos os grupos abertos; com pesquisa digitada também recolhe (digitar de novo volta a abrir os grupos encontrados). Clicar num cabeçalho ou cartão continua funcionando normalmente.
- **Teste**: `test/visual_test.py` 41 → 55 casos (2 linhas; selecionado não abre; hover mostra o texto inteiro, também no selecionado; cantos de 2 px em toda a folha de estilos; recuo; clique fora recolhe com e sem pesquisa; cabeçalho e cartão não recolhem).
- **Suíte**: 35/35 arquivos passam com os bancos embutidos. Com `UF_BANCO` (banco real do pendrive), 14 casos `[banco real]` de `c6o`, `c6p` e `c7a` falham igualmente em `main` antes desta mudança (o banco real mudou depois que esses casos foram escritos; nada a ver com esta rodada).

## [etapa-zen10b] ZEN-10b: revisão de críticas vazia e marca crítica passando para o laudo colado — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Queixa (Edge, modelo "Obstétrica de 2º ou 3º Trimestre gemelar" com o laudo gemelar colado): ao clicar em Gerar abriu "Linhas críticas — revisão obrigatória" com a caixa vazia (só Confirmar / Editar / Remover) e o rodapé mostrava "1 crítica"; a linha que começa com lista ("Normoidramnia:") aparecia com espaço no início.

- **Causa da caixa vazia** (`js/ui-fields.js`). Apagar o texto de uma linha crítica (selecionar a linha e Delete, ou Shift+Home e Delete) deixa a linha vazia com a marca `crit`; o contador e a revisão a tratavam como pendente, sem nada para mostrar. Reproduzido: contador "1 crítica" e texto pendente vazio. Agora uma linha crítica sem texto não conta e não entra na revisão (a marca fica; se o texto voltar, volta a exigir revisão). Por que a linha ficou vazia aqui: o laudo gemelar colado não tem a linha "Idade gestacional estimada pelo peso fetal" (crítica no modelo) e ela foi apagada.
- **Marca crítica indo para a linha errada** (`js/ui-editor.js`, `insertBlock`). Colar sobre o texto de uma linha crítica (ou numa linha crítica já vazia) deixava a linha vazia com a marca e o navegador passava a marca para a primeira linha colada (o título do laudo) e aninhava as outras dentro dela; a revisão mostrava o laudo inteiro como uma linha crítica. Agora a linha vazia perde a marca antes de receber o texto colado. Colar no fim de uma linha crítica com texto continua como antes (a crítica segue marcada, as coladas não).
- **Espaço no início** (`js/ui-import.js`). Espaços/tabulação sozinhos na frente de uma linha reconhecida são tirados (uma linha que começa com campo, como "Normoidramnia:", não ganha espaço); marcador com recuo (•, -) continua como colado. Observação: o campo em si tem 3 px de margem interna no CSS (a linha parece começar com um espaço mesmo sem espaço no texto); não alterado.
- **Reconhecimento do gemelar colado**: no Chromium automatizado, com o modelo gemelar do banco do usuário, as 18 linhas com campos (22 campos: FETO A/B, biometria A/B com • sem recuo, placenta, líquido, MBV, composta) já eram reconhecidas antes desta correção (ZEN-10), com os valores de cada feto e texto idêntico, também com •+NBSP, tabulação, CRLF, linhas em branco, "±" e "(pNN)". Mudar o DBP de um feto só recalcula o PFE desse feto. Não reconhecidos de propósito: "grau I" (o banco tem campo numérico; "I" fica como texto) e a linha "Biometria fetal composta equivalente a N semanas" sem "do feto A/B" (a calculadora de IG pela composta não sabe de qual feto é; fica desmarcada).
- **Teste**: `test/colar2_test.py` (17 casos com banco genérico embutido; com `UF_BANCO`, mais 3 com o modelo gemelar do banco real montado na hora). `test/colar_test.py`: o recuo só de tabulação em linha reconhecida agora sai (antes ficava).

## [etapa-zen10] ZEN-10: colar um laudo reconhece quase todas as linhas do modelo — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Queixa: um laudo completo colado no modelo "Obstétrica de 2º ou 3º Trimestre (padrão)" quase não era reconhecido (só 3 das 13 linhas com campos). Causas encontradas (nada específico desse texto):

- **Marcas da calculadora no texto colado** (`js/ui-import.js`). O laudo copiado do app traz " (p8)", " (<p3)", " e 2 dias", " (abaixo do p5)", que não existem na frase do banco; a expressão da linha falhava por causa deles. Agora essas marcas são tiradas só para comparar e voltam como as mesmas marcas não editáveis da calculadora (`data-paste`, valor de origem em `data-pv`), só quando vêm logo depois do valor e da unidade; em qualquer outro lugar ("V.R.: 90-130 mm (p50)") continuam texto comum.
- **Sinais diferentes**: "±" x "+-" x "+/-", hífen x travessão x sinal de menos, "º" x "°", aspas retas x curvas passam a valer o mesmo.
- **Fim da linha**: ponto, dois-pontos, ponto e vírgula e espaços no fim ("Normoidramnia: ") são opcionais; os espaços do fim colados ficam no laudo.
- **Recuo e marcadores**: qualquer recuo (espaços, tabulação) e marcadores "-", "–", "—", "•", "·", "▪", "●" na frente; o recuo/marcador colado é mantido como veio.
- **Linhas só de lista** (ex.: `?[Normoidramnia:|Polidramnia:|...]`) eram ignoradas por ter pouco texto fixo; agora entram quando todas as opções têm 5 letras ou mais.
- **Quebras de linha diferentes do banco**: 2–3 linhas coladas seguidas que juntas formam uma frase do banco são reconhecidas (cada quebra é mantida onde estava); uma frase do banco no meio de uma linha mais longa também (o texto antes e depois fica como está).
- **Linha crítica** (`*****`) é reconhecida sem as marcas da calculadora e quando a linha foi dividida.
- **Escolha de lista**: se o texto colado difere da opção só no fim (ponto, dois-pontos), o campo mostra o texto como foi colado (antes mostrava o da opção, com o ponto do banco); diferença só de maiúsculas continua usando a opção do banco (C6p).
- **Calculadoras** (`js/calc-bio.js`, `js/calc-dop.js`; só lógica não clínica, fórmulas intactas): " (pNN)", " e N dias" e " (abaixo do p5)" colados são mantidos enquanto o campo ainda tem o valor colado; se o valor mudar, a calculadora assume como antes. Valores colados já eram mantidos como edição manual (peso fetal só é recalculado se uma medida muda). A atualização do sufixo passou a informar se mudou algo, para não repetir o evento.
- **Resultado**: no modelo obstétrico 2º/3º tri, 3 de 13 linhas com campos antes; 13 de 13 agora (mais a linha crítica marcada) e o texto idêntico. Nos 39 modelos com campos do banco do usuário (275 campos), a mesma varredura (linhas montadas do próprio modelo) reconheceu 94,5% antes e 98,5% depois nas linhas exatas; com recuo e "- ": 94,5% → 98,5%; espaço no fim e sem ponto: 10,5% → 98,5%; ± / traço trocados: 81,5% → 98,5%; linhas divididas: 28,4% → 94,9%; linhas juntas: 80,7% → 93,8%; marcas da calculadora: 62,2% → 98,5%. Não reconhecidas: títulos de uma letra ("EMBRIÃO A/B") de propósito (pouco texto para ter certeza); linha crítica colada junta com a frase seguinte.
- **Testes**: `test/colar_test.py` (54 casos com banco genérico embutido; com `UF_BANCO` apontando para o banco fora do repo, mais 15 casos que montam as linhas de todos os modelos). Nada do banco ou do laudo de exemplo no repositório.

## [etapa-zen9] ZEN-9: hierarquia visual da lista da esquerda (Exames / Modelos / Frases) — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**

Queixa do usuário (Edge): tamanhos de fonte maiores em submenus, cartões de alturas diferentes (quebras de linha), cor fraca antes de cartão forte seguido de cartão sem cor. Só CSS e uma classe de foco (`js/ui-layout.js`); nenhum texto novo na tela, nenhum texto clínico, banco, template, calculadora ou fórmula alterado.

- **Escala tipográfica única**: 14 px cabeçalho de grupo (e cabeçalhos das calculadoras, só o tamanho) > 13 px título de cartão (exames, modelos, frases) > 12 px prévia e linha de apoio > 11 px contagem e rótulos. Antes, o título dos cartões "(padrão)" tinha 15 px (maior que o cabeçalho do grupo, 13 px) e o título dos modelos 14/15 px.
- **Todos os cartões da lista com a mesma altura**: prévia sempre com 2 linhas de altura fixa (reticências; IE11 só corta), título numa linha com reticências, mesmo espaçamento. Antes, "(padrão)" tinha mais espaço interno, margem de 8/16 px e prévia de 1 ou 2 linhas conforme o texto. Cartões de Modelos e Exames também com altura fixa (mesmo com nome comprido). O cartão selecionado continua abrindo o texto completo da frase (estado aberto, não é cartão diferente).
- **Uma lógica de cor**: cartão comum = fundo do painel + borda fina; cartão (padrão) = o mesmo + barra de destaque de 4 px à esquerda + título em negrito (sem sombra, margem ou fonte diferentes; o texto começa no mesmo ponto nos dois). Igual nas frases, nas Hipóteses e nos Modelos. Prévia em cinza (cor de apoio), título em cor normal.
- **Estados sem conflito**: passar o mouse = só fundo cinza claro (a borda não muda); selecionado = borda e fundo de destaque; modelo carregado = barra escura à esquerda (antes uma sombra interna que se somava à barra do padrão); grupo aberto = fundo cinza claro e seta; foco = anel só quando se navega pelo teclado (classe `usekbd` no `body`, tirada no clique do mouse), então o cabeçalho de grupo clicado não fica mais "encaixotado".
- **Teste antigo ajustado**: `test/c6o_test.py` caso 2 pedia espaço maior em volta do cartão "(padrão)"; agora pede só a barra maior e a mesma margem (pedido do usuário no ZEN-9). Suíte: 33 arquivos, 1845 casos, todos passando.
- **Teste**: `test/visual_test.py` (41 casos: alturas iguais em painel estreito e largo, na busca e no tema escuro, escala, estilos, estados, Modelos, Exames, calculadoras); 30 deles falham no CSS anterior.
- **Duplicação de linhas no laudo (investigação, sem correção)**: não é regressão do PR #16. Inserir duas vezes a mesma frase (ou duas frases do mesmo grupo) acrescenta a segunda abaixo da primeira em vez de trocar, por desenho do `@@SUBSTITUI` (só a linha ainda igual ao modelo é substituída; as seguintes empilham). Comportamento idêntico antes do PR #16. Pergunta para o usuário em ESTADO.

## [etapa-lote1] Lote de correções: Doppler gemelar, histórico da calculadora, número da opção, críticas ao colar, laudo colado preservado, Doppler montado no app — testado só em Chromium automatizado, **ainda não testado pelo usuário no Edge**
- **Doppler gemelar não calculava** (`js/calc-dop.js`). Causa: o laudo era lido como um feto só; com dois IP umbilicais e dois IP de cerebral média o cálculo ficava "ambíguo" e nada era preenchido. Agora cada linha `FETO 1:` / `FETO 2:` (ou `Feto A:`) abre um bloco, e cada bloco calcula a sua relação AU/ACM (e RCP/p5, se o modelo tiver a linha) com os IP do próprio feto. Mesmas fórmulas, mesma tabela de Ebbing 2007 e mesmo arredondamento; nada foi acrescentado. Sem cabeçalho de feto, o comportamento é o mesmo de antes.
- **Calculadora sem histórico** (`js/calc.js`, `css/app.css`). Causa: não existia histórico na calculadora livre (o `ui-history.js` é só o histórico das buscas). Agora, abaixo do teclado, aparecem as últimas 10 contas inteiras com o resultado ("2 + 3 × 4 = 20"), a mais nova primeiro; clicar numa conta volta o resultado ao visor para continuar. Fica só nesta aba (nada é gravado). Esc limpa o visor e mantém o histórico; o "Limpar" do painel apaga tudo. Sem texto explicativo na tela.
- **Número da opção nas listas** (`js/ui-history.js`, `js/ui-layout.js`). Causa: só os números da linha de cima do teclado eram lidos (o teclado numérico, keyCode 96–105, era ignorado; numa escolha já feita ele até fechava a lista e escrevia o número no texto), e com o campo de escolha destacado mas a lista fechada o número apagava o campo ("dorso 3"). Agora 1–9 do teclado de cima e do numérico escolhem a opção com a lista aberta, numa escolha reaberta e no campo destacado; número maior que a quantidade de opções não faz nada. Os números "1." "2." que a lista já mostrava continuam iguais; nada novo na tela.
- **Linhas críticas não reconhecidas ao colar** (`js/ui-import.js`, `js/ui-fields.js`). Causa: o reconhecimento do laudo colado só olhava linhas com campos e nunca marcava as linhas críticas (`***`) do banco; além disso, o navegador copiava a marca da linha onde se colava para todas as linhas novas, então texto comum colado sobre linhas críticas ficava "crítico". Agora cada linha colada é comparada às linhas críticas do banco sem diferenciar espaços (inclusive NBSP e tabulação), espaços no fim, acentos, maiúsculas, marcador "-"/"•" e campos (número, `___`, `*` ou opção no lugar); se o texto for exatamente uma linha comum (não crítica) do banco, não marca. Linhas novas criadas por Enter ou por colar/digitar várias linhas só ficam críticas se o texto da linha crítica sobreviveu nelas.
- **Laudo colado perdia a formatação** (`js/ui-editor.js`, `js/ui-import.js`, `js/calc-bio.js`, `js/calc-dop.js`, `js/calc-vol.js`). Causas: (1) colar no laudo vazio (ou depois de Ctrl+A) deixava uma linha em branco antes do título, porque o texto entrava numa linha nova abaixo da linha vazia; (2) as calculadoras reescreviam os valores colados (PFE, IG "37 semanas" virava "35 semanas e 6 dias", relação), mudando o texto colado. Agora o texto entra na própria linha vazia (sem linha em branco no início) e um valor colado num campo calculado é tratado como digitado à mão: fica como veio até alguma medida mudar. Linha em branco depois de "RELATÓRIO ECOGRÁFICO", os 4 espaços antes de "•", NBSP/CRLF e o espaço em "37 semanas" ficam preservados (verificado com o modelo 2º/3º trimestre). O caso "37semanas" não foi reproduzido em Chromium com nenhuma variação de colagem; a reescrita do campo pela calculadora (que mexia nesse trecho) foi corrigida.
- **Doppler montado no app** (`js/ui-placement.js` e as correções acima). Erros encontrados ao montar o laudo de Doppler com o banco real: (a) frase com `@@SUBSTITUI = Artéria Umbilical` / `Artéria Cerebral Média` (ex.: "Umbilical alta") com IP/IR já preenchidos não substituía a linha: entrava embaixo do IR, deixando as duas descrições; (b) a mesma frase antes de preencher os IP apagava as linhas de IP e IR junto (sumiam campos); (c) frases "Hipótese ..." da mesma seção (ex.: "Hipótese Cerebral Média baixa") seguiam a instrução da seção e entravam no meio dos achados (embaixo do IR, ou no lugar da linha "Artéria Cerebral Média: ...") em vez de ir para a Hipótese; (d) texto colado sobre as linhas críticas da hipótese virava crítico; (e) "- Ducto venoso com onda A positiva." colado não era reconhecido como crítico; (f) linha em branco extra no início ao colar o laudo inteiro. Agora as linhas "- ...: valor" do modelo (IP/IR) não fazem parte do trecho substituído; frase cujo título começa com "Hipótese" ignora a instrução da SEÇÃO (a da própria frase continua valendo) e entra no fim do bloco "Hipótese/impressão diagnóstica"; os outros itens estão acima. A relação 0,96 / 0,92 = 1,04 já saía certa e continua (com "centralização" e relação > 1 coerentes).
- Nenhuma fórmula, valor de referência ou texto clínico mudou. `js/calc-birads.js` não foi tocado. Nas calculadoras (`calc-dop.js`, `calc-bio.js`, `calc-vol.js`) mudou só lógica não clínica: blocos por feto e "valor colado = manual".
- Novo `test/lote_test.py` (banco genérico embutido): 52/52. Suíte completa: 31/31 arquivos antigos (1752 casos, sem regressão) + `lote_test.py` 52/52 = 32 arquivos, 1804 casos.

## [etapa-C7a-fix] Nódulo BI-RADS ganha a linha em branco entre parágrafos quando o laudo usa essa convenção — testado só em Chromium automatizado
- Causa: na inserção de um achado "depois do último", a linha em branco só era criada se o nódulo anterior já tivesse uma linha vazia imediatamente ao lado. No modelo típico o nódulo fica entre duas frases (parênquima e hipótese), e as linhas em branco do laudo estão em outro lugar (p.ex. em volta da legenda), então o nódulo seguinte entrava colado no anterior.
- Agora o app detecta se o laudo (ou o modelo carregado) separa parágrafos com linha em branco. O achado novo recebe uma linha vazia antes e, se precisar, depois; as duas são marcadas e saem com o achado se ele for apagado, sem deixar linha em branco sobrando. Laudo vazio ou modelo de uma linha por frase continua sem linha em branco.
- A correção é só de formatação (separação de parágrafos) em `js/ui-layout.js` e `js/ui-fields.js`. Em `js/calc-birads.js` mudou apenas a limpeza dessas linhas marcadas (`tidySep`); nenhuma fórmula, texto clínico ou valor de referência foi alterado.
- `test/c7a_test.py` passa 17/17. O caso "uma linha por frase" usa uma cópia densa do banco de exemplo (sem linhas em branco), como o próprio teste já descrevia. Suíte completa: 31/31 arquivos.

## [etapa-R1] `js/ui.js` dividido em arquivos menores por função — refatoração pura, sem mudança de comportamento nem de tela; testado só em Chromium automatizado
- O antigo `js/ui.js` (~232 KB, 3.783 linhas) virou 14 arquivos, na mesma ordem do código original:
  `ui.js` (início e a "costura" das partes), `ui-base.js` (utilitários, estado, configurações, modal, banco/modelos, frases),
  `ui-editor.js` (banco em HTML no laudo, texto, cursor, inserção), `ui-fields.js` (campos, linhas críticas, contadores,
  abas/rascunho, lista de opções), `ui-output.js` (copiar/gerar, busca no laudo), `ui-nav.js` (coluna da esquerda),
  `ui-placement.js` (`@@SUBSTITUI`/`@@ABAIXO_DE` e HIPÓTESE DIAGNÓSTICA), `ui-actions.js` (ações de modelo e frase),
  `ui-settings.js` (configurações), `ui-bank-editor.js` (editor do banco), `ui-layout.js` (colunas, painel da direita, atalhos),
  `ui-import.js` (laudo colado/importado), `ui-history.js` (histórico de buscas), `ui-sessions.js` (título da aba e sessões).
- Continua ES5 estrito, sem dependências e sem módulos: `index.html` carrega os arquivos com `<script>` comuns logo depois de
  `ui.js`; funciona com duplo clique no `index.html` (file://). Cada `ui-*.js` registra uma parte com `UFUI.part(...)`;
  o `UFMain` (mesmo nome, chamado do mesmo jeito por `UFolder.boot`) 1) declara as funções de todas as partes,
  2) liga os nomes que cada parte usa das outras, 3) roda o código de nível superior na ordem original. As poucas variáveis
  que mais de um arquivo altera ficam em `UI.<nome>`.
- Conferido por máquina: depois de desfazer a costura, a árvore sintática (AST) de cada arquivo é idêntica à do `ui.js`
  original; nenhum nome global novo além de `UFUI`. `calc*.js`, `parser.js`, `store.js`, `folder.js`, CSS, banco,
  templates e `sincronizar-banco*` não mudaram.
- Suíte completa (`python test/run_all.py`) antes e depois com o mesmo resultado: 30 de 31 arquivos, 1746 de 1752 casos;
  só `c7a_test.py` falha, 11/17, nas mesmas verificações (defeito conhecido da C7a, não desta mudança). C11/C11b também
  rodados em 1024x600 e 1366x768. App (js+html+css) ~507 KB.

## [testes] Um comando roda todos os testes — testado só em Chromium automatizado, NÃO testado pelo usuário
- `python test/run_all.py` (ou `python run_tests.py`, ou `run_tests.bat` no Windows) roda todos os `test/*_test.py` em sequência e imprime um resumo: passou/falhou por arquivo, totais e tempo. `test/parser-test.html` continua manual.
- Sem caminhos fixos de máquina (`/usr/bin/google-chrome`, `/workspace/...`): o navegador é o Chromium do Playwright, ou Chrome/Chromium/Edge achado no sistema, ou `--browser` / `UF_BROWSER`. A raiz do repositório é relativa ao script.
- Viewport opcional: `--viewport 1024x600` ou `UF_VP`. Sem isso, cada teste mantém o tamanho que já usava. Em viewport estreito, os cliques rolam o campo para a área visível; a busca no laudo (C6e) deixa de exigir 200 px; `c6h_test.py` fecha o popup antes do Ctrl+Z e clica fora com coordenada relativa à janela; `d3c_test.py` não clica a 1 px da borda do campo.
- Testes que dependem de nome de modelo usam o formato atual `X (padrão)`, com banco de exemplo embutido. O banco clínico do usuário só entra se `UF_BANCO` apontar para um arquivo fora do repositório (nada do conteúdo é publicado).
- Ajustes só nos testes: `placement_test.py` (navegador e `--diretivas` por padrão no runner); `c10_test.py` (banco de exemplo no lugar de um caminho /workspace); `c6n_test.py` (nomes com `(padrão)`); `c6o_test.py` / `c6p_test.py` (Doppler de exemplo com 4 campos; prefixo `***` não conta como campo; item 4 da pasta mais paciente). O app (`js/*.js`) não mudou.

## [etapa-S1] Sincronização do banco entre pendrive, Google Drive e GitHub privado — testado no PC do Renato (arquivos de teste e uma execução real com o banco); NÃO usado ainda por ele no dia a dia
- Novos arquivos na pasta do app: `sincronizar-banco.bat`, `sincronizar-banco (so conferir).bat`, `sincronizar-banco.ps1` e `sincronizar-banco-config.ini`. O app (HTML/JS) não mudou.
- Compara `banco-de-frases.txt` e `templates intermediários.txt` nos 3 lugares por data de modificação e SHA256, copia o mais novo para os outros e confere a cópia. Antes de substituir, backup em `Trampo\Ultra-formulario (backups)\banco\AAAA-MM-DD_HH-MM-SS` (guarda os 20 mais recentes).
- Não copia em caso de datas iguais com conteúdos diferentes, nem se o mais novo estiver vazio ou com menos da metade do tamanho do maior. Lugar ausente (sem pendrive, Drive, Git ou internet) é pulado, com aviso.
- O banco fica em repositório **privado separado** (`ultra-formulario-banco`); este repositório público continua sem banco. O script não altera texto, só copia arquivos inteiros, e não mexe em rascunhos, backups do app, `dados.json` nem `configuracoes.json`.

## [etapa-C11b] Apagar uma linha crítica leva a marca junto; a marca não passa para a linha vizinha — testado só em Chromium automatizado; ainda NÃO testado pelo usuário no Edge
- Causa: a marca de linha crítica (sublinhado vermelho ondulado, contada em "N críticas") fica na linha do laudo. Ao apagar um trecho que vai de uma linha até a seguinte, o navegador mantém a primeira linha e puxa para dentro dela o resto da última. Assim a marca passava para a frase de baixo, que nunca foi crítica. No caso inverso, o texto de uma linha crítica puxado para uma linha comum perdia a marca.
- Agora, depois de cada edição que junta linhas, a linha que sobrou só fica crítica se ainda tem texto da linha crítica (o começo dela, ou o fim). Apagar a linha crítica inteira apaga a marca. A linha de baixo continua comum. Uma linha comum apagada acima de uma crítica não tira nem move a marca. O contador "N críticas" acompanha.
- Vale para Backspace do fim, Delete do início, seleção + Backspace/Delete, Shift+seta + Backspace e seleção + digitar. Ctrl+Z traz a linha de volta já com a marca.
- Editar dentro da linha crítica (preencher campo, apagar parte) continua crítica como antes. Sessões não mudaram.
- Testes: `test/c11b_test.py` (1024×600 e 1366×768).

## [etapa-C11] Backspace numa frase escolhida apaga uma letra, não a frase inteira — testado só em Chromium automatizado; ainda NÃO testado pelo usuário no Edge
- Causa: a escolha já feita (opção de um "escolher ▾", que pode ser uma palavra, um trecho ou a linha inteira) ficava no laudo como um bloco não editável (`contenteditable="false"`). Backspace logo depois dela, ou Delete logo antes, apagava o bloco todo. Também não dava para pôr o cursor no meio dela.
- Agora a escolha feita é texto editável. Backspace e Delete apagam um caractere, Ctrl+Backspace e Ctrl+Delete uma palavra, e selecionar um trecho e digitar troca só o trecho. Enter no meio da frase quebra a linha. Ctrl+Z desfaz.
- Clicar na escolha continua abrindo a lista (setas, Enter ou número trocam a opção). Backspace, Delete, Espaço ou uma letra fecham a lista e editam o texto no ponto do clique.
- Depois de editada à mão, a frase vira texto comum (sai o sublinhado pontilhado e a lista). O texto não é alterado pelo app.
- O "escolher" ainda não preenchido e os campos "___" funcionam como antes. Escolhas gravadas como bloco em rascunhos antigos ou pelas calculadoras também passam a apagar uma letra por vez (os arquivos das calculadoras não foram mexidos).
- Sessões não mudaram.
- Testes: `test/c11_test.py` (1024×600 e 1366×768).

## [etapa-C10c] Abrir sessão nunca fica em silêncio; se o navegador bloquear, um botão por modelo — testado só em Chromium automatizado; ainda NÃO testado pelo usuário no Edge
- Clicar numa sessão sempre mostra um resultado: abre as abas, ou um aviso claro. Se a sessão só tem o modelo que já está nesta aba, o aviso diz isso. Se nenhum modelo existe no banco, o aviso diz isso. Nada acontece em silêncio.
- A primeira aba nova abre ainda no clique (o menu só fecha depois). Se o navegador bloquear as outras, aparece um diálogo com um botão grande por modelo ("Abrir …"); cada clique abre uma aba. O texto pede para permitir pop-ups para este arquivo.
- O mesmo modelo entra uma vez só ao abrir. Um item enfileirado cujo pop-up foi bloqueado é retirado da fila, para uma aba nova depois não carregar o modelo errado.
- Testes: `test/c10_test.py`, `test/c6n_test.py`.

## [etapa-C10b] Salvar sessão: só as abas realmente abertas, sem nomes repetidos — testado só em Chromium automatizado; ainda NÃO testado pelo usuário no Edge
- O diálogo "Salvar sessão de abas" pergunta às abas abertas (via localStorage) e espera a resposta uns 0,65 s. Abas já fechadas, cujos rastros tinham ficado em tabStay, não entram mais na lista. Abas de fundo com o timer atrasado continuam entrando, porque o evento storage chega mesmo nelas.
- O mesmo nome de modelo aparece uma vez só, na ordem em que as abas foram abertas.
- Cada item do diálogo tem uma caixa (já marcada). Dá para desmarcar um modelo antes de salvar.
- Se o evento storage não existir (alguns file://), a lista cai no critério anterior, mas ainda sem nomes repetidos.
- Testes: `test/c10_test.py`.

## [etapa-C10] Sessões: cada aba da sessão abre o modelo certo; salvar inclui as abas de fundo — testado só em Chromium automatizado; ainda NÃO testado pelo usuário no Edge
- Abrir uma sessão abre uma aba por modelo salvo, com esse modelo carregado. Se a aba atual já tem texto, nada nela é apagado; se está vazia, ela recebe o primeiro modelo.
- O endereço da aba nova usa o href inteiro (`#ufopen=` e `#ufmodel=`), não só `location.hash` (em file:// o Edge às vezes deixa o hash vazio). Se o hash se perder no `window.open`, uma fila em localStorage ainda entrega o modelo — a aba nova não vira cópia da aba de onde se clicou (o Chromium/Edge copiam o sessionStorage no `window.open`).
- Salvar "abas abertas" inclui as abas de fundo mesmo quando o navegador atrasa o timer de 15 s nessas abas. A sessão guarda o nome e o id de cada modelo. Sessões antigas, só com o nome, continuam abrindo.
- Testes: `test/c10_test.py`, `test/c6n_test.py`.

## [etapa-C9d] Nome do modelo inteiro; "trocar" na linha do rótulo EXAME — em uso diário pelo usuário
- O botão "trocar ▾" saiu da caixa do nome e foi para a direita da linha do rótulo EXAME (rótulo à esquerda, botão pequeno à direita). A caixa do nome ocupa a largura do painel.
- O nome do modelo (ou do exame, se não houver modelo) aparece inteiro, em quantas linhas precisar. Sem corte, sem reticências e sem altura fixa. Palavra muito longa quebra. A caixa não cobre o rótulo EXAME nem as abas.
- Continua sendo o link que recarrega o modelo do zero (`#ufmodel=`, dica "Recarregar o modelo do zero"). "trocar" continua voltando à lista de exames.
- Testes: `test/c9_test.py` (nomes longos em 220 px, 300 px, 1024×600 e 1366×768).

## [etapa-C9c] Copiar, Imprimir e Gerar sobem para o cabeçalho do laudo — em uso diário pelo usuário
- Os botões Copiar, Imprimir e Gerar saíram do rodapé do laudo e foram para a primeira linha do cabeçalho, na ordem: busca no laudo (▲▼), depois Copiar, Imprimir e Gerar (Gerar continua o botão escuro), depois Sessões, Limpar e ⚙. Um traço separa Gerar de Sessões. Os ids e o que cada botão faz não mudaram.
- A pesquisa pode encolher, mas o texto "Buscar no laudo..." continua legível. Em 1024 px, se não couber tudo numa linha, Sessões, Limpar e ⚙ descem juntos para a linha de baixo, ainda dentro do painel do laudo. Nada invade o painel ao lado.
- O rodapé do laudo ficou só com as pendências (críticas e campos). Sem pendência, essa faixa some.
- Testes: `test/c9_test.py`.

## [etapa-C9b] Caixa do exame recarrega o modelo; Limpar volta ao modelo — em uso diário pelo usuário
- A caixa do nome, no cabeçalho da esquerda, mostra o modelo carregado (antes só o exame, cortado numa linha). O nome quebra em até 2 linhas e o nome inteiro fica na dica. Clicar na caixa — menos no botão "trocar ▾" — recarrega esse modelo do zero, como clicar no modelo marcado na aba Modelos. A dica diz "Recarregar o modelo do zero". "trocar ▾" continua um botão à parte e volta à lista de exames.
- Com modelo carregado, a caixa é um link `#ufmodel=`. Clique esquerdo recarrega nesta guia. Botão direito, clique do meio e Ctrl+clique abrem o mesmo modelo noutra guia.
- Sem modelo carregado, a caixa mostra o nome do exame (também em até 2 linhas) e o clique não apaga o laudo.
- O botão "Limpar" do laudo, com modelo carregado, não deixa a página em branco: pede confirmação e volta ao modelo do zero (Ctrl+Z desfaz). Cancelar não mexe no texto. Sem modelo, continua apagando o laudo, também com confirmação. O "Limpar" das calculadoras não mudou.
- Testes: `test/c9_test.py` (trecho C9b).

## [etapa-C9] Layout Opção B — cada painel com o seu cabeçalho — em uso diário pelo usuário
- Saiu a barra de cima, de ponta a ponta. Cada painel (modelos/frases, laudo, calculadoras) tem o próprio cabeçalho, no mesmo cinza. Nenhum elemento de um painel fica por cima do outro.
- Entre os painéis: uma divisória cinza de 8 px, com pegada para arrastar. Arrastar para mudar a largura continua igual.
- Painel da esquerda (abre com cerca de 300 px). Com um exame escolhido: o rótulo EXAME, o nome do exame em negrito e "trocar ▾", que volta à lista de exames (no lugar do caminho cortado "E… › T… › …"). Abaixo, as abas Modelos e Frases.
- Aba Modelos: os modelos daquele exame. O que tem "(padrão)" continua destacado. O modelo carregado fica marcado; clicar nele recarrega o laudo do zero (o que antes era o clique no nome do modelo, no caminho).
- Aba Frases: campo "Pesquisar frases..." e as seções numa lista, com uma linha fina entre elas (sem o botão em caixa). O nome da seção aparece como frase, só na tela — o que está entre parênteses fica como foi escrito, por exemplo "(CCN)". Nome comprido quebra a linha em vez de ser cortado; o nome inteiro aparece na dica ao passar o mouse. A quantidade fica pequena e cinza, à direita. Seção sem frase continua oculta.
- Os botões de ação, agora com texto, ficam numa barra no pé do painel da esquerda. Na aba Frases: "+ Nova frase", "⇩ Importar", "✎ Editar". Na aba Modelos: "+ Novo modelo", "Editar", "Clonar". Saiu o botão "Inserir →" da barra (a seta em cada frase continua; é ela que insere). Saiu o cartão "Ver frases sem carregar modelo": a aba Frases mostra as frases do exame mesmo sem modelo carregado.
- Sem exame escolhido, a lista de exames fica como estava. Clique com o botão direito, clique do meio ou Ctrl+clique no exame abre o modelo padrão noutra guia; clique esquerdo só entra no exame.
- Laudo, 1ª linha do cabeçalho: "Buscar no laudo", setas ▲▼, contagem, depois Sessões, Limpar e ⚙. 2ª linha: formatação (N I S, alinhamento, desfazer/refazer). No pé do laudo: críticas e campos à esquerda (o clique continua igual); à direita, Copiar, Imprimir e Gerar (botão escuro).
- Calculadoras: cabeçalho "Calculadoras" com Limpar. A largura inicial é cerca de 280 px.
- Esc nas abas Modelos ou Frases volta à lista de exames. As setas continuam percorrendo a lista. O link `#ufmodel=` e as sessões `#ufopen` não mudaram.
- Em 1024 px de largura os três painéis cabem sem um invadir o outro. Em tela mais estreita os botões podem quebrar a linha, mas ficam dentro do próprio painel.
- Testes: `test/c9_test.py`. Os testes que olhavam o caminho (breadcrumb) e o botão Inserir foram ajustados para o layout novo.

## [etapa-C8] Modelo em nova guia e seções sem frase ocultas — em uso diário pelo usuário
- Cartão de modelo (e o nome do modelo no caminho do painel) virou um link. Clique esquerdo continua carregando o modelo nesta guia, sem recarregar a página. Botão direito → "Abrir em nova guia", Ctrl+clique e clique do meio usam o menu/gesto nativo do navegador.
- Cartão de exame (a lista "Abdome Total", "N modelos · M frases") também é um link, para o mesmo `#ufmodel=`. O alvo é o modelo que o duplo clique já carrega: o primeiro cujo nome tem "padrão" (em geral "(padrão)"); se não houver, o primeiro da lista. Sem modelo, o cartão continua botão. Clique esquerdo, Enter e Espaço só entram no exame, como antes.
- A nova guia abre o mesmo `index.html` com o hash `#ufmodel=` + id do modelo (`b:<exame>|<template>` ou o id do modelo do usuário), codificado com `encodeURIComponent`. Funciona em `file://` (hash relativo, sem servidor) e no IE11. Ao carregar, o app aplica esse modelo numa aba nova (não reaproveita o laudo de outra aba) e tira o hash do endereço, para um recarregamento não descartar o que foi digitado. O esquema antigo das sessões (`#ufopen=<nome>&uford=<ordem>`) permanece.
- Painel de frases: seção com zero frases não aparece — seção vazia no banco e seção que ficou sem frase por causa da pesquisa. Seção que tem frases continua na lista mesmo recolhida.
- Testes: `test/c8_test.py`.

## [etapa-C7b] BI-RADS: campos na ordem da frase do banco — em uso diário pelo usuário
- Ordem visual/DOM e Enter: tipo, descritores, calcificações e campos específicos, bloco "mais" (continua recolhido), localização, distâncias, medidas e categoria/Inserir.
- Sem campos ou textos novos, mudanças nas regras clínicas ou nas frases do banco.
- `test/c7_test.py`: navegação Enter atualizada e ordem DOM visível do nódulo conferida explicitamente.


## [etapa-C7] Calculadora BI-RADS de ultrassom de mama (ACR BI-RADS v2025) — em uso diário pelo usuário
- Novo cartão "BI-RADS US (ACR v2025)" no painel (`js/calc-birads.js`), no padrão do TI-RADS: "+ adicionar nódulo" cria um cartão por achado; cartões colapsam num resumo ("Nódulo 2 – MD 10h – 12 mm – BI-RADS 3") com ponto verde (pronto) ou cinza; Enter passa ao próximo campo e, no último, insere; "Limpar" volta a um cartão vazio.
- Campos na ordem do léxico: tipo (nódulo, cisto simples, cisto complicado, microcistos agrupados, linfonodo intramamário, lesão não nodular, abscesso, achado benigno conhecido), mama, quadrante, horário, distância da papila, distância da pele, L × AP × T, forma, orientação, margem, padrão ecogênico, características acústicas posteriores, calcificações. Bloco "mais" (recolhido): características associadas, vascularização, elastografia e componente de tecido glandular.
- Sem pontuação. Sugestão de categoria só onde o manual tem regra escrita (cisto simples com as 4 características, microcistos, cisto complicado isolado/múltiplos, nódulo sólido oval circunscrito paralelo hipoecogênico sem outra característica, múltiplos bilaterais semelhantes, linfonodo tipicamente benigno, achado benigno da categoria 2, abscesso, lesão não nodular, biópsia maligna); regra e página só no title. Nos demais casos aparece "requer julgamento". Sugestão 2, 3 ou 6 preenche a categoria até o médico escolher outra; 4 exige 4A/4B/4C (não há "4" puro).
- A frase vem do banco (frase com "BI-RADS-US *"): os marcadores recebem os valores do cartão e a categoria do achado vai no próprio "BI-RADS-US". A frase em branco do modelo é preenchida; os achados seguintes entram logo depois do último.
- Categoria final do exame pela hierarquia do manual 5 > 4 > 0 > 6 > 3 > 2 > 1 (empate: o primeiro do laudo), escrita em "Classificação: BI-RADS-US" (valor digitado à mão é respeitado); da legenda "Categoria 0 … 6" fica só a linha da categoria final (conduta única); sem categoria, a legenda volta inteira. Opção "Categoria final pelo laudo" liga/desliga.
- Laudo colado: "BI-RADS-US 4A/4B/4C" é reconhecido (também com "*" esquecido, espaço e minúscula). Campo BI-RADS com valor fora de 0, 1, 2, 3, 4A, 4B, 4C, 5, 6 fica marcado (title explica) e não entra na categoria final.
- `js/ui.js`: `UFInsertHtml` aceita a linha onde inserir; reconhecimento e checagem do campo BI-RADS. Banco real não alterado: proposta do trecho MAMAS fora do repositório, para aprovação.
- Testes: `test/c7_test.py` (120 verificações com o banco de teste; com `UF_BANCO=<cópia do banco com a proposta>` usa o banco).

## [etapa-C6p] Template intermediário com "*" no lugar do campo; colar tolera erros das assistentes — em uso diário pelo usuário
- O template intermediário (`UFTest.interText`) agora usa `*` em cada campo (número, número com vírgula e texto), em vez de `___`. Escolhas continuam "a / b / c". As marcações do banco (`*****`, `***`, `**`, `*,*`, `?[`, `@@`) não aparecem no texto.
- Ao colar: `*` ainda no lugar = campo em branco; número/texto no lugar do `*` = campo preenchido; `___` (C6o) e laudos já colados continuam reconhecidos.
- Tolerância a erros comuns: `*` deixado ao lado do valor (`*52`, `52*`, `* 52 *`), espaços a mais, vírgula ou ponto no decimal, opção escrita com MAIÚSCULAS/minúsculas diferentes. Se a linha não bate exatamente (unidade repetida ou faltando, duas opções deixadas "a / b", escolha apagada), o app tenta uma segunda leitura mais solta da mesma linha: o que estiver claro vira campo; o que tiver dúvida fica em branco / "escolher". Palavras digitadas que não são opção nem número ficam como texto (nunca são apagadas). Linha que não bate com nada continua texto simples; nada do resto do laudo é perdido.
- Sem texto novo na interface.
- Testes: `test/c6p_test.py` (55 verificações com o banco de teste; 117 com `UF_BANCO`); `test/c6o_test.py` ajustado para o `*`.

## [etapa-C6o] Templates intermediários (colar de outro sistema), cartões "(padrão)" destacados, Tab/Enter na revisão, Editar banco na pasta — em uso diário pelo usuário
- Laudo colado (C6e) também reconhece o "template intermediário" (texto puro, para outro sistema, sem `?[`, `*`, `@@`): lacuna `___` (qualquer quantidade de sublinhados) = campo vazio; escolha ainda não feita escrita como "a / b / c" (opções separadas por " / ", na ordem do banco) = lista vazia ("escolher"). Depois de preenchido no outro sistema (número no lugar do `___`, só a opção escolhida), o laudo colado volta com os campos preenchidos, como antes. O texto intermediário é gerado pelo próprio app a partir do banco (`UFTest.interText`); os 5 modelos ficam fora do repositório.
- Cartões cujo nome contém "(padrão)" (modelos e frases): borda esquerda na cor de destaque, sombra, título um pouco maior e mais espaço acima/abaixo, separando-os dos variantes. Só CSS + uma classe; nenhum texto novo.
- Revisão: com TODOS os campos preenchidos, Tab/Enter vão ao próximo campo do laudo (mesmo preenchido), com o conteúdo selecionado para sobrescrever; Shift+Tab volta. No último campo: Enter deixa o cursor depois dele e Tab sai do laudo (como antes). Com algum campo vazio, Tab/Enter continuam indo só aos vazios.
- Editar banco com a pasta de dados escolhida mas desconectada (pedindo permissão, pendrive fora, ainda lendo): antes o banco editado ficava só no navegador e, ao reconectar/abrir de novo, o da pasta (antigo) voltava por cima e a edição se perdia. Agora o banco editado (e o "Trocar arquivo") fica pendente e é gravado em `banco-de-frases.txt` (com backup do anterior) assim que a pasta volta; a leitura da pasta não o sobrescreve. Com a pasta conectada já gravava e recarregava (confirmado em teste). Sem pasta: igual.
- Testes: `test/c6o_test.py` (43 verificações com o banco de teste; com `UF_BANCO=<banco real fora do repo>` faz também os 5 modelos reais, sem imprimir conteúdo).

## [etapa-C6n] Vários volumes no laudo, "Limpar" nas calculadoras, título e sessões de abas — em uso pelo usuário, exceto as sessões de abas (testadas só em Chromium automatizado; ainda NÃO testadas no Edge)
- Volume: cada frase com "* x * x * mm" e campo de volume ("(~ * cm³)", "volume de * cm³", ou "Volume ..." na linha seguinte) é calculada separadamente, inclusive frases inseridas depois (ex.: Transvaginal padrão com útero calculado + "Teratoma 1", dois teratomas, cisto). Causa do erro: a frase só era reconhecida se TODOS os campos dela fossem numéricos; o "?[direito|esquerdo]" do "Ovário ..." impedia o cálculo. Agora vale o último trio "# x # x # mm" antes do campo de volume; outros campos da frase não atrapalham. Fórmula sem mudança (elipsoide 0,523; tireoide = soma dos lobos, sem istmo; índice esplênico). Editar uma medida recalcula aquela frase.
- Calculadoras: botão "Limpar" no cabeçalho do painel: zera IG relatada, formulário do TI-RADS e a calculadora livre; o laudo não muda.
- Abas: o título da aba do navegador mostra o nome do modelo aberto (sem modelo: título original). Renomear à mão não existe (aba do navegador).
- Sessões: botão "Sessões" na barra de cima: "Salvar abas abertas…" (guarda, com um nome, os modelos das abas abertas na ordem em que foram abertas), clicar numa sessão abre uma aba por modelo na ordem (se a aba atual estiver vazia, ela recebe o 1º; com conteúdo, nada é apagado e todas vão para abas novas), "×" exclui (com confirmação). Modelo que não existe mais no banco é pulado. Guardado em `tabSessions` (dados.json da pasta de dados).
- Limitações: o navegador pode bloquear a abertura de várias abas de uma vez (aparece um aviso rápido; é preciso permitir pop-ups para o arquivo). Uma aba aberta há menos de ~5 s pode não entrar ao salvar a sessão. A sessão identifica o modelo só pelo nome (dois modelos com o mesmo nome: vale o primeiro).
- Testes: `test/c6n_test.py` (31 verificações).

## [etapa-C6m] Painel TI-RADS sem textos de aviso visíveis — em uso diário pelo usuário
- Saiu do cartão TI-RADS a linha cinza de avisos (C6k): extensão extratireoidiana/invasão óbvia, misto, indeterminável, espongiforme, combinações incoerentes (cístico/anecoico) e o corte de tamanho para PAAF/seguimento. O painel mostra só campos, "TRx · N pts", o botão "Inserir nódulo" e a opção "Calcular pelo texto do laudo".
- Essas explicações ficam apenas no title (passar o mouse) do resultado "TRx · N pts" e dos campos travados. Travas (espongiforme, indeterminável), cálculo e texto do laudo sem mudança.
- Testes: `test/c6k_test.py` ajustado (verifica que não há texto visível; avisos no title).

## [etapa-C6l] TI-RADS: verificação exaustiva das combinações (só testes, sem mudança de código) — em uso diário pelo usuário
- Todas as 4.000 combinações do cálculo (5 composições × 5 ecogenicidades × 2 formas × 5 margens × 16 subconjuntos de focos, incluindo "nenhum") conferidas contra a tabela ACR 2017: pontuação, categoria e as 6 linhas.
- Totais atingíveis: 0 a 17, todos. Nenhum total é impossível pela soma (focos somam 0–6 sem buraco; os outros itens completam até 17). Espongiforme trava em 0; mesmo só com combinações coerentes (cístico só anecoico, anecoico só cístico) todos os 18 totais continuam possíveis (cístico/anecoico: 0–12; sólido/misto: 2–17).
- Ponto a observar: a tabela do ACR 2017 não lista o total 1 (TR1 = 0, TR2 = 2). O total 1 existe (ex.: cístico + iso/hiperecogênico, ou cístico + macrocalcificação) e o código o classifica como TR1 (comportamento mantido; decisão do Renato).
- Laudo real: 114 casos (cada composição, cada ecogenicidade do texto, forma, margem, cada subconjunto de focos, 60 aleatórios, máximo 17) e 7 pares de 2 nódulos: pontuação, categoria, 6 linhas abaixo do título, recomendação única do maior, TI-RADS na frase, sem "escolher"/TI-RADS em branco/duplicação. Nenhum bug encontrado.
- Testes: `test/c6l_all_test.py` (493 verificações).

## [etapa-C6k] TI-RADS: 6 linhas no lugar das 5 antigas, abaixo do título; recomendação única — entregue; em uso diário pelo usuário
- O título "Recomendação de acordo com o ACR:" fica; enquanto houver nódulo calculado, as 6 linhas aparecem exatamente no lugar das 5 antigas, logo abaixo do título (e não mais junto da frase do nódulo). Se nenhum nódulo ficar completo, as 5 antigas voltam no mesmo lugar (linhas editadas à mão ficam).
- Cada nódulo continua com o seu TI-RADS na própria frase ("TI-RADS ___"). A recomendação (as 6 linhas) aparece UMA só vez: a do nódulo de maior pontuação. Empate na pontuação: maior categoria (a categoria segue a pontuação, então é o mesmo critério); ainda empatado: o primeiro nódulo do laudo.
- Banco sem as 5 antigas: comportamento da C6j (linhas logo após a frase do nódulo), também com recomendação única.
- Laudo colado: formato C6k (6 linhas abaixo do título), C6j (6 linhas após o nódulo) e antigo (5 linhas) reconhecidos sem duplicar. Linhas editáveis/apagáveis (C6g) e soma de focos (C6h) mantidas.
- Espongiforme (ACR: "não adicione mais pontos para outras categorias"): no painel, ecogenicidade, forma, margem e focos ficam desativados e zerados (TR1 · 0 pts). No laudo, ao escolher "espongiforme" (pelo painel ou no próprio campo), a frase perde o trecho ", ecogenicidade, forma, margens …, focos" (fica "Observa-se nódulo espongiforme. Localizado …"), os outros campos não são exigidos e sai TI-RADS 1 / 0 pontos. Trocando a composição para outra, o trecho volta no mesmo lugar (guardado no atributo `data-esprest` da linha); voltando a espongiforme, encurta de novo.
- Regras de pontuação conferidas com o texto do ACR enviado pelo Renato: todas as pontuações coincidem. Divergência para o Renato decidir: com composição "indeterminável (calcificação)" o código também fixa a ecogenicidade em 1 ponto (nota da C6), o que o texto enviado não diz.
- Limitação: um laudo colado com a frase do espongiforme já encurtada não é reconhecido como nódulo (o reconhecimento só conhece a frase completa do banco).
- Painel: linha de avisos abaixo do resultado (pontuações não mudaram): espongiforme; composição indeterminável (ecogenicidade 1 ponto, campo travado); misto (pontuar o componente predominantemente sólido); extensão extratireoidiana = invasão óbvia (malignidade); corte de tamanho para PAAF/seguimento da categoria (tabela já existente: TR1/TR2 sem PAAF nem seguimento; TR3 PAAF ≥25 mm, seguimento ≥15 mm; TR4 15/10; TR5 10/5). Campos travados têm a explicação no título (passar o mouse).
- Combinações incoerentes pelas definições do ACR só AVISAM (não mudam a soma): cístico com ecogenicidade diferente de anecoico; anecoico com composição sólida ou mista; anecoico com focos que pontuam. Única trava: espongiforme.
- Máximo 17 pontos (2+3+3+3+1+2+3) é possível pela regra aditiva dos focos do ACR 2017; extensão extratireoidiana = 3 pontos.
- Composição indeterminável (calcificação): o painel escreve "indeterminado" na ecogenicidade (opção do banco) e, no laudo, a ecogenicidade em branco não impede o cálculo (conta 1 ponto, regra já existente); antes o TI-RADS ficava em branco.
- Testes: `test/c6k_test.py` (30 verificações).

## [etapa-C6j] Teclado da escolha múltipla, Enter no painel, 6 linhas do TI-RADS no lugar das 5 antigas — entregue; em uso diário pelo usuário
- Escolha múltipla `?+[ ]`: a lista abre com o foco na 1ª opção; setas cima/baixo andam pelas opções e pela linha "Pronto"; Enter ou Espaço marcam/desmarcam a opção em foco sem fechar; número marca direto. Confirmar: Tab (segue ao próximo campo), Enter na linha "✓ Pronto (Tab)" (segue ao próximo campo) ou clicar fora. Esc descarta as marcas. "sem …" continua exclusivo.
- Painel: cartão TI-RADS — Enter passa ao próximo campo (composição → ecogenicidade → forma → margem → terço → lobo → L → AP → T; pula campos desativados); Enter no T insere o nódulo como o botão (se completo). IG relatada: Enter em semanas vai a dias. Volume e biometria leem o laudo (não têm campos no painel).
- TI-RADS no laudo: as 6 linhas ("Pontuação: …", "Categoria TIRADS: …", "Nível de Risco: …", "Risco de Malignidade: …", "Recomendação de PAAF: …", "Sugestão de Acompanhamento: …") substituem as 5 linhas antigas do banco ("TI-RADS 1 (nódulo benigno): …" a "TI-RADS 5 (…): …"): enquanto houver nódulo calculado, as 5 antigas saem do laudo; se nenhum nódulo ficar completo, voltam no mesmo lugar. O banco não é alterado. Laudo colado com as 6 linhas novas ou com as 5 antigas é reconhecido (as antigas viram as 6 novas). Linhas continuam editáveis/apagáveis (C6g) e com soma de focos (C6h).
- Testes: `test/c6j_test.py` (25 verificações); `test/c6h_test.py` ajustado (Enter agora marca; confirmar é Enter no "Pronto").

## [etapa-C6i] Escolha múltipla: começo comum escrito uma vez — entregue; em uso diário pelo usuário
- Antes: "com focos hiperecogênicos tipo cauda de cometa, com focos hiperecogênicos tipo macrocalcificações, ...". Agora: "com focos hiperecogênicos tipo cauda de cometa, macrocalcificações, calcificações periféricas e puntiformes".
- Regra: o maior começo comum (palavras inteiras) de todas as marcadas sai uma vez; nos restos, uma palavra igual no início de itens seguidos ("tipo") fica só no primeiro; nenhum item fica vazio (opção igual ao começo sai inteira: "dor e dor forte"); uma só marcada sai inteira. Ordem do banco.
- Vale para o campo no laudo, o cartão TI-RADS e o laudo colado. Laudo colado reconhece o texto novo e o antigo da C6h (o antigo é reescrito no formato novo); o TI-RADS soma os focos reconhecidos.
- Testes: `test/c6i_test.py` (34 verificações); `test/c6h_test.py` atualizado para o texto novo.

## [etapa-C6h] Escolha múltipla ?+[ ] — entregue; em uso diário pelo usuário
- Nova sintaxe no banco: `?+[a|b|c]`. A lista abre com caixinhas (clique, Espaço ou número marcam; Enter/"Pronto" confirma e vai ao próximo campo; Tab confirma e segue; Esc cancela; clicar fora confirma).
- Texto no laudo: "a", "a e b", "a, b e c" (ordem do banco); nada marcado = volta a "escolher". Reabrir mostra as marcadas.
- Opção que começa com "sem" desmarca as outras, e marcar outra desmarca o "sem".
- Funciona com desfazer/refazer, rascunho, cópia, pesquisa no laudo e laudo colado (reconhece "a, b e c", inclusive opções com vírgula; mantém a ordem colada).
- `?+[ ]` dentro de uma opção de `?[ ]` funciona como o aninhado de sempre. Limitação: dentro das opções do próprio `?+[ ]`, campos e listas viram texto (aviso MULTI_NESTED). `?+[a]` com uma opção só não gera aviso.
- TI-RADS: se os focos do nódulo estiverem como `?+[ ]`, todos os marcados somam (cauda de cometa 0, macro 1, periféricas 2, puntiformes 3; "sem focos" 0). O formulário do cartão escreve todos os focos marcados nessa lista. Com `?[ ]` continua como antes (um foco, o de maior pontuação).
- O banco real não foi alterado: para usar, troque no banco o `?[` dos focos por `?+[`.
- Testes: `test/c6h_test.py` (32 verificações).

## [etapa-C6g] Linhas do TI-RADS editáveis, sem o "(indicada: N mm)" — entregue; em uso diário pelo usuário
- Saiu o acréscimo "(indicada/não indicada: N mm)" das linhas "Recomendação de PAAF" e "Sugestão de Acompanhamento": as 6 linhas seguem exatamente o modelo.
- As 6 linhas são texto comum do laudo: dá para editar ou apagar. Linha editada não é sobrescrita; linha apagada não volta enquanto o nódulo continuar completo. Se o nódulo ficar incompleto, as linhas não mexidas somem e o controle recomeça.
- Testes: `test/c6g_test.py` (9 verificações); `test/c6e_test.py` atualizado.

## [etapa-C6f] Gravação na pasta de dados mais robusta — entregue; em uso diário pelo usuário
- Corrige o aviso recorrente "Não foi possível gravar na pasta de dados (pendrive removido?)". Causa: uma única falha passageira na gravação (arquivo preso por antivírus/OneDrive, outra aba gravando, oscilação do pendrive) já desligava o espelhamento.
- Gravação que falha é repetida sozinha 3 vezes (espera de 0,5 s, 1,5 s e 4 s) antes de virar erro. Pendrive removido (NotFoundError) não é repetido e vai direto para erro; permissão retirada (NotAllowedError) vai para "desconectada".
- Em erro, o app tenta religar sozinho a cada 15 s (sem clique, se a permissão continuar concedida). Ao voltar grava o que ficou pendente; se dados.json/configuracoes.json da pasta forem mais novos que a última gravação deste computador, os da pasta valem (lidos, não sobrescritos).
- Rascunhos: no pendrive no máximo 1 gravação a cada 5 s por rascunho, e sempre uma ao fechar/sair da aba. No navegador continua como antes.
- Aviso e Configurações mostram o nome técnico do erro em letra pequena, ex.: "(NotFoundError)".
- Duas abas não gravam a pasta ao mesmo tempo (navigator.locks quando existe; sem ele, as repetições cobrem a colisão). IE11/navegador sem pasta: nada muda.
- Testes: `test/c6f_test.py` (27 verificações; na versão 790078c a primeira falha passageira já leva a erro e o teste para no item 4). `test/fakefs.js` ganhou falhas simuladas (fakefs.flaky) e contagem de gravações.

## [etapa-C6e] Painel limpo, laudo colado com campos, TI-RADS unificado — entregue; em uso diário pelo usuário
- Layout:
  - botões de formatação (N I S, alinhamento, desfazer/refazer) numa barra própria logo acima do laudo;
  - botões das frases (+ ⇩ ✎ →) numa linha acima da pesquisa de frases, que agora ocupa a largura do painel;
  - pesquisa no laudo mais larga.
- Backspace na pesquisa de frases vazia não volta mais aos modelos (voltar: botão ‹ ou Esc).
- Laudo colado (2 ou mais linhas): cada linha que corresponde a uma linha do banco (modelos e frases) volta com os campos, já preenchidos com os valores colados; escolhas viram campos de escolha; linhas que não são do banco ficam texto simples. As calculadoras funcionam em cima disso. Um Ctrl+Z desfaz a colagem. O rascunho recarregado mantém os campos.
- Painel de calculadoras:
  - cartões Calculadora, Obstetrícia (IG relatada, PFE, IG composta, IG pelo PFE, percentis, Doppler AU/ACM e RCP), Volume e TI-RADS;
  - todos começam recolhidos; o cartão abre sozinho uma vez quando fica pronto;
  - estado só por um ponto: verde = pronto, cinza = sem linha / faltam dados / desligado; o motivo fica na dica do ponto; fórmula e fonte na dica do nome;
  - textos removidos: "linha encontrada no laudo", "AU/ACM = …", "Ordem na linha…", "desligado", "sem linha correspondente…";
  - botão ± removido (o painel fica sempre disponível; ainda dá para recolher pelo ›);
  - ordem do Doppler: botão ⇅.
- Chaves: o estado da caixa sempre igual ao efeito. Volume desligado agora tira o valor calculado do laudo (antes ficava).
- TI-RADS num cartão só:
  - "Calcular pelo texto do laudo": com as 5 escolhas da frase "Observa-se nódulo … TI-RADS ___", escreve o número e as 6 linhas (Pontuação / Categoria TIRADS / Nível de Risco / Risco de Malignidade / Recomendação de PAAF / Sugestão de Acompanhamento) logo depois da frase; atualiza ao trocar opção ou medida; somem se ficar incompleto ou desligado; linhas coladas iguais não duplicam;
  - com medida no nódulo, a maior medida é comparada aos cortes ACR 2017 já da C6 e o resultado vai entre parênteses nas linhas de PAAF e acompanhamento, ex.: "(indicada: 12 mm)" / "(não indicada: 7 mm)" — único acréscimo ao modelo das 6 linhas;
  - formulário (composição, ecogenicidade, forma, margem com pontos, focos, terço, lobo, L×AP×T, resultado ao vivo) e "Inserir nódulo": escreve a frase do próprio banco carregado com as escolhas já feitas e os campos editáveis, no lugar do campo de escolha do nódulo se houver; as 6 linhas vêm junto. Um Ctrl+Z desfaz. Banco sem essa frase: insere o bloco da C6;
  - a frase do banco aceita um tipo de foco: o formulário escreve o de maior pontuação (a pontuação usa todos os marcados).
- Testes: `test/c6e_test.py` (45 verificações; na versão 6d2b1eb: 5 passam, 28 falham e o teste para no formulário que não existia). Atualizados para o novo painel: c1 (sem ±, cartões), c6 (UI do formulário novo; 25 verificações), c6c e c6d (estado lido pela dica do ponto).

## [etapa-C6d] Volume da tireoide = soma dos lobos — entregue; em uso diário pelo usuário
- Aprovado pelo Dr. Renato.
- Cada lobo usa a regra da C2: L × AP × T × 0,523 (mm → cm³). Conta como lobo a frase "O lobo direito/esquerdo mede cerca de # x # x # mm".
- O campo de volume total recebe a soma dos lobos, arredondada no fim:
  - "Volume glandular estimado em ___ cm³";
  - ou "Glândula tireoide ... de volume ___ cm³".
- Se a frase do lobo tiver o próprio campo de volume, ele também é preenchido.
- O istmo não entra na soma: a fórmula aprovada é a soma dos lobos, e o banco só tem a espessura AP do istmo, sem 3 medidas.
- Só um lobo no laudo (ex.: lobectomia): o total é esse lobo. Dois lobos do mesmo lado: ambíguo, não calcula. Medidas de nódulo não contam.
- Valor digitado à mão é respeitado até alguma medida de lobo mudar, como na C2.
- Painel: "tireoide: soma de 2 lobos (istmo não entra)", ou aviso quando há lobos sem linha de volume total.
- Teste automático: test/c6d_test.py, 13/13 (6/13 na C6c).

## [etapa-C6c] Painel em cartões, avisos de "sem linha", Doppler, opção dentro de opção, listas, TI-RADS pelo texto — entregue; em uso diário pelo usuário
- Painel de calculadoras em cartões recolhíveis. O cabeçalho é um botão com seta e um selo de estado ("2 ativos"). O aberto/fechado de cada cartão fica guardado neste navegador.
- "Cálculo no laudo": cada cálculo é uma linha com liga/desliga, um ⓘ (fórmula e fonte só no tooltip) e um estado curto:
  - "linha encontrada no laudo";
  - "sem linha correspondente no laudo";
  - "preencha a IG relatada";
  - "desligado".
  O texto longo de fórmulas saiu do painel.
- Volume: a fórmula não mudou. Com o banco real, funciona onde há uma linha de 3 medidas e a linha de volume (ex.: útero). Na tireoide (dois lobos + istmo) não calcula, de propósito: a soma dos lobos não foi aprovada e o caso é ambíguo; o painel agora avisa. Índice esplênico: a frase do banco não tem as medidas, e o painel avisa.
- IG pelo PFE: vem desligada e o banco não tem a frase. O painel diz isso.
- Doppler:
  - rótulo "Doppler: relação umbilical/cerebral média e RCP";
  - o painel mostra AU/ACM e ACM/AU ao vivo;
  - um seletor inverte a ordem na própria linha "Relação" ("IP cerebral média / IP umbilical", V.R. "> 1") e o valor acompanha;
  - números com até 2 casas, sem zeros finais (0,5; 1; 1,05).
- Editor (`js/ui.js`):
  - opção com campos dentro: o foco vai ao primeiro campo interno (lista aberta), e Enter/Tab seguem em ordem;
  - escolher com o mouse deixa aberta a lista do próximo campo (antes o mesmo clique a fechava);
  - com um campo de opção destacado, Seta para baixo ou Enter abrem a lista;
  - a opção sob o mouse ou o teclado tem destaque forte (azul com texto branco).
- TI-RADS pelo texto: as 5 opções da frase "Observa-se nódulo ..." viram os mesmos pontos ACR da C6, e o número entra em "TI-RADS ___" (1 a 5). "Tipo cauda de cometa" conta 0 ponto e "irregulares" conta 2, como "lobuladas". Valor digitado à mão é respeitado.
- Testes: test/c6c_test.py, 34/34 (2/34 na C6b). As expectativas da c5/c6b passaram ao novo formato sem zeros finais.

## [etapa-C6b] Correção: editar um campo já preenchido — entregue; em uso diário pelo usuário
- Bug relatado: ao editar um valor já preenchido (ex.: DBP), o campo virava texto comum e o cálculo (PFE etc.) sumia. O bug já existia antes da etapa C (D3c cb2856d): vem do editor (Chromium/Edge), não dos módulos de cálculo. Os cálculos só deixavam o efeito visível.
- Causas:
  - ao trocar ou apagar todo o texto do campo, o navegador remove o `<span class="fld">`;
  - o duplo clique só seleciona até a vírgula ou o ponto;
  - com o cursor na borda do campo (clique no primeiro ou no último dígito), o que se digita fica fora do campo.
- Correção, só em `js/ui.js` (editor):
  - duplo clique num campo preenchido seleciona o valor inteiro;
  - uma seleção que cobre o valor inteiro (também arrastando a partir de fora do campo) passa a ficar dentro do campo antes de digitar ou colar;
  - apagar o último caractere com Backspace ou Delete devolve o placeholder ao campo, e ele fica selecionado;
  - um dígito ou "," "." digitado na borda de um campo numérico preenchido entra no campo.
- Teste automático: test/c6b_test.py, 61 verificações. Na C6 (38e7ed4) passam 30/61, na D3c 24/61, e com a correção 61/61.

## [etapa-C6] Calculadora ACR TI-RADS (tireoide) — entregue; em uso diário pelo usuário
- Novo `js/calc-tirads.js` (`UFTirads`), com a seção "TI-RADS (ACR 2017)" no painel e o botão "Adicionar nódulo". Cada nódulo tem seu próprio painel, que pode ser recolhido ou removido. Os nódulos ficam só na sessão.
- Fonte dos pontos, níveis e cortes: Tessler et al., ACR TI-RADS White Paper, JACR 2017;14:587-595. O texto de saída copia o protótipo do Dr. Renato (xlsx): 6 linhas "Rótulo: valor".
- Espongiforme vale 0 no total (TR1): as outras categorias ficam desativadas e há aviso na tela. Composição indeterminável por calcificação vale 2 e fixa a ecogenicidade em 1 ponto, como manda o artigo. Margem indeterminável vale 0. Em focos ecogênicos, "Nenhum" desmarca os outros.
- Total ≤1 conta como TR1, como no protótipo. O artigo não tem nível para 1 ponto.
- O tamanho só gera um destaque no painel, sem linha nova no laudo. Cortes: TR3 PAAF ≥25 mm e seguimento ≥15 mm; TR4 15/10 mm; TR5 10/5 mm.
- "Inserir no laudo" põe um cabeçalho e as 6 linhas abaixo da linha do cursor salvo. Sem cursor no laudo, o bloco vai para o fim, com aviso. Um Ctrl+Z desfaz o bloco inteiro.
- Para inserir, `js/ui.js` ganhou `window.UFInsertLines(lines)`, que reaproveita `insertBlock` e a pilha de desfazer de uma vez (D3). O resto do ui.js não mudou.
- Teste automático: test/c6_test.py (2000 combinações conferidas contra um cálculo independente em Python).

## [etapa-C5] Doppler: relação IP umbilical / IP cerebral média e RCP — entregue; em uso diário pelo usuário
- Novo `js/calc-dop.js` (`UFCalcDop`), com a caixa "Doppler: IP umbilical/cerebral média e RCP" no painel (ligada).
- Lê o IP digitado logo abaixo de "Artéria Umbilical:" e de "Artéria Cerebral Média:". IP de artérias uterinas e IR não entram na conta. Se houver mais de um IP para a mesma artéria, nada é calculado. Só feto único.
- Preenche "- Relação: IP umbilical / IP cerebral média = ___ (V.R.: < 1)." com IP AU ÷ IP ACM, 2 casas com vírgula. O "V.R.: < 1" não muda.
- RCP (IP ACM ÷ IP AU), só numa linha com "cerebroplacentária" ou "RCP" (o banco atual não tem). Se a linha tiver "(p5 para ___ semanas: ___)", preenche as semanas completas da IG relatada e o p5 de Ebbing 2007 (UOG 30:287, Tabela 5).
- **Interpolação declarada:** entre semanas inteiras, o p5 é interpolado linearmente por dia (ex.: 32s4d = p5(32) + (p5(33) − p5(32))·4/7). Fora de 21s0d a 39s0d, o p5 não é preenchido.
- " (abaixo do p5)" entra logo após o valor da RCP, num pedaço não editável, quando a RCP mostrada (2 casas) é menor que o p5 mostrado (2 casas). Some quando deixa de valer. Nenhuma linha nova é criada.
- Edição manual, desfazer/refazer e cursor: mesmo comportamento da C2/C3. Teste automático: test/c5_test.py.

## [etapa-C4] Percentis Hadlock ao lado de cada medida da biometria — entregue; em uso diário pelo usuário
- Pela IG relatada (painel, C1), entre 14s0d e 40s0d. Sem IG ou fora dessa faixa, nada aparece.
- DBP, CC, CA, CF: z = (medida em cm − média de Hadlock 1984) ÷ DP fixo (DBP 0,3 cm; CC 1 cm; CA 1,34 cm; CF 0,3 cm). As equações da Tabela III diferem da tabela no máximo 0,1 cm (DBP, CC, CF) e 0,2 cm (CA).
- PFE: z = (ln PFE − ln p50) ÷ 0,12, com ln p50 = 0,578 + 0,332·IG − 0,00354·IG² (Hadlock 1991), usando o valor mostrado no campo (calculado ou digitado).
- Percentil = Φ(z)·100 arredondado; abaixo de 3 mostra "<p3", acima de 97 mostra ">p97". Φ por série de Taylor (erro < 1e-15).
- Texto: "80 mm (p40)." e "1740 gramas (p17) (+- 15%)". O trecho fica num pedaço não editável depois de "mm"/"gramas". É trocado sem acumular quando a medida ou a IG mudam, e some se a medida ou a IG forem apagadas. Entra no texto copiado/impresso. Caixa "Percentis Hadlock" no painel (ligada).
- Teste automático: test/c4_test.py (referência independente em Python).

## [etapa-C3] Biometria fetal calculada no próprio laudo (PFE, IG composta, IG pelo PFE) — entregue; em uso diário pelo usuário
- Novo `js/calc-bio.js` (`UFCalcBio`), com caixas no painel "Cálculo no laudo": PFE (ligada), IG pela biometria composta (ligada), IG pelo PFE (desligada).
- Reconhece o bloco de biometria (DBP, CC/perímetro cefálico, CA, CF/comprimento femoral, cada um "___ mm", em qualquer ordem) e preenche só campos que já existem: "Peso fetal estimado em(:) ___ gramas" e "Biometria fetal composta ... equivalente a ___ semanas".
- PFE: Hadlock 1985 (4 parâmetros, cm), grama inteiro. IG composta: Hadlock 1984 (cm), mostrada como "32 semanas e 3 dias" ("dia" no singular para 0 e 1; arredonda ao dia mais próximo): o número vai no campo e " e N dias" entra logo depois da palavra "semanas" do texto.
- IG pelo PFE: inverso de Hadlock 1991 (raiz menor), a partir do PFE já arredondado mostrado no laudo; só entre 14 e 42 semanas, e só numa linha com "pelo peso fetal ... ___ semanas" (o banco atual não tem essa linha).
- Gemelar: blocos "BIOMETRIA FETAL A/B" (ou depois de "FETO A/B") ficam separados; "composta do feto A/B" usa o bloco certo; linha sem feto com dois blocos não é preenchida.
- Proteções técnicas (não são valores clínicos): medidas devem ser > 0; PFE só até 10.000 g e IG composta só entre 10 e 45 semanas, senão o campo fica em branco.
- Edição manual, mudança de medida e desfazer/refazer com o mesmo comportamento da C2. Teste automático: test/c3_test.py.

## [etapa-C2] Volume e índice esplênico calculados no próprio laudo — entregue; em uso diário pelo usuário
- Novo `js/calc-vol.js` (`UFCalcVol`, registrado no painel como "Cálculo no laudo", com caixa para ligar/desligar nesta janela).
- Volume (elipsoide): L × AP × T × 0,523, medidas em mm, ÷ 1000 → cm³ inteiro. Só preenche um campo de volume que já existe ("volume ~ ___ cm³", "(~ ___ cm³)", "volume estimado em ___ cm³"), quando há exatamente 3 medidas "___ x ___ x ___ mm" na mesma frase, ou na linha imediatamente anterior se a linha do campo começa com "Volume". Duas linhas seguidas de medidas (ex.: lobos da tireoide) não são calculadas. Aceita vírgula ou ponto.
- Índice esplênico triplanar: C × L × E em cm → inteiro, só se a frase do índice tiver as 3 medidas antes do campo. O banco atual não tem essas medidas na frase do índice, então nada é calculado ali (aguardando orientação).
- Medida apagada: o volume calculado volta ao campo vazio. Volume digitado à mão é mantido até alguma medida mudar. Desfazer/refazer continuam funcionando (o volume acompanha as medidas).
- Teste automático: test/c2_test.py.

## [etapa-C1] Painel de calculadoras, calculadora livre e IG relatada — entregue; em uso diário pelo usuário
- Novo `js/calc.js` (namespace `UFCalc`): o painel lateral direito ("Calculadoras") ganhou conteúdo; botão discreto "±" na barra (antes de "Limpar") abre/fecha o mesmo painel (mesma preferência do botão do próprio painel).
- Calculadora livre: só + − × ÷, vírgula na exibição (aceita vírgula ou ponto), teclado na tela e teclado físico com a calculadora focada (0-9 , . + - * / Enter, Backspace, Esc limpa). Contas em sequência são feitas da esquerda para a direita (2 + 3 × 4 = 20). Divisão por zero mostra "erro". Até 10 dígitos significativos, sem zeros à direita e sem notação científica.
- IG relatada: semanas (0–45) e dias (0–6); valor só na janela atual (não é gravado). Para módulos futuros: `UFCalc.getIgRelatada()` (total em dias ou null), `UFCalc.onIgChange(fn)`, `UFCalc.register({id, title, build})`.
- Usar o painel não move o cursor do laudo. Nenhuma fórmula clínica nesta entrega. Banco de frases e gravação de arquivos sem mudança.
- Teste automático: test/c1_test.py.

## [etapa-D3c] Clique no meio do campo em branco substitui o campo inteiro — entregue; em uso diário pelo usuário
- Clicar com o mouse em qualquer ponto de um campo em branco (número, decimal, texto), inclusive nas bordas, seleciona o campo todo; digitar "50" resulta em "50" (antes ficava "_50_"). Campos já preenchidos continuam editáveis no ponto do clique.
- Teste automático: test/d3c_test.py.

## [etapa-D3b] Final de linha CR preservado no editor do banco — entregue; em uso diário pelo usuário
- Editor do banco: banco que usa só CR como quebra de linha continua só CR ao salvar (antes virava CRLF).
  CRLF e LF continuam como antes; texto sem quebras continua ganhando CRLF.
- Trocar arquivo, Importar, pasta de dados e cópias de segurança já gravavam o banco byte a byte (sem mudança).
- Testado só em Chromium automatizado (`test/d3b_test.py`).

## [etapa-D3] Correções da revisão completa — entregue; em uso diário pelo usuário
- Configurações entre abas: fechar sem salvar volta ao que está salvo (não a uma cópia antiga); Salvar grava
  só o que foi mudado naquela janela; a pré-visualização do tema não some quando outra aba salva.
- Importar com pasta de dados: a página só recarrega depois de o banco importado estar gravado na pasta.
- Editor do banco: salvar sem mudança não cria cópia de segurança; mantém o final de linha do arquivo
  (CRLF/Windows se o original era CRLF ou não tinha quebras; LF se era LF).
- Desfazer: cada frase inserida (com a linha de hipótese, se houver) sai com um único Ctrl+Z (ou o botão
  Desfazer), sem deixar linha em branco; Ctrl+Y refaz.
- Revisão: depois de revisar as linhas críticas, "Copiar/Imprimir/Gerar assim mesmo" fica disponível na
  mesma janela (continua bloqueado enquanto houver crítica pendente).
- Linha crítica: alterar o texto NÃO conta como revisada; só "Confirmar" na revisão. Alterar uma linha já
  confirmada faz ela voltar a ficar pendente.
- Pasta lenta (mais de 4 s para ler): o app abre com a cópia do navegador e atualiza a tela quando a leitura
  termina; o que foi mudado nesse meio-tempo é mantido e gravado na pasta.
- Navegador sem espaço: a alteração fica nesta janela (e na pasta de dados, com o valor novo); aviso discreto.
- "Escolher pasta", "Reconectar" e "Apagar rascunhos" salvam as configurações antes de agir.
- "Apagar rascunhos": outra aba aberta deixa de regravar o rascunho dela; o laudo continua na tela dessa
  aba com uma barrinha de aviso e volta a ser guardado só se for editado de novo.
- Testes: `test/d3_test.py` (banco genérico embutido; pasta simulada `test/fakefs.js`).
- Testado em Chromium automatizado (headless, pasta de dados simulada) e em uso diário pelo usuário;
  IE11 real nunca testado.

## [etapa-D2] Configurações com Salvar, histórico de pesquisa, editor do banco, ordem das diretivas — entregue; em uso diário pelo usuário
- Configurações: botões "Salvar alterações" e "Cancelar", sempre visíveis no rodapé.
  Fechar pelo X, por Esc ou clicando fora **descarta** as mudanças; enquanto há
  mudança aparece "Alterações não salvas" e o botão Salvar fica destacado.
  O tema é só pré-visualizado até salvar. Botões de ação dentro da janela
  (Trocar arquivo, Editar banco, Relatório, Armazenamento) salvam antes de agir.
- Pesquisa: o texto digitado já era lembrado (recarregar/abas/reinício: confirmado
  no Chrome real); corrigido um defeito real entre abas (uma aba sobrescrevia o
  texto pesquisado na outra). Novo histórico por campo (exames, modelos, frases,
  laudo): o termo entra ao confirmar (Enter, sair do campo, escolher resultado),
  cada termo tem "x", ordem = último pesquisado no topo e depois frequência.
- "Ordenar por frequência de uso" (modelos): o modelo usado por último em cada
  exame fica no topo; os demais por frequência.
- Editor do banco dentro do app (Configurações › Banco de frases › Editar banco):
  números de linha, "Ir para a linha" (Ctrl+G), Ctrl+S, Salvar (cópia de
  segurança do banco anterior, recarrega e revalida), Cancelar, aviso de
  alterações não salvas. Cada item do relatório de inconsistências tem "editar"
  que abre o editor na linha.
- Diretivas: várias @@SUBSTITUI/@@ABAIXO_DE na mesma frase ou seção agora valem
  na ordem escrita (de cima para baixo): vale a primeira cujo alvo existe
  (antes valia a última). Precedência frase > seção > genérico mantida.
  Palavras reservadas documentadas: "TOPO" e "Relatório" (sem linha "Relatório…"
  no modelo = logo abaixo do título). O aviso DIRECTIVE_DUPLICATE virou informativo.
- Relatório de inconsistências: TITLE_LIKE_IN_BODY ("linha terminada em ':'
  colada ao texto") não é mais listado nem contado (o parser continua gerando).
- Testes: `test/placement_test.py --diretivas` (banco genérico embutido).

## [etapa-D1] Armazenamento em pasta (pendrive) — entregue; em uso diário pelo usuário
- Nova "Pasta de dados" (Configurações › Armazenamento), escolhida uma vez pela
  File System Access API (Chrome/Edge). Arquivos comuns na pasta:
  `banco-de-frases.txt`, `configuracoes.json`, `dados.json`, `rascunhos/`,
  `backups/` (últimos 10 bancos).
- Banco carregado sozinho da pasta ao abrir; "Trocar arquivo" grava o novo banco
  byte a byte e guarda o anterior em `backups/`.
- Edição externa do banco detectada ao voltar à janela: barrinha
  "Banco de frases alterado fora do app — Recarregar" (sem diálogo).
- Permissão perdida (reinício do navegador): barrinha "Reconectar" (um clique);
  o app continua funcionando com a cópia do navegador.
- Sem a API (Firefox, IE11) ou "Usar só o navegador": localStorage como antes,
  com Exportar/Importar (.json com banco e configurações, sem rascunhos).
- "Apagar rascunhos" (rascunhos de outras abas; o laudo aberto fica).
- Isolamento de rascunho por aba (B21) e sincronização de configurações mantidos.
- Novo `js/folder.js`; `js/store.js` ganhou ganchos de gravação; `ui.js` passa a
  iniciar depois da leitura da pasta (`UFolder.boot(UFMain)`).
- Por quê: levar banco, configurações e rascunhos no pendrive entre computadores.

## [etapa-B25] Tema escuro
- Claro / Escuro / Seguir o sistema (padrão Claro), aplicado na hora, salvo e
  compartilhado entre abas. Todas as telas tematizadas, contraste WCAG AA.
- A folha do laudo continua branca; opção "Laudo escuro também" (desligada).
- Impressão e cópia sempre claras; IE11 cai no tema claro.

## [etapa-B24] Barras compactadas
- Barra de formatação, Copiar/Imprimir/Gerar e pesquisa unificadas numa só faixa
  no topo; mais altura útil para o laudo. Botões grandes do diálogo de revisão e
  a seta de inserir mantidos.

## [etapa-B23] Todas as saídas passam pela revisão
- Imprimir, Ctrl+P, Gerar e Copiar usam a mesma revisão obrigatória de linhas
  críticas e campos vazios. Menu de impressão do navegador: proteção por CSS de
  impressão (o conteúdo é ocultado e aparece um aviso enquanto há pendências).

## [etapa-B22] Pesquisa e correção de remoção em grupo
- Botão "x" para limpar todos os campos de pesquisa (Esc também limpa); texto
  pesquisado lembrado entre navegação, recarga e abas.
- Corrigido: remover um grupo de linhas críticas apagava também as linhas
  seguintes. Remoção passou a ser feita direto no documento, com desfazer.

## [etapa-B21] Abas, navegação por Tab e relatório de inconsistências
- Cada aba com seu próprio rascunho; configurações e banco sincronizados ao vivo.
- Tab / Shift+Tab percorrem todos os campos, com ou sem menu aberto.
- Relatório de inconsistências do banco agrupado por gravidade e tipo, com linha,
  caminho e "Copiar como texto".

## [etapa-B20] Revisão em grupo
- Linhas críticas consecutivas revisadas como um único item; a assinatura
  automática é um grupo próprio.

## [etapa-B19] Frases que entram sempre e inserção
- Instrução `@@SEMPRE` (ex.: assinatura) inserida automaticamente no modelo.
- Seta de inserir no cartão aberto; botão de inserir no topo; dica de instruções.

## [etapa-B18] Posicionamento de frases
- Ajustes de `@@SUBSTITUI` / `@@ABAIXO_DE` testados no Chrome real; seção
  posicionada corretamente quando o alvo está no topo.

## [etapa-B17] Instruções de posicionamento e bloqueio de cópia
- Frases substituem a linha indicada do modelo; opção de bloquear cópia fora do
  botão Copiar.

## [etapa-B16] Configurações e arrastar
- Configurações alinhadas; arrastar texto dentro do laudo (opção).

## [etapa-B15] Laudo
- Sublinhar o título da hipótese diagnóstica (opção); seções sem rótulo; busca
  global; bloqueio de cópia.

## Não testado pelo usuário (registro histórico)
> Atualização de 2026-11-25: o Renato usa o app inteiro no dia a dia, então os itens abaixo deixaram de ser
> "não testados", exceto: **sessões de abas (C6n/C10/C10b/C10c) e C11/C11b**, testadas só em Chromium
> automatizado e **ainda não no Edge**; e IE11 real, nunca testado. A lista abaixo fica como registro.

Tudo desde o início da etapa D foi entregue sem teste do usuário:
- D3 (tudo): ver a entrada [etapa-D3]. Os 2 itens da D1 em tema escuro ("Reconectar com um clique",
  "Apagar rascunhos") foram reverificados em teste automático com tema escuro fixo e passaram.
- D2 (tudo): Salvar/Cancelar nas Configurações, histórico de pesquisa, ordem por
  frequência com último no topo, editor do banco (inclusive salvar na pasta de
  dados com backup), ordem das diretivas e "TOPO"/"Relatório", ocultação de
  TITLE_LIKE_IN_BODY. Testado só em Chrome automatizado (headless e com janela,
  perfil persistente), não no PC do usuário; Edge e IE11 não testados.
- D2, editor do banco: salvar grava o texto em UTF-8 (se o arquivo original
  era ANSI/Windows-1252, ele passa a ser UTF-8). Desde a D3 o final de linha original é mantido.
- D2: o defeito "a pesquisa não persiste" relatado não foi reproduzido no Chrome
  automatizado; só foi corrigida a sobrescrita entre abas.
- D1, pasta de dados: janela real de escolher pasta; pendrive de verdade
  (inclusive retirá-lo com o app aberto); Microsoft Edge; permissão depois de
  reiniciar o Chrome; usar o mesmo pendrive em dois computadores.
- D1, testes automáticos: na variante tema escuro, 2 itens falharam
  ("Reconectar com um clique" e "Apagar rascunhos"). Foram atribuídos ao próprio
  teste (ele força o tema a cada recarga), mas **não foram reverificados**.
- D1: Exportar/Importar e "Usar só o navegador" só em teste automático.
- IE11: nunca testado em IE11 real (só o caminho sem a API foi simulado).
- B23: Ctrl+P e menu de impressão com teclado/impressora física.
