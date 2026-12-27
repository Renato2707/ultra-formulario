# Ultra Formulário — Editor de laudos de ultrassonografia

App de página única (HTML + JavaScript ES5, sem instalação e sem dependências)
para montar laudos a partir de um banco de frases em texto (.txt).
Três colunas: exames/modelos/frases, o laudo, e um painel lateral com as calculadoras.

## Como abrir
1. Baixe ou copie a pasta do projeto (por exemplo, para o pendrive).
2. Dê dois cliques em `index.html` (Edge ou Chrome recomendados; Firefox funciona
   sem a pasta de dados; o IE11 abre com recursos reduzidos).
3. Na primeira vez, escolha o arquivo do banco de frases (.txt).

## Pasta de dados (pendrive)
Em ⚙ Configurações › Armazenamento › **Escolher pasta**, escolha uma pasta uma
vez. O app grava nela o banco, as configurações e os rascunhos como arquivos
comuns (veja `LEIA-ME-frases.txt`). Se o navegador pedir permissão de novo,
clique em **Reconectar**. Sem pasta, use **Exportar** / **Importar**.

## Sincronizar o banco (pendrive, Google Drive e GitHub privado)
`sincronizar-banco.bat` (duplo clique) mantém o banco de frases e os templates intermediários iguais no pendrive, na pasta do Google Drive para computador e num **repositório GitHub privado só do banco**. Vale o arquivo mais novo; antes de substituir qualquer arquivo ele guarda um backup datado em `Trampo\Ultra-formulario (backups)\banco` (20 mais recentes). `sincronizar-banco (so conferir).bat` só mostra o que seria feito. Os caminhos ficam em `sincronizar-banco-config.ini`. O script só copia arquivos inteiros e não contém banco, senhas nem tokens. Precisa do Git for Windows e da conta GitHub logada só para a parte do GitHub; sem ele, ou sem internet/pendrive/Drive, o lugar é pulado e o resumo avisa.

## Editar o banco pelo app
⚙ Configurações › Banco de frases › **Editar banco**: edita o .txt dentro do app
(números de linha, "Ir para a linha", Salvar com cópia de segurança). No
relatório de inconsistências, "editar" abre o editor na linha do problema.

## Escolha múltipla
No banco, `?+[a|b|c]` permite marcar várias opções (o laudo recebe "a, b e c", com o começo comum das opções escrito uma vez só: "dor leve e forte"); `?[a|b|c]` continua escolha única. Detalhes em `LEIA-ME-frases.txt`.

## O banco de frases NÃO está aqui
Este repositório é público. Banco de frases, capturas de tela, rascunhos e
dados de pacientes **nunca** são publicados (veja `.gitignore`). Os exemplos
do `LEIA-ME-frases.txt` e os bancos dos testes são genéricos.

## Arquivos e pastas

### Na raiz
| Nome | Para que serve |
|---|---|
| `index.html` | A página do app. É o arquivo que se abre com dois cliques. |
| `README.md` | Este guia: como usar e o que é cada arquivo. |
| `LEIA-ME-frases.txt` | Como escrever o banco de frases: onde cada frase entra (`@@SUBSTITUI`, `@@ABAIXO_DE`, `@@SEMPRE`), escolha múltipla, volume no laudo, templates intermediários, BI-RADS e o relatório de inconsistências. |
| `CHANGELOG.md` | Histórico do que mudou em cada rodada. |
| `.gitignore` | Lista do que nunca vai para o GitHub público (banco, rascunhos, capturas, dados). |
| `run_tests.py` | Atalho para rodar todos os testes automáticos (`python run_tests.py`). |
| `run_tests.bat` | O mesmo atalho no Windows (dois cliques ou `run_tests.bat` no prompt). |
| `sincronizar-banco.bat` | Sincroniza o banco e os templates entre pendrive, Google Drive e GitHub privado. |
| `sincronizar-banco (so conferir).bat` | Mostra o que a sincronização faria, sem copiar nada. |
| `sincronizar-banco.ps1` | O script do PowerShell usado pelos dois `.bat` acima. |
| `sincronizar-banco-config.ini` | Caminhos da sincronização (pendrive, Drive, repositório do banco, backups). Editável no Bloco de Notas. |

### `css/`
| Nome | Para que serve |
|---|---|
| `css/app.css` | Toda a aparência do app (cores, tema escuro, colunas, cartões, calculadoras, impressão). |

### `js/` (carregados pelo `index.html`, nesta ordem)
| Nome | Para que serve |
|---|---|
| `js/parser.js` | Lê o banco de frases (.txt): exames, modelos, seções, frases, campos, escolhas, linhas críticas e instruções `@@`. |
| `js/store.js` | Guarda configurações e rascunhos no navegador (localStorage). |
| `js/folder.js` | Grava e lê a pasta de dados (pendrive): banco, `configuracoes.json`, `dados.json`, rascunhos e backups. |
| `js/ui.js` | Começo do app: junta as partes `ui-*.js` e abre o último rascunho. |
| `js/ui-base.js` | Utilidades, estado e configurações, janela de diálogo, banco e modelos, frases por exame. |
| `js/ui-editor.js` | O laudo: banco em HTML no editor, texto do laudo, cursor e inserção. |
| `js/ui-fields.js` | Campos do laudo, linhas críticas, contadores, abas e rascunho, lista de opções. |
| `js/ui-output.js` | Saída do laudo (Copiar, Gerar, Imprimir, salvar .txt) e busca dentro do laudo. |
| `js/ui-nav.js` | Coluna da esquerda: exames, modelos, frases, pesquisa e cartões. |
| `js/ui-placement.js` | Onde cada frase entra no laudo (`@@SUBSTITUI`, `@@ABAIXO_DE`) e o bloco de Hipótese diagnóstica. |
| `js/ui-actions.js` | Ações de modelo e de frase: usar, editar, clonar, importar. |
| `js/ui-settings.js` | Janela de Configurações (inclui Exportar/Importar). |
| `js/ui-bank-editor.js` | Editor do banco dentro do app. |
| `js/ui-layout.js` | Larguras das colunas, painel da direita, ler o banco, cliques e teclas da lista e do laudo (balão do cartão, recolher grupos, clique triplo). |
| `js/ui-import.js` | Colar um laudo pronto e reconhecer as linhas do modelo (campos e marcas da calculadora). |
| `js/ui-history.js` | Histórico de pesquisas e alguns atalhos de teclado (Ctrl+P). |
| `js/ui-sessions.js` | Título da aba e sessões de abas (abrir várias abas de uma vez). |
| `js/calc.js` | Painel de calculadoras: calculadora livre e IG relatada. |
| `js/calc-vol.js` | Volumes (elipsoide), índice esplênico, volume da tireoide e peso prostático; utilidades das outras calculadoras. |
| `js/calc-bio.js` | Biometria fetal: PFE, IG composta, IG pelo PFE e percentis Hadlock. |
| `js/calc-dop.js` | Doppler obstétrico: relações e RCP com p5 de Ebbing. |
| `js/calc-tirads.js` | ACR TI-RADS. |
| `js/calc-birads.js` | BI-RADS de US de mama (ACR v2025). |

### `docs/`
| Nome | Para que serve |
|---|---|
| `docs/ESTADO-DO-PROJETO.md` | Etapas entregues, situação de cada uma e próximos passos. |

### `test/` (testes automáticos; não fazem parte do uso diário)
| Nome | Para que serve |
|---|---|
| `test/run_all.py` | Roda todos os testes em sequência e imprime o resumo. |
| `test/uf_testutil.py` | Funções comuns dos testes (navegador, caminhos, banco de exemplo). |
| `test/fakefs.js` | Pasta de dados simulada, usada por `d3_test`, `c6f_test` e `c6o_test`. |
| `test/parser-test.html` | Teste manual do parser: abra no navegador e escolha um banco (nada é enviado). |
| `test/placement_test.py` | Onde cada frase entra no laudo (instruções `@@`). |
| `test/c1_test.py` | C1: painel de calculadoras, calculadora livre e IG relatada. |
| `test/c2_test.py` | C2: volume e índice esplênico em tempo real. |
| `test/c3_test.py` | C3: biometria fetal (PFE, IG composta, IG pelo PFE). |
| `test/c4_test.py` | C4: percentis Hadlock. |
| `test/c5_test.py` | C5: Doppler obstétrico (relações, RCP, p5). |
| `test/c6_test.py` | C6: TI-RADS (todas as combinações). |
| `test/c6b_test.py` | C6b: editar um campo já preenchido não desfaz o campo nem o cálculo. |
| `test/c6c_test.py` | C6c: painel em cartões, Doppler, opção dentro de opção. |
| `test/c6d_test.py` | C6d: volume da tireoide. |
| `test/c6e_test.py` | C6e: painel limpo, barra de formatação, colar laudo, TI-RADS unificado. |
| `test/c6f_test.py` | C6f: gravação na pasta de dados. |
| `test/c6g_test.py` | C6g: linhas do TI-RADS editáveis; editada fica, apagada não volta. |
| `test/c6h_test.py` | C6h: escolha múltipla. |
| `test/c6i_test.py` | C6i: começo comum da escolha múltipla escrito uma vez. |
| `test/c6j_test.py` | C6j: teclado da escolha múltipla e cartão TI-RADS. |
| `test/c6k_test.py` | C6k: as 6 linhas do TI-RADS no lugar certo. |
| `test/c6l_all_test.py` | C6l: TI-RADS exaustivo. |
| `test/c6n_test.py` | C6n: vários volumes, Limpar, título da aba, sessões. |
| `test/c6o_test.py` | C6o: templates intermediários colados, cartões "(padrão)", Editar banco. |
| `test/c6p_test.py` | C6p: templates intermediários com `*` e erros comuns ao colar. |
| `test/c7_test.py` | C7: BI-RADS. |
| `test/c7a_test.py` | C7a: nódulo BI-RADS em parágrafo próprio. |
| `test/c8_test.py` | C8: modelo em nova guia; seções vazias ocultas. |
| `test/c9_test.py` | C9: layout dos painéis. |
| `test/c10_test.py` | C10: sessões de abas. |
| `test/c11_test.py` | C11: Backspace/Delete numa escolha feita apagam um caractere. |
| `test/c11b_test.py` | C11b: marca crítica não passa para a linha vizinha. |
| `test/d3_test.py` | D3: correções da revisão completa. |
| `test/d3b_test.py` | D3b: editor do banco mantém o final de linha. |
| `test/d3c_test.py` | D3c: clique no campo em branco seleciona o campo inteiro. |
| `test/lote_test.py` | Lote: Doppler gemelar, histórico da calculadora, número da opção, colar. |
| `test/visual_test.py` | ZEN-9/9b/t26u: aparência da lista da esquerda (cartões, alturas, cantos, recolher) e padrão único dos botões. |
| `test/colar_test.py` | ZEN-10: colar um laudo reconhece as linhas mesmo com diferenças de formato. |
| `test/colar2_test.py` | ZEN-10b: revisão de críticas e laudo gemelar colado. |
| `test/colar3_test.py` | ZEN-10c: editar depois de colar (Backspace, Delete, clique triplo, assinatura). |
| `test/t26u_test.py` | t26u: hipótese continua ao reescrever a frase, pesquisa com grupos abertos, banco em MAIÚSCULAS × Inicial maiúscula. |
| `test/t27u_test.py` | t27u: título do relatório em MAIÚSCULAS no laudo; colar continua reconhecendo os campos. |
| `test/t28u_test.py` | t28u: Gerar com seletor "Salvar como", cancelamento e janela do nome. |
| `test/t30u_test.py` | t30u: Desfazer/Refazer do laudo: frases críticas, troca de template, Limpar, colar, calculadora, escolha. |
| `test/t31u_test.py` | t31u: Gerar com id do Salvar como; pasta para salvar nas Configurações; salvar direto na pasta. |
| `test/t32u_test.py` | t32u/t33u: "Gerar/Copiar assim mesmo" depois da revisão de críticas e com campos vazios; pasta escolhida para salvar, com e sem "salvar direto"; falhas do Salvar como e da pasta sem baixar em Downloads sem perguntar. |
| `test/t34u_test.py` | t34u: a calculadora preenche a linha crítica da IG pelo peso fetal e a marca crítica permanece. |
| `test/t35u_test.py` | t35u: inserir frase abaixo de um parágrafo não apaga o campo de preenchimento (vazio ou já preenchido). |
| `test/t37u_test.py` | t37u: revisão de críticas com contorno e desclicar; janela aberta depois do último item; peso prostático calculado no laudo (mm/cm). |
| `test/t39u_test.py` | t39u: rodapé da revisão de críticas acompanha os campos vazios ao Remover ou desclicar Remover. |

### Só no pendrive (nunca no GitHub público)
| Nome | Para que serve |
|---|---|
| `banco-de-frases.txt` | O banco de frases do médico. |
| `templates intermediários.txt` | Modelos intermediários do médico (texto puro para colar de outro sistema). |
| `configuracoes.json` | Configurações gravadas pelo app. |
| `dados.json` | Modelos e frases próprios, pesquisas, ordem e uso, gravados pelo app. |
| `rascunhos\` | Rascunhos dos laudos abertos, gravados pelo app. |
| `backups\` | Cópias de segurança que o app grava ao salvar o banco. |
| `..\Ultra-formulario (backups)\` | Fora da pasta do app: backups das atualizações (`anterior-...`) e do banco (`banco\`). |

## Testes
Um comando roda todos os testes automatizados de `test/` em sequência e imprime
um resumo (passou/falhou por arquivo e totais):

    python test/run_all.py
    python run_tests.py
    run_tests.bat

No Windows: instale Python 3 e o Playwright (`pip install playwright` e
`python -m playwright install chromium`). O runner acha o Chrome, o Chromium
ou o Edge sozinho; ou passe `--browser` / `UF_BROWSER`. A raiz do repositório
é relativa ao script (sem caminhos fixos de máquina).

Viewport (opcional): `--viewport 1366x768` ou `UF_VP=1024x600`. Sem isso, cada
teste usa o tamanho que já definia. Banco clínico: só se `UF_BANCO` apontar
para um arquivo fora do repositório; senão os testes usam bancos de exemplo
embutidos, com modelos no formato `X (padrão)`.

- `test/parser-test.html` não entra no comando acima (abra no navegador).
- `test/placement_test.py`: `python test/placement_test.py --diretivas` (banco
  genérico embutido) já roda no comando único. Com um banco fora do repo:
  `python test/placement_test.py caminho/do/banco.txt` gera
  `test/placement-report.csv`, que **não** deve ser publicado.
