from pathlib import Path


def para_relativo(arquivo: str | None, base: str) -> str | None:
    """Devolve o caminho relativo à pasta do projeto, com barras normais.

    Endereços da web e nomes de teste (arquivo::teste) não são caminhos de
    arquivo e ficam como vieram. O mesmo vale para o que não existe no disco
    ou fica fora do projeto.
    """
    if not arquivo or "://" in arquivo or "::" in arquivo:
        return arquivo
    try:
        caminho = Path(arquivo)
        if not caminho.exists():
            return arquivo
        return caminho.resolve().relative_to(Path(base).resolve()).as_posix()
    except (ValueError, OSError):
        return arquivo