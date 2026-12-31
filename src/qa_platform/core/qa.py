import functools
import os
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path

from qa_platform.core.caminhos import para_relativo
from qa_platform.core.diagnostico import Diagnostico
from qa_platform.core.executor import executar
from qa_platform.knowledge.store import Store
from qa_platform.modules.backend import Backend
from qa_platform.modules.base import Falha
from qa_platform.modules.code_quality import CodeQuality
from qa_platform.modules.deploy import Deploy
from qa_platform.modules.fluxos import Fluxos
from qa_platform.modules.frontend import Frontend
from qa_platform.modules.performance import Performance, eh_local
from qa_platform.modules.seguranca import Seguranca

MODULOS = {
    "code_quality": CodeQuality,
    "backend": Backend,
    "frontend": Frontend,
    "flows": Fluxos,
    "security": Seguranca,
    "deploy": Deploy,
    "performance": Performance,
}

_IGNORAR = {".venv", "node_modules", ".git", "__pycache__"}


@dataclass
class ResultadoModulo:
    nome: str
    status: str  # "ok", "falhas", "pulado" ou "erro"
    detalhe: str = ""
    achados: list[tuple[Falha, Diagnostico]] = field(default_factory=list)


def _existe(projeto: Path, quer: Callable[[str], bool]) -> bool:
    for _raiz, subpastas, arquivos in os.walk(projeto):
        subpastas[:] = [p for p in subpastas if p not in _IGNORAR]
        if any(quer(nome) for nome in arquivos):
            return True
    return False


def _eh_python(nome: str) -> bool:
    return nome.endswith(".py")


def _eh_fluxo(nome: str) -> bool:
    return nome.endswith(".fluxo")


def _eh_dockerfile(nome: str) -> bool:
    return nome == "Dockerfile" or nome.startswith("Dockerfile.") or nome.endswith(".Dockerfile")


# Cada função devolve (alvos, motivo_se_pulado).


def _alvos_python(projeto: Path, _url: str | None, _autorizado: bool) -> tuple[list[str], str]:
    if _existe(projeto, _eh_python):
        return [str(projeto)], ""
    return [], "nenhum arquivo Python no projeto"


def _alvos_seguranca(
    projeto: Path, _url: str | None, _autorizado: bool
) -> tuple[list[str], str]:
    if (projeto / "requirements.txt").is_file() or _existe(projeto, _eh_python):
        return [str(projeto)], ""
    return [], "nenhum arquivo Python nem requirements.txt"


def _alvos_frontend(projeto: Path, url: str | None, _autorizado: bool) -> tuple[list[str], str]:
    if url:
        return [url], ""
    if (projeto / "index.html").is_file():
        return [str(projeto)], ""
    return [], "sem index.html na pasta e sem endereço (use --url)"


def _alvos_flows(projeto: Path, url: str | None, _autorizado: bool) -> tuple[list[str], str]:
    if not _existe(projeto, _eh_fluxo):
        return [], "nenhum arquivo .fluxo no projeto"
    if url:
        return [url], ""
    if (projeto / "index.html").is_file():
        return [str(projeto)], ""
    return [], "sem index.html na pasta e sem endereço (use --url)"


def _alvos_deploy(projeto: Path, url: str | None, _autorizado: bool) -> tuple[list[str], str]:
    alvos = [url] if url else []
    if _existe(projeto, _eh_dockerfile):
        alvos.append(str(projeto))
    if alvos:
        return alvos, ""
    return [], "sem Dockerfile e sem endereço (use --url)"


def _alvos_performance(
    _projeto: Path, url: str | None, autorizado: bool
) -> tuple[list[str], str]:
    if not url:
        return [], "sem endereço (use --url)"
    if not autorizado and not eh_local(url):
        return [], "endereço externo: o teste de carga só roda com --autorizo-carga"
    return [url], ""


ALVOS = {
    "code_quality": _alvos_python,
    "backend": _alvos_python,
    "frontend": _alvos_frontend,
    "flows": _alvos_flows,
    "security": _alvos_seguranca,
    "deploy": _alvos_deploy,
    "performance": _alvos_performance,
}


def _rodar_modulo(
    store: Store, nome: str, fabrica: Callable, alvos: list[str], base: str
) -> ResultadoModulo:
    achados: list[tuple[Falha, Diagnostico]] = []
    try:
        for alvo in alvos:
            for falha, diagnostico in executar(store, fabrica(), alvo):
                arquivo = para_relativo(falha.arquivo, base)
                achados.append((replace(falha, arquivo=arquivo), diagnostico))
    except (RuntimeError, OSError, ValueError) as erro:
        return ResultadoModulo(nome, "erro", str(erro), achados)
    return ResultadoModulo(nome, "falhas" if achados else "ok", "", achados)


def executar_tudo(
    store: Store,
    projeto: str,
    url: str | None = None,
    modulos: list[str] | None = None,
    fabricas: dict[str, Callable] | None = None,
    autorizar_carga: bool = False,
) -> list[ResultadoModulo]:
    fabricas = fabricas or MODULOS
    base = Path(projeto)
    resultados = []
    for nome in modulos or list(fabricas):
        alvos, motivo = ALVOS[nome](base, url, autorizar_carga)
        if not alvos:
            resultados.append(ResultadoModulo(nome, "pulado", motivo))
            continue
        fabrica = fabricas[nome]
        if nome == "performance":
            fabrica = functools.partial(fabrica, autorizado=autorizar_carga)
        elif nome == "flows":
            fabrica = functools.partial(fabrica, pasta=projeto)
        resultados.append(_rodar_modulo(store, nome, fabrica, alvos, projeto))
    return resultados


def codigo_saida(resultados: list[ResultadoModulo]) -> int:
    status = {r.status for r in resultados}
    if "erro" in status:
        return 2
    if "falhas" in status:
        return 1
    if "ok" not in status:
        return 2  # nada rodou: não pode parecer sucesso
    return 0