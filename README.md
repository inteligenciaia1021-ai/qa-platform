# QA Platform

Plataforma de qualidade de software feita em Python. Ela roda várias verificações em um projeto (código, testes, site, fluxos de uso, segurança, servidor e carga), junta tudo em **um relatório só** e guarda cada erro numa **memória**. Para cada erro, a ferramenta mostra um **guia de solução em linguagem simples**, que serve até para quem não programa.

## O que ela verifica

| Módulo | O que faz | Ferramenta |
|---|---|---|
| `code_quality` | Procura problemas de estilo e erros simples no código Python | ruff |
| `backend` | Roda os testes do projeto e registra cada teste que falha | pytest |
| `frontend` | Abre a página num navegador e acha erros de JavaScript, arquivos que não carregam, página sem título e imagem sem texto alternativo | Playwright |
| `flows` | Executa fluxos de uso escritos por você (abrir, preencher, clicar, conferir o resultado) | Playwright |
| `security` | Procura senhas escritas no código, funções perigosas e bibliotecas com falhas conhecidas | bandit, pip-audit |
| `deploy` | Confere se um servidor responde, se está lento, se o certificado HTTPS está válido, e analisa o Dockerfile | biblioteca padrão |
| `performance` | Dispara várias visitas ao mesmo tempo e avisa se muitas falham ou ficam lentas | biblioteca padrão |

Cada módulo só roda se fizer sentido para o projeto. Se não se aplica (por exemplo, não há Dockerfile), ele aparece como **PULADO**, com o motivo. A ferramenta nunca diz que "está tudo certo" quando nada foi verificado.

## Instalação

Precisa de Python 3.11 ou mais novo e do Git.

```powershell
git clone https://github.com/inteligenciaia1021-ai/qa-platform.git
cd qa-platform
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
playwright install chromium
```

No Linux ou no Mac, ative o ambiente com `source .venv/bin/activate`.

O comando `qa` só existe enquanto o ambiente virtual estiver ativo (deve aparecer `(.venv)` no começo da linha do terminal). O `playwright install chromium` baixa o navegador usado nos testes de site, e só é preciso uma vez.

## Como usar

Rode em qualquer projeto:

```powershell
qa CAMINHO_DO_PROJETO
```

Se não passar o caminho, ele analisa a pasta atual.

Opções:

| Opção | Para que serve |
|---|---|
| `--url ENDEREÇO` | Testa um site que está no ar (liga frontend, fluxos, deploy e performance) |
| `--modulos a,b` | Roda só alguns módulos. Nomes: code_quality, backend, frontend, flows, security, deploy, performance |
| `--autorizo-carga` | Permite o teste de carga em endereço externo (veja "Segurança e limites") |
| `--banco ARQUIVO` | Arquivo da memória de erros (padrão: `knowledge.db`) |
| `--contexto PASTA` | Pasta dos arquivos de contexto (padrão: `contexto`) |

Exemplos:

```powershell
qa ..\meu_projeto
qa ..\meu_projeto --modulos security,deploy
qa ..\meu_projeto --url http://127.0.0.1:8000/
```

Para ver a ajuda completa: `qa --help`.

O relatório mostra os arquivos com o caminho relativo à pasta do projeto, por exemplo `src/app.py:12`.

### Códigos de saída

| Código | Significado |
|---|---|
| `0` | Tudo certo nos módulos que rodaram |
| `1` | Foram encontrados problemas |
| `2` | Algum módulo não rodou, ou nada foi verificado |

No PowerShell, o código do último comando fica em `$LASTEXITCODE`.

## Fluxos no navegador

Um fluxo é um arquivo de texto com a extensão `.fluxo` que descreve o que uma pessoa faz no site, um passo por linha:

```
# Fazer um pedido com e-mail válido
fluxo Fazer um pedido
abrir /
preencher #email ana@exemplo.com
clicar #comprar
esperar_texto Pedido feito
```

| Comando | O que faz |
|---|---|
| `fluxo NOME` | Dá um nome ao fluxo (opcional) |
| `abrir /caminho` | Abre uma página do site. Só aceita caminhos do próprio site |
| `preencher #seletor valor` | Digita o valor no campo |
| `clicar #seletor` | Clica no elemento |
| `esperar_texto texto` | Espera o texto aparecer na tela (maiúsculas não importam, acentos importam) |
| `esperar_elemento #seletor` | Espera o elemento aparecer |

Linhas que começam com `#` são comentários. O fluxo precisa começar com `abrir`.

Para apontar um elemento, use o id (`id="comprar"` vira `#comprar`) ou a classe (`class="botao"` vira `.botao`). Para descobrir, abra a página no navegador, aperte F12 e use a seta de inspeção.

O módulo roda quando a pasta do projeto tem arquivos `.fluxo` e há um site para testar: uma `index.html` na pasta ou um endereço dado com `--url`. Um exemplo pronto está em `examples/site_pedido`:

```powershell
qa examples\site_pedido --modulos flows
```

Cada fluxo roda numa página nova. Se um passo falha, o fluxo para e o problema aparece no relatório com o arquivo e a linha do passo. Os valores digitados nunca aparecem no relatório, mas os arquivos `.fluxo` são arquivos comuns do projeto: **não coloque senhas reais neles**.

### Gerar um rascunho de fluxo

Para não precisar descobrir os seletores com o F12, o comando `qa-fluxo` abre a página, procura os campos e os botões e escreve um rascunho:

```powershell
qa-fluxo examples\site_pedido
qa-fluxo ..\meu_site --pagina /cadastro --saida ..\meu_site\cadastro.fluxo
```

O alvo é a pasta do site (com `index.html`) ou um endereço (`http://...`). Sem `--saida`, o rascunho aparece na tela. Com `--saida`, ele é salvo no arquivo, que precisa terminar em `.fluxo` e não pode já existir.

O rascunho é só um ponto de partida:
- Ele preenche campos de texto, e-mail, número, telefone, data e hora com valores de exemplo (troque pelos que fazem sentido) e clica no primeiro botão.
- Ele **não sabe o que deve acontecer depois**. Descomente a última linha (`esperar_texto`) e escreva o resultado esperado. Sem ela, o fluxo só confere que os elementos existem.
- Campos de senha, caixas de seleção, listas de opções e elementos sem `id` nem `name` aparecem como `# AVISO`, com o motivo, e não são preenchidos.

## A memória de erros

Cada erro encontrado é guardado no arquivo `knowledge.db`, com o número de vezes que aconteceu. Erros parecidos (que só mudam número de linha ou caminho de arquivo) são tratados como o mesmo erro.

A memória fica na pasta onde você roda o comando. Para usar sempre a mesma, rode sempre da mesma pasta ou indique o arquivo com `--banco`.

A cada execução, a pasta `contexto/` é atualizada com um arquivo `.md` por erro e um `INDEX.md` que lista todos. Cada arquivo traz os dados técnicos e o guia de solução. Para ler, abra o `contexto/INDEX.md`.

Os guias vêm de duas fontes, nesta ordem:
1. Os que você registrou (têm prioridade).
2. Os catálogos que já vêm com a ferramenta, para os erros mais comuns de cada módulo.

### Registrar uma solução

Quando um erro aparece como "Ainda não existe um guia", você pode ensinar a ferramenta:

```powershell
python examples\registrar.py
```

Escolha o erro pelo número da lista ou pelo código, responda as cinco perguntas e revise o guia antes de salvar. Digite `-` em qualquer pergunta para desistir sem salvar. Só registre um guia quando souber a solução de verdade: o seu guia tem prioridade sobre os do catálogo.

Outros scripts em `examples/`:

| Script | O que faz |
|---|---|
| `exportar.py` | Atualiza a pasta `contexto/` |
| `remover_guia.py TEXTO` | Remove os guias dos erros cuja mensagem começa com o texto |
| `analisar.py PASTA MÓDULO` | Roda um módulo só, sem o relatório completo |

Esses scripts usam o `knowledge.db` da pasta onde são executados, então rode-os da mesma pasta onde você roda o `qa`.

## Segurança e limites

- **Segredos não são guardados.** Quando o bandit ou a análise do Dockerfile encontra uma senha, a memória e o relatório guardam só o nome da variável, nunca o valor.
- **O teste de carga só roda em endereços locais** (`127.0.0.1`, `localhost`), a menos que você passe `--autorizo-carga`. Use essa opção apenas em sites seus ou com permissão: teste de carga em site de terceiros pode derrubá-lo e ser tratado como ataque. Há tetos fixos de 50 usuários simultâneos e 1000 requisições.
- O `pip-audit` precisa de internet. Ele só verifica projetos que têm um `requirements.txt`.
- O `knowledge.db` e a pasta `contexto/` ficam fora do Git de propósito (veja o `.gitignore`).

## Limitações

- Teste mostra que há problemas, mas nunca prova que não há. "Nenhum problema encontrado" quer dizer que nada foi achado pelas verificações que existem aqui.
- O `backend` roda os testes que o projeto já tem. Se o projeto não tem testes, isso é reportado como problema.
- O `frontend` faz verificações básicas de página. Ele não conhece as regras do seu negócio.
- Os fluxos cobrem passos simples numa página só. Ainda não alcançam elementos dentro de quadros embutidos (iframes), nem conferem valores, e cada fluxo para no primeiro passo que falha.
- A análise de Dockerfile cobre cinco regras comuns, e não substitui ferramentas completas como o hadolint.
- Os guias do catálogo cobrem os erros mais comuns. Erros fora dele aparecem sem guia até alguém registrar um.
- O `qa-fluxo` só enxerga a página como ela aparece ao abrir: campos que surgem depois de uma ação, ou que estão dentro de quadros embutidos (iframes), não entram no rascunho.

## Desenvolvimento

Instale as dependências de desenvolvimento e rode os testes:

```powershell
python -m pip install -r requirements-dev.txt
pytest          # roda os testes
ruff check .    # confere o estilo do código
```

O GitHub Actions roda os dois a cada envio de código, e depois a própria plataforma analisa o seu código (`qa . --modulos code_quality,security`).