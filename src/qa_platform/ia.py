import argparse
import json
import os
import sys
import urllib.error
import urllib.request

ENDERECO = "https://models.github.ai/inference/chat/completions"
MODELO_PADRAO = "openai/gpt-4.1"
TIMEOUT = 120


class IAIndisponivelError(RuntimeError):
    """A IA não pôde responder. A mensagem explica o motivo em linguagem simples."""


def _modelo(modelo: str | None) -> str:
    return modelo or os.environ.get("QA_MODELO") or MODELO_PADRAO


def _erro_http(erro: urllib.error.HTTPError, modelo: str) -> IAIndisponivelError:
    codigo = erro.code
    if codigo in (401, 403):
        return IAIndisponivelError(
            f"A IA recusou o acesso (HTTP {codigo}). No workflow, confira se há "
            "'models: read' em 'permissions' e se o GITHUB_TOKEN foi passado em 'env'."
        )
    if codigo == 429:
        espera = erro.headers.get("Retry-After") if erro.headers else None
        extra = f" O servidor pediu para esperar (Retry-After: {espera})." if espera else ""
        return IAIndisponivelError(
            f"O limite gratuito de uso da IA foi atingido (HTTP 429).{extra} "
            "Tente mais tarde ou escolha outro modelo com --modelo."
        )
    if codigo in (400, 404, 422):
        return IAIndisponivelError(
            f"A IA não aceitou o pedido (HTTP {codigo}). O modelo '{modelo}' pode ter "
            "o nome errado ou ter saído do ar. Escolha outro com --modelo ou com a "
            "variável QA_MODELO."
        )
    return IAIndisponivelError(f"A IA respondeu com erro (HTTP {codigo}).")


def perguntar(
    mensagens: list[dict],
    modelo: str | None = None,
    endereco: str = ENDERECO,
    timeout: int = TIMEOUT,
) -> str:
    """Envia as mensagens para a IA do GitHub Models e devolve o texto da resposta."""
    if not endereco.startswith("https://"):
        raise IAIndisponivelError("O endereço da IA precisa começar com https://")
    credencial = os.environ.get("GITHUB_TOKEN", "").strip()
    if not credencial:
        raise IAIndisponivelError(
            "GITHUB_TOKEN não encontrado. Esta função foi feita para rodar no "
            "GitHub Actions, onde o token já existe."
        )
    nome = _modelo(modelo)
    corpo = json.dumps({"model": nome, "messages": mensagens}).encode("utf-8")
    pedido = urllib.request.Request(
        endereco,
        data=corpo,
        method="POST",
        headers={
            "Authorization": f"Bearer {credencial}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:  # nosec B310 - endereço https
            dados = json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        raise _erro_http(erro, nome) from erro
    except (urllib.error.URLError, OSError) as erro:
        raise IAIndisponivelError(f"Não consegui falar com a IA: {erro}") from erro
    except ValueError as erro:
        raise IAIndisponivelError("A IA respondeu num formato que não consegui ler.") from erro
    try:
        texto = dados["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as erro:
        raise IAIndisponivelError("A IA respondeu num formato inesperado.") from erro
    if not texto:
        raise IAIndisponivelError("A IA devolveu uma resposta vazia.")
    return texto


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="qa-ia",
        description="Testa a conexão com a IA do GitHub Models (feito para rodar no GitHub Actions).",
    )
    parser.add_argument("--modelo", help=f"nome do modelo (padrão: {MODELO_PADRAO})")
    args = parser.parse_args(argv)
    mensagens = [{"role": "user", "content": "Responda apenas com a palavra: OK"}]
    try:
        resposta = perguntar(mensagens, args.modelo)
    except IAIndisponivelError as erro:
        print(erro)
        return 2
    print(f"Modelo: {_modelo(args.modelo)}")
    print(f"Resposta da IA: {resposta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())