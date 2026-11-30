from qa_platform.core.diagnostico import Diagnostico
from qa_platform.core.qa import ResultadoModulo
from qa_platform.modules.base import Falha
from qa_platform.reporters.texto import formatar


def _agrupar(achados: list[tuple[Falha, Diagnostico]]) -> list[list[tuple[Falha, Diagnostico]]]:
    grupos: dict[str, list[tuple[Falha, Diagnostico]]] = {}
    for falha, diagnostico in achados:
        grupos.setdefault(diagnostico.fingerprint, []).append((falha, diagnostico))
    return list(grupos.values())


def _onde(grupo: list[tuple[Falha, Diagnostico]], limite: int = 5) -> str:
    locais = []
    for falha, _ in grupo:
        if falha.arquivo:
            locais.append(f"{falha.arquivo}:{falha.linha}" if falha.linha else falha.arquivo)
    unicos = list(dict.fromkeys(locais))
    texto = ", ".join(unicos[:limite])
    extra = len(unicos) - limite
    return texto + (f" (e mais {extra})" if extra > 0 else "")


def _linha_resumo(r: ResultadoModulo) -> str:
    if r.status == "ok":
        texto = "OK"
    elif r.status == "falhas":
        texto = f"{len(r.achados)} ocorrência(s), {len(_agrupar(r.achados))} tipo(s) de problema"
    elif r.status == "pulado":
        texto = f"PULADO ({r.detalhe})"
    else:
        texto = f"NÃO RODOU ({r.detalhe})"
    return f"  {r.nome:<13} {texto}"


def _detalhes(r: ResultadoModulo) -> str:
    linhas = [f"\n=== {r.nome} ==="]
    for grupo in _agrupar(r.achados):
        primeira = grupo[0][0]
        linhas += ["", " ".join(primeira.mensagem.split())]
        if len(grupo) > 1:
            linhas.append(f"Apareceu {len(grupo)} vezes nesta análise.")
        onde = _onde(grupo)
        if onde:
            linhas.append(f"Onde: {onde}")
        linhas.append(formatar(grupo[-1][1]))
    return "\n".join(linhas)


def veredito(resultados: list[ResultadoModulo]) -> str:
    erros = [r for r in resultados if r.status == "erro"]
    falhas = [r for r in resultados if r.status == "falhas"]
    rodaram = [r for r in resultados if r.status in ("ok", "falhas")]
    pulados = [r for r in resultados if r.status == "pulado"]
    if erros:
        return f"ATENÇÃO: {len(erros)} módulo(s) não rodaram por erro. O resultado está incompleto."
    if not rodaram:
        return "Nada foi verificado: nenhum módulo se aplicava a este projeto."
    if falhas:
        total = sum(len(_agrupar(r.achados)) for r in falhas)
        return f"Foram encontrados {total} tipo(s) de problema."
    if pulados:
        return (
            f"Nenhum problema encontrado nos {len(rodaram)} módulo(s) que rodaram "
            f"({len(pulados)} pulado(s))."
        )
    return "Nenhum problema encontrado."


def formatar_resumo(resultados: list[ResultadoModulo]) -> str:
    partes = ["RESUMO", *(_linha_resumo(r) for r in resultados)]
    partes += [_detalhes(r) for r in resultados if r.achados]
    partes += ["", veredito(resultados)]
    return "\n".join(partes)