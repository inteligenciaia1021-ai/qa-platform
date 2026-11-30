import argparse
from pathlib import Path

from qa_platform.core.exportador import exportar
from qa_platform.core.qa import MODULOS, codigo_saida, executar_tudo
from qa_platform.knowledge.store import Store
from qa_platform.reporters.resumo import formatar_resumo


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="qa_platform",
        description="Roda os módulos de qualidade em um projeto e registra os erros na memória.",
    )
    parser.add_argument("projeto", nargs="?", default=".", help="pasta do projeto (padrão: pasta atual)")
    parser.add_argument("--url", help="endereço de um site no ar (liga frontend, deploy e performance)")
    parser.add_argument(
        "--autorizo-carga",
        action="store_true",
        help="permite o teste de carga em endereço externo (use só em sites seus ou com permissão)",
    )
    parser.add_argument(
        "--modulos",
        help=f"módulos separados por vírgula (padrão: todos). Opções: {', '.join(MODULOS)}",
    )
    parser.add_argument("--contexto", default="contexto", help="pasta dos arquivos de contexto")
    parser.add_argument("--banco", default="knowledge.db", help="arquivo da memória de erros")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    if not Path(args.projeto).is_dir():
        print(f"Pasta não encontrada: {args.projeto}")
        return 2

    nomes = None
    if args.modulos:
        nomes = [n.strip() for n in args.modulos.split(",") if n.strip()]
        desconhecidos = [n for n in nomes if n not in MODULOS]
        if desconhecidos:
            opcoes = ", ".join(MODULOS)
            print(f"Módulo desconhecido: {', '.join(desconhecidos)}. Opções: {opcoes}")
            return 2

    store = Store(args.banco)
    try:
        resultados = executar_tudo(
            store, args.projeto, args.url, nomes, autorizar_carga=args.autorizo_carga
        )
        print(formatar_resumo(resultados))
        total = exportar(store, args.contexto)
        print(f"\nContexto atualizado: {total} erros registrados. Abra {args.contexto}/INDEX.md")
    finally:
        store.fechar()
    return codigo_saida(resultados)