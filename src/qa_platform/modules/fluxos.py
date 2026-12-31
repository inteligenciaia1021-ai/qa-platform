import os
from dataclasses import dataclass
from pathlib import Path

from qa_platform.modules.base import Falha
from qa_platform.modules.frontend import _servir

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright
except ImportError:  # Playwright ainda não instalado
    PlaywrightError = Exception
    PlaywrightTimeout = TimeoutError
    sync_playwright = None

NOME = "flows"
EXTENSAO = ".fluxo"
TIMEOUT_MS = 5000
COMANDOS = "abrir, preencher, clicar, esperar_texto, esperar_elemento"
_IGNORAR = {".venv", "node_modules", ".git", "__pycache__"}


@dataclass
class Passo:
    linha: int
    comando: str
    args: tuple[str, ...]


@dataclass
class Fluxo:
    arquivo: str
    nome: str
    passos: list[Passo]


class _FalhaDoFluxo(Exception):
    """Falha já descrita em linguagem simples."""


# ---------- leitura do arquivo .fluxo ----------


def _passo(numero: int, comando: str, resto: str) -> tuple[Passo | None, str | None]:
    """Devolve (passo, None) se estiver certo, ou (None, descrição do erro)."""
    if comando == "abrir":
        if not resto:
            return None, "'abrir' precisa de um caminho (ex.: abrir /)"
        if "://" in resto:
            return None, (
                "'abrir' só aceita caminhos do próprio site (ex.: abrir /pagina), "
                "não endereços completos"
            )
        caminho = resto if resto.startswith("/") else "/" + resto
        return Passo(numero, comando, (caminho,)), None
    if comando == "preencher":
        partes = resto.split(None, 1)
        if len(partes) < 2:
            return None, (
                "'preencher' precisa de um seletor e de um valor "
                "(ex.: preencher #email ana@exemplo.com)"
            )
        return Passo(numero, comando, (partes[0], partes[1])), None
    if comando in ("clicar", "esperar_elemento", "esperar_texto"):
        if not resto:
            return None, f"'{comando}' precisa de um argumento"
        return Passo(numero, comando, (resto,)), None
    return None, f"comando desconhecido '{comando}'. Use: {COMANDOS}"


def interpretar(texto: str, arquivo: str) -> tuple[Fluxo, list[tuple[int, str]]]:
    """Lê o texto de um fluxo. Devolve o fluxo e a lista de erros (linha, descrição)."""
    nome = Path(arquivo).stem
    passos: list[Passo] = []
    erros: list[tuple[int, str]] = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        limpa = linha.strip()
        if not limpa or limpa.startswith("#"):
            continue
        partes = limpa.split(None, 1)
        comando = partes[0].lower()
        resto = partes[1].strip() if len(partes) > 1 else ""
        if comando == "fluxo":
            if resto:
                nome = resto
            else:
                erros.append((numero, "'fluxo' precisa de um nome"))
            continue
        passo, erro = _passo(numero, comando, resto)
        if erro:
            erros.append((numero, erro))
        else:
            passos.append(passo)
    if not erros:
        if not passos:
            erros.append((1, "o fluxo não tem nenhum passo"))
        elif passos[0].comando != "abrir":
            erros.append((passos[0].linha, "o fluxo deve começar com 'abrir'"))
    return Fluxo(arquivo, nome, passos), erros


def achar_fluxos(pasta: str) -> list[Path]:
    achados = []
    for raiz, subpastas, arquivos in os.walk(pasta):
        subpastas[:] = [p for p in subpastas if p not in _IGNORAR]
        achados += [Path(raiz) / n for n in arquivos if n.endswith(EXTENSAO)]
    return sorted(achados)


def _ler_fluxos(arquivos: list[Path]) -> tuple[list[Falha], list[Fluxo]]:
    falhas: list[Falha] = []
    fluxos: list[Fluxo] = []
    for arquivo in arquivos:
        texto = arquivo.read_text(encoding="utf-8-sig", errors="replace")
        fluxo, erros = interpretar(texto, str(arquivo))
        for linha, detalhe in erros:
            mensagem = f"Fluxo com erro de escrita: {detalhe}"
            falhas.append(Falha(NOME, mensagem, str(arquivo), linha))
        if not erros:
            fluxos.append(fluxo)
    return falhas, fluxos


# ---------- execução no navegador ----------


def _primeira_linha(erro: Exception) -> str:
    linhas = str(erro).splitlines()
    return linhas[0] if linhas else type(erro).__name__


def _executar_passo(pagina, passo: Passo, base: str) -> None:
    if passo.comando == "abrir":
        resposta = pagina.goto(base.rstrip("/") + passo.args[0], wait_until="load")
        if resposta is not None and resposta.status >= 400:
            raise _FalhaDoFluxo(
                f"Fluxo não abriu a página: HTTP {resposta.status} em {passo.args[0]}"
            )
    elif passo.comando == "preencher":
        pagina.fill(passo.args[0], passo.args[1])
    elif passo.comando == "clicar":
        pagina.click(passo.args[0])
    elif passo.comando == "esperar_elemento":
        pagina.wait_for_selector(passo.args[0], state="visible")
    elif passo.comando == "esperar_texto":
        pagina.get_by_text(passo.args[0]).first.wait_for(state="visible")


def _mensagem(passo: Passo, erro: Exception) -> str:
    """Descreve a falha sem nunca incluir o valor digitado em um campo."""
    if isinstance(erro, _FalhaDoFluxo):
        return str(erro)
    if passo.comando == "abrir":
        return f"Fluxo não abriu a página: {_primeira_linha(erro)}"
    if isinstance(erro, PlaywrightTimeout):
        if passo.comando == "esperar_texto":
            return f"Texto esperado não apareceu no fluxo: {passo.args[0]}"
        return f"Elemento não encontrado no fluxo: {passo.args[0]} (passo: {passo.comando})"
    if passo.comando == "preencher":
        return f"Passo do fluxo falhou: preencher {passo.args[0]}"
    return f"Passo do fluxo falhou: {passo.comando} - {_primeira_linha(erro)}"


class Fluxos:
    nome = NOME

    def __init__(self, pasta: str = ".", timeout_ms: int = TIMEOUT_MS):
        self.pasta = pasta
        self.timeout_ms = timeout_ms

    def rodar(self, caminho: str) -> list[Falha]:
        arquivos = achar_fluxos(self.pasta)
        if not arquivos:
            mensagem = "Nenhum fluxo encontrado: crie um arquivo com extensão .fluxo"
            return [Falha(NOME, mensagem, self.pasta)]
        falhas, fluxos = _ler_fluxos(arquivos)
        if not fluxos:
            return falhas
        if Path(caminho).is_dir():
            with _servir(caminho) as base:
                return falhas + self._executar(base, fluxos)
        return falhas + self._executar(caminho, fluxos)

    def _executar(self, base: str, fluxos: list[Fluxo]) -> list[Falha]:
        if sync_playwright is None:
            raise RuntimeError(
                "Playwright não está instalado. Rode: pip install playwright "
                "e depois: playwright install chromium"
            )
        falhas = []
        with sync_playwright() as p:
            try:
                navegador = p.chromium.launch()
            except PlaywrightError as erro:
                raise RuntimeError(
                    "Não foi possível abrir o navegador de teste. "
                    "Rode: playwright install chromium"
                ) from erro
            try:
                for fluxo in fluxos:
                    falha = self._executar_fluxo(navegador, fluxo, base)
                    if falha is not None:
                        falhas.append(falha)
            finally:
                navegador.close()
        return falhas

    def _executar_fluxo(self, navegador, fluxo: Fluxo, base: str) -> Falha | None:
        contexto = navegador.new_context()
        try:
            pagina = contexto.new_page()
            pagina.set_default_timeout(self.timeout_ms)
            for passo in fluxo.passos:
                try:
                    _executar_passo(pagina, passo, base)
                except (PlaywrightError, _FalhaDoFluxo) as erro:
                    return Falha(NOME, _mensagem(passo, erro), fluxo.arquivo, passo.linha)
        finally:
            contexto.close()
        return None