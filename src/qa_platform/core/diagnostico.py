from dataclasses import dataclass

from qa_platform.knowledge.catalogo import buscar_no_catalogo
from qa_platform.knowledge.catalogo_deploy import buscar_no_catalogo_deploy
from qa_platform.knowledge.catalogo_fluxos import buscar_no_catalogo_fluxos
from qa_platform.knowledge.catalogo_frontend import buscar_no_catalogo_frontend
from qa_platform.knowledge.catalogo_performance import buscar_no_catalogo_performance
from qa_platform.knowledge.catalogo_python import buscar_no_catalogo_python
from qa_platform.knowledge.catalogo_seguranca import buscar_no_catalogo_seguranca
from qa_platform.knowledge.fingerprint import gerar_fingerprint
from qa_platform.knowledge.store import Store


@dataclass
class Diagnostico:
    fingerprint: str
    ja_visto: bool
    ocorrencias: int
    playbook: dict | None


def procurar_playbook(store: Store, fingerprint: str, mensagem: str) -> dict | None:
    # Ordem de prioridade: banco (guia salvo por você), depois os catálogos.
    # O de performance vem antes do de deploy porque "Resposta lenta sob carga"
    # também começa com "Resposta lenta".
    return (
        store.buscar_playbook(fingerprint)
        or buscar_no_catalogo(mensagem)
        or buscar_no_catalogo_performance(mensagem)
        or buscar_no_catalogo_fluxos(mensagem)
        or buscar_no_catalogo_frontend(mensagem)
        or buscar_no_catalogo_seguranca(mensagem)
        or buscar_no_catalogo_deploy(mensagem)
        or buscar_no_catalogo_python(mensagem)
    )


def diagnosticar(
    store: Store, modulo: str, mensagem: str, stack: str | None = None
) -> Diagnostico:
    fingerprint = gerar_fingerprint(modulo, mensagem)
    ja_visto = store.registrar_bug(fingerprint, modulo, mensagem, stack)
    bug = store.buscar_bug(fingerprint)
    playbook = procurar_playbook(store, fingerprint, mensagem)
    return Diagnostico(
        fingerprint=fingerprint,
        ja_visto=ja_visto,
        ocorrencias=bug["ocorrencias"],
        playbook=playbook,
    )