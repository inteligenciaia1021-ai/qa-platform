from qa_platform.core.diagnostico import diagnosticar
from qa_platform.knowledge.catalogo_performance import (
    CATALOGO_PERFORMANCE,
    buscar_no_catalogo_performance,
)
from qa_platform.knowledge.store import Store

CAMPOS = (
    "o_que_aconteceu",
    "por_que",
    "como_resolver",
    "como_confirmar",
    "se_nao_funcionou",
)


def test_todos_os_playbooks_de_performance_estao_completos():
    for prefixo, playbook in CATALOGO_PERFORMANCE.items():
        for campo in CAMPOS:
            assert playbook.get(campo), f"{prefixo} sem {campo}"


def test_encontra_playbook_de_erros():
    achado = buscar_no_catalogo_performance("Erros sob carga: 3 de 50 requisições falharam (6%)")
    assert achado is not None
    assert "logs" in achado["como_resolver"]


def test_encontra_playbook_de_lentidao():
    achado = buscar_no_catalogo_performance("Resposta lenta sob carga: 95% das requisições")
    assert achado is not None


def test_mensagem_desconhecida_nao_tem_playbook():
    assert buscar_no_catalogo_performance("Outra coisa qualquer") is None


def test_guia_de_carga_tem_prioridade_sobre_o_de_deploy():
    store = Store(":memory:")
    mensagem = "Resposta lenta sob carga: 95% das requisições levaram até 3.2 s (limite 1 s)"
    d = diagnosticar(store, "performance", mensagem)
    assert "carga" in d.playbook["o_que_aconteceu"].lower()
    store.fechar()