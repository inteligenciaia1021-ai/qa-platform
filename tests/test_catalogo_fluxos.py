from qa_platform.core.diagnostico import diagnosticar
from qa_platform.knowledge.catalogo_fluxos import (
    CATALOGO_FLUXOS,
    buscar_no_catalogo_fluxos,
)
from qa_platform.knowledge.store import Store

CAMPOS = (
    "o_que_aconteceu",
    "por_que",
    "como_resolver",
    "como_confirmar",
    "se_nao_funcionou",
)

MENSAGENS = [
    "Fluxo com erro de escrita: comando desconhecido 'clique'",
    "Elemento não encontrado no fluxo: #x (passo: clicar)",
    "Texto esperado não apareceu no fluxo: Pedido feito",
    "Fluxo não abriu a página: HTTP 404 em /x",
    "Passo do fluxo falhou: clicar #x - algo",
    "Nenhum fluxo encontrado: crie um arquivo com extensão .fluxo",
]


def test_todos_os_playbooks_de_fluxos_estao_completos():
    for prefixo, playbook in CATALOGO_FLUXOS.items():
        for campo in CAMPOS:
            assert playbook.get(campo), f"{prefixo} sem {campo}"


def test_cada_mensagem_do_modulo_tem_guia():
    for mensagem in MENSAGENS:
        assert buscar_no_catalogo_fluxos(mensagem) is not None, mensagem


def test_mensagem_desconhecida_nao_tem_playbook():
    assert buscar_no_catalogo_fluxos("Outra coisa qualquer") is None


def test_diagnostico_usa_o_guia_de_fluxos():
    store = Store(":memory:")
    d = diagnosticar(store, "flows", "Texto esperado não apareceu no fluxo: Pedido feito")
    assert "texto" in d.playbook["o_que_aconteceu"].lower()
    store.fechar()