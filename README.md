# QA Platform

Plataforma de qualidade de software feita em Python. Ela roda várias verificações em um projeto (código, testes, site, segurança, servidor e carga), junta tudo em **um relatório só** e guarda cada erro numa **memória**. Para cada erro, a ferramenta mostra um **guia de solução em linguagem simples**, que serve até para quem não programa.

## O que ela verifica

| Módulo | O que faz | Ferramenta |
|---|---|---|
| `code_quality` | Procura problemas de estilo e erros simples no código Python | ruff |
| `backend` | Roda os testes do projeto e registra cada teste que falha | pytest |
| `frontend` | Abre a página num navegador e acha erros de JavaScript, arquivos que não carregam, página sem título e imagem sem texto alternativo | Playwright |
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
| `--url ENDEREÇO` | Testa um site que está no ar (liga frontend, deploy e performance) |
| `--modulos a,b` | Roda só alguns módulos. Nomes: code_quality, backend, frontend, security, deploy, performance |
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

### Códigos de saída

| Código | Significado |
|---|---|
| `0` | Tudo certo nos módulos que rodaram |
| `1` | Foram encontrados problemas |
| `2` | Algum módulo não rodou, ou nada foi verificado |

No PowerShell, o código do último comando fica em `$LASTEXITCODE`.

## A memória de erros

Cada erro encontrado é guardado no arquivo `knowledge.db`, com o número de vezes que aconteceu. Erros parecidos (que só mudam número de linha ou caminho de arquivo) são tratados como o mesmo erro.

A memória fica na pasta onde você roda o comando. Para usar sempre a mesma, rode sempre da mesma pasta ou indique o arquivo com `--banco`.

A cada execução, a pasta `contexto/` é atualizada com um arquivo `.md` por erro e um `INDEX.md` que lista todos. Cada arquivo traz os dados técnicos e o guia de solução. Para ler, abra o `contexto/INDEX.md`.

Os guias vêm de duas fontes, nesta ordem:
1. Os que você registrou (têm prioridade).
2. Os catálogos que já vêm com a ferramenta, para os erros mais comuns de cada módulo.

### Registrar uma solução

Quando um erro aparece como "Ainda não existe um