import argparse
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from qa_platform.modules.frontend import _servir

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright
except ImportError:  # Playwright ainda não instalado
    PlaywrightError = Exception
    sync_playwright = None

_IDENTIFICADOR = re.compile(r"^[A-Za-z][\w-]*$")
TIPOS_TEXTO = {"", "text", "email", "search", "tel", "url", "number", "date", "time"}
TIPOS_BOTAO = {"submit", "button"}
EXEMPLOS = {
    "email": "ana@exemplo.com",
    "tel": "11999999999",
    "number": "1",
    "date": "2026-01-15",
    "time": "10:00",
    "url": "https://exemplo.com",
}
VALOR_PADRAO = "texto de exemplo"

_JS_ELEMENTOS = """els => els.map(e => ({
  tag: e.tagName.toLowerCase(),
  tipo: (e.getAttribute('type') || '').toLowerCase(),
  id: e.id || '',
  nome: e.getAttribute('name') || '',
  texto: (e.tagName.toLowerCase() === 'input' ? (e.value || '') : (e.innerText || '')).trim(),
  rotulo: e.getAttribute('placeholder') || e.getAttribute('aria-label') || '',
  visivel: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length),
  desativado: !!e.disabled
}))"""


@dataclass
class Rascunho:
    campos: list[str] = field(default_factory=list)
    botoes: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


# ---------- decisão (sem navegador) ----------


def _rotulo(el: dict) -> str:
    return el["rotulo"] or el["nome"] or el["id"] or el["texto"] or el["tag"]


def _candidatos(el: dict, com_texto: bool) -> list[str]:
    candidatos = []
    if _IDENTIFICADOR.match(el["id"]):
        candidatos.append(f"#{el['id']}")
    if _IDENTIFICADOR.match(el["nome"]):
        candidatos.append(f'[name="{el["nome"]}"]')
    if com_texto and el["texto"]:
        candidatos.append(f"text={el['texto'].splitlines()[0].strip()}")
    return candidatos


def _escolher(candidatos: list[str], contagem: Callable[[str], int]) -> str | None:
    for candidato in candidatos:
        if contagem(candidato) == 1:
            return candidato
    return None


def descrever(elementos: list[dict], contagem: Callable[[str], int]) -> Rascunho:
    """Transforma os elementos da página em linhas de fluxo e avisos.

    `contagem` diz quantos elementos da página um seletor encontra: só
    seletores que apontam para exatamente um elemento são usados.
    """
    rascunho = Rascunho()
    for el in elementos:
        if not el["visivel"] or el["desativado"] or el["tipo"] == "hidden":
            continue
        rotulo = _rotulo(el)
        tag, tipo = el["tag"], el["tipo"]
        if tag == "button" or (tag == "input" and tipo in TIPOS_BOTAO):
            seletor = _escolher(_candidatos(el, com_texto=True), contagem)
            if seletor:
                rascunho.botoes.append(f"clicar {seletor}")
            else:
                rascunho.avisos.append(
                    f'botão "{rotulo}" sem id nem name únicos na página: '
                    "peça a quem desenvolve para adicionar um id"
                )
        elif tipo == "password":
            rascunho.avisos.append(
                f'campo de senha "{rotulo}" não foi preenchido: '
                "nunca coloque senha real num arquivo .fluxo"
            )
        elif tag == "textarea" or (tag == "input" and tipo in TIPOS_TEXTO):
            seletor = _escolher(_candidatos(el, com_texto=False), contagem)
            if seletor:
                valor = EXEMPLOS.get(tipo, VALOR_PADRAO)
                rascunho.campos.append(f"preencher {seletor} {valor}")
            else:
                rascunho.avisos.append(
                    f'campo "{rotulo}" ({tipo or tag}) sem id nem name únicos na página: '
                    "peça a quem desenvolve para adicionar um id"
                )
        else:
            rascunho.avisos.append(
                f'campo "{rotulo}" ({tipo or tag}) ainda não é suportado nos fluxos'
            )
    return rascunho


def montar_texto(caminho: str, rascunho: Rascunho) -> str:
    linhas = [
        f"# Rascunho gerado automaticamente a partir de {caminho}",
        "# REVISE antes de usar: troque os valores de exemplo e diga o que deve acontecer.",
        "# Sem uma linha esperar_texto, o fluxo só confere que os elementos existem.",
        f"fluxo Rascunho de {caminho}",
        f"abrir {caminho}",
    ]
    linhas += [f"# AVISO: {aviso}" for aviso in rascunho.avisos]
    linhas += rascunho.campos
    if rascunho.botoes:
        linhas.append(rascunho.botoes[0])
        linhas += [f"# outro botão: {botao}" for botao in rascunho.botoes[1:]]
    linhas.append("# esperar_texto TEXTO QUE DEVE APARECER DEPOIS  <- escreva o resultado esperado")
    return "\n".join(linhas) + "\n"


# ---------- leitura da página (com navegador) ----------


def coletar(base: str, caminho: str) -> Rascunho:
    if sync_playwright is None:
        raise RuntimeError(
            "Playwright não está instalado. Rode: pip install playwright "
            "e depois: playwright install chromium"
        )
    with sync_playwright() as p:
        try:
            navegador = p.chromium.launch()
        except PlaywrightError as erro:
            raise RuntimeError(
                "Não foi possível abrir o navegador de teste. "
                "Rode: playwright install chromium"
            ) from erro
        try:
            pagina = navegador.new_page()
            try:
                resposta = pagina.goto(base.rstrip("/") + caminho, wait_until="load")
            except PlaywrightError as erro:
                motivo = (str(erro).splitlines() or ["erro desconhecido"])[0]
                raise RuntimeError(f"Não consegui abrir a página: {motivo}") from erro
            if resposta is not None and resposta.status >= 400:
                raise RuntimeError(
                    f"A página respondeu com erro HTTP {resposta.status}: {caminho}"
                )
            pagina.wait_for_timeout(500)
            elementos = pagina.eval_on_selector_all(
                "input, textarea, select, button", _JS_ELEMENTOS
            )

            def contagem(seletor: str) -> int:
                try:
                    return pagina.locator(seletor).count()
                except PlaywrightError:
                    return 0

            return descrever(elementos, contagem)
        finally:
            navegador.close()


def gerar(alvo: str, caminho: str) -> Rascunho:
    if alvo.lower().startswith(("http://", "https://")):
        return coletar(alvo, caminho)
    if Path(alvo).is_dir():
        with _servir(alvo) as base:
            return coletar(base, caminho)
    raise RuntimeError("O alvo precisa ser uma pasta existente ou um endereço http(s)")


# ---------- comando ----------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="qa-fluxo",
        description="Gera um rascunho de arquivo .fluxo a partir dos campos e botões de uma página.",
    )
    parser.add_argument("alvo", help="pasta do site (com index.html) ou endereço (http://...)")
    parser.add_argument("--pagina", default="/", help="caminho da página dentro do site (padrão: /)")
    parser.add_argument(
        "--saida", help="arquivo .fluxo a criar (se não informar, o rascunho aparece na tela)"
    )
    args = parser.parse_args(argv)

    caminho = args.pagina if args.pagina.startswith("/") else "/" + args.pagina
    if "://" in caminho:
        print("--pagina só aceita caminhos do próprio site (ex.: /cadastro), não endereços completos")
        return 2
    saida = Path(args.saida) if args.saida else None
    if saida is not None:
        if saida.suffix != ".fluxo":
            print("O nome do arquivo de saída deve terminar em .fluxo")
            return 2
        if saida.exists():
            print(f"O arquivo {saida} já existe. Escolha outro nome para não sobrescrevê-lo.")
            return 2

    try:
        rascunho = gerar(args.alvo, caminho)
    except RuntimeError as erro:
        print(erro)
        return 2

    if not rascunho.campos and not rascunho.botoes:
        print("Não encontrei campos nem botões utilizáveis nesta página.")
        for aviso in rascunho.avisos:
            print(f"- {aviso}")
        return 1

    texto = montar_texto(caminho, rascunho)
    if saida is None:
        print(texto)
        return 0
    saida.write_text(texto, encoding="utf-8")
    print(f"Rascunho salvo em {saida}.")
    print("REVISE antes de usar: sem uma linha esperar_texto, o fluxo só confere que os elementos existem.")
    return 0