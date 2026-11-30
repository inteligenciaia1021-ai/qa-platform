from qa_platform.core.qa import executar_tudo
from qa_platform.knowledge.store import Store
from qa_platform.modules.base import Falha


class Marcador:
    """Módulo falso: devolve uma falha dizendo com que autorização foi criado."""

    def __init__(self, autorizado=False):
        self.autorizado = autorizado

    def rodar(self, caminho):
        return [Falha("performance", f"autorizado={self.autorizado}", caminho)]


def _rodar(tmp_path, url, autorizar=False):
    store = Store(":memory:")
    resultados = executar_tudo(
        store,
        str(tmp_path),
        url=url,
        modulos=["performance"],
        fabricas={"performance": Marcador},
        autorizar_carga=autorizar,
    )
    store.fechar()
    return resultados[0]


def test_sem_endereco_pula(tmp_path):
    resultado = _rodar(tmp_path, None)
    assert resultado.status == "pulado"
    assert "--url" in resultado.detalhe


def test_endereco_externo_sem_autorizacao_pula(tmp_path):
    resultado = _rodar(tmp_path, "https://exemplo.com")
    assert resultado.status == "pulado"
    assert "--autorizo-carga" in resultado.detalhe


def test_endereco_externo_com_autorizacao_roda(tmp_path):
    resultado = _rodar(tmp_path, "https://exemplo.com", autorizar=True)
    assert resultado.status == "falhas"
    assert resultado.achados[0][0].mensagem == "autorizado=True"


def test_endereco_local_roda_sem_autorizacao(tmp_path):
    resultado = _rodar(tmp_path, "http://127.0.0.1:8000/")
    assert resultado.status == "falhas"
    assert resultado.achados[0][0].mensagem == "autorizado=False"