from qa_platform.core.qa import executar_tudo
from qa_platform.knowledge.store import Store
from qa_platform.modules.base import Falha


class Marcador:
    """Módulo falso: devolve uma falha dizendo com que pasta e alvo foi usado."""

    def __init__(self, pasta=None):
        self.pasta = pasta

    def rodar(self, caminho):
        return [Falha("flows", f"pasta={self.pasta} alvo={caminho}", caminho)]


def _rodar(tmp_path, url=None):
    store = Store(":memory:")
    resultados = executar_tudo(
        store,
        str(tmp_path),
        url=url,
        modulos=["flows"],
        fabricas={"flows": Marcador},
    )
    store.fechar()
    return resultados[0]


def _fluxo(pasta):
    (pasta / "pedido.fluxo").write_text("abrir /\n", encoding="utf-8")


def test_sem_arquivo_fluxo_pula(tmp_path):
    resultado = _rodar(tmp_path)
    assert resultado.status == "pulado"
    assert ".fluxo" in resultado.detalhe


def test_com_fluxo_mas_sem_site_pula(tmp_path):
    _fluxo(tmp_path)
    resultado = _rodar(tmp_path)
    assert resultado.status == "pulado"
    assert "--url" in resultado.detalhe


def test_com_fluxo_e_index_html_roda_na_pasta(tmp_path):
    _fluxo(tmp_path)
    (tmp_path / "index.html").write_text("<title>x</title>", encoding="utf-8")
    resultado = _rodar(tmp_path)
    assert resultado.status == "falhas"
    assert f"alvo={tmp_path}" in resultado.achados[0][0].mensagem


def test_com_fluxo_e_endereco_roda_no_endereco(tmp_path):
    _fluxo(tmp_path)
    resultado = _rodar(tmp_path, url="http://127.0.0.1:8000/")
    assert "alvo=http://127.0.0.1:8000/" in resultado.achados[0][0].mensagem


def test_o_modulo_recebe_a_pasta_do_projeto(tmp_path):
    _fluxo(tmp_path)
    resultado = _rodar(tmp_path, url="http://127.0.0.1:8000/")
    assert f"pasta={tmp_path}" in resultado.achados[0][0].mensagem