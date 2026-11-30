import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from qa_platform.core.diagnostico import Diagnostico
from qa_platform.core.executor import executar
from qa_platform.knowledge.store import Store
from qa_platform.modules.backend import Backend
from qa_platform.modules.base import Falha
from qa_platform.modules.code_quality import CodeQuality
from qa_platform.modules.deploy import Deploy
from qa_platform.modules.frontend import Frontend
from qa_platform.modules.seguranca import Seguranca

MODULOS = {
    "code_quality": CodeQuality,
    "backend": Backend,
    "frontend": Frontend,
    "security": Seguranca,
    "deploy": Deploy,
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


def _eh_dockerfile(nome: str) -> bool:
    return nome == "Dockerfile" or nome.startswith("Dockerfile.") or nome.endswith(".Dockerfile")


# Cada função devolve (alvos, motivo_se_pulado).


def _alvos_python(projeto: Path, _url: str | None) -> tuple[list[str], str]:
    if _existe(projeto, _eh_python):
        return [str(projeto)], ""
    return [], "nenhum arquivo Python no projeto"


def _alvos_seguranca(projeto: Path, _url: str | None) -> tuple[list[str], str]:
    if (projeto / "requirements.txt").is_file() or _existe(projeto, _eh_python):
        return [str(projeto)], ""
    return [], "nenhum arquivo Python nem requirements.txt"


def _alvos_frontend(projeto: Path, url: str | None) -> tuple[list[str], str]:
    if url:
        return [url], ""
    if (projeto / "index.html").is_file():
        return [str(projeto)], ""
    return [], "sem index.html na pasta e sem endereço (use --url)"


def _alvos_deploy(projeto: Path, url: str | None) -> tuple[list[str], str]:
    alvos = [url] if url else []
    if _existe(projeto, _eh_dockerfile):
        alvos.append(str(projeto))
    if alvos:
        return alvos, ""
    return [], "sem Dockerfile e sem endereço (use --url)"


ALVOS = {
    "code_quality": _alvos_python,
    "backend": _alvos_python,
    "frontend": _alvos_frontend,
    "security": _alvos_seguranca,
    "deploy": _alvos_deploy,
}


def _rodar_modulo(store: Store, nome: str, fabrica: Callable, alvos: list[str]) -> ResultadoModulo:
    achados: list[tuple[Falha, Diagnostico]] = []
    try:
        for alvo in alvos:
            achados += executar(store, fabrica(), alvo)
    except (RuntimeError, OSError, ValueError) as erro:
        return ResultadoModulo(nome, "erro", str(erro), achados)
    return ResultadoModulo(nome, "falhas" if achados else "ok", "", achados)


def executar_tudo(
    store: Store,
    projeto: str,
    url: str | None = None,
    modulos: list[str] | None = None,
    fabricas: dict[str, Callable] | None = None,
) -> list[ResultadoModulo]:
    fabricas = fabricas or MODULOS
    base = Path(projeto)
    resultados = []
    for nome in modulos or list(fabricas):
        alvos, motivo = ALVOS[nome](base, url)
        if not alvos:
            resultados.append(ResultadoModulo(nome, "pulado", motivo))
            continue
        resultados.append(_rodar_modulo(store, nome, fabricas[nome], alvos))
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