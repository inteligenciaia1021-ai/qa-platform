from qa_platform.core.qa import ResultadoModulo, codigo_saida, executar_tudo
from qa_platform.knowledge.store import Store
from qa_platform.modules.base import Falha

NOMES = ["code_quality", "backend", "frontend", "security", "deploy"]


class Limpo:
    def rodar(self, caminho):
        return []


class ComFalhas:
    def rodar(self, caminho):
        return [
            Falha("x", "Erro na linha 1", "a.py", 1),
            Falha("x", "Erro na linha 2", "b.py", 2),
        ]


class Quebrado:
    def rodar(self, caminho):
        raise RuntimeError("ferramenta não instalada")


def _fabricas(classe):
    return {nome: classe for nome in NOMES}


def _status(resultados):
    return {r.nome: r.status for r in resultados}


def _projeto_python(pasta):
    (pasta / "app.py").write_text("x = 1\n", encoding="utf-8")
    return str(pasta)


def test_roda_o_que_se_aplica_e_pula_o_resto(tmp_path):
    store = Store(":memory:")
    resultados = executar_tudo(store, _projeto_python(tmp_path), fabricas=_fabricas(Limpo))
    assert _status(resultados) == {
        "code_quality": "ok",
        "backend": "ok",
        "frontend": "pulado",
        "security": "ok",
        "deploy": "pulado",
    }
    store.fechar()


def test_pasta_vazia_pula_tudo_e_nao_conta_como_sucesso(tmp_path):
    store = Store(":memory:")
    resultados = executar_tudo(store, str(tmp_path), fabricas=_fabricas(Limpo))
    assert {r.status for r in resultados} == {"pulado"}
    assert all(r.detalhe for r in resultados)
    assert codigo_saida(resultados) == 2
    store.fechar()


def test_falhas_parecidas_viram_o_mesmo_problema(tmp_path):
    store = Store(":memory:")
    resultados = executar_tudo(
        store, _projeto_python(tmp_path), modulos=["code_quality"], fabricas=_fabricas(ComFalhas)
    )
    achados = resultados[0].achados
    assert resultados[0].status == "falhas"
    assert len(achados) == 2
    assert achados[0][1].fingerprint == achados[1][1].fingerprint
    store.fechar()


def test_modulo_que_quebra_nao_derruba_os_outros(tmp_path):
    store = Store(":memory:")
    fabricas = {**_fabricas(Limpo), "security": Quebrado}
    resultados = executar_tudo(store, _projeto_python(tmp_path), fabricas=fabricas)
    status = _status(resultados)
    assert status["security"] == "erro"
    assert status["code_quality"] == "ok"
    assert "ferramenta não instalada" in next(r for r in resultados if r.nome == "security").detalhe
    assert codigo_saida(resultados) == 2
    store.fechar()


def test_endereco_liga_frontend_e_deploy(tmp_path):
    store = Store(":memory:")
    resultados = executar_tudo(
        store, str(tmp_path), url="http://exemplo.local", fabricas=_fabricas(Limpo)
    )
    status = _status(resultados)
    assert status["frontend"] == "ok"
    assert status["deploy"] == "ok"
    assert status["code_quality"] == "pulado"
    store.fechar()


def test_dockerfile_liga_o_deploy(tmp_path):
    (tmp_path / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    store = Store(":memory:")
    resultados = executar_tudo(store, str(tmp_path), fabricas=_fabricas(Limpo))
    status = _status(resultados)
    assert status["deploy"] == "ok"
    assert status["backend"] == "pulado"
    store.fechar()


def test_filtro_de_modulos(tmp_path):
    store = Store(":memory:")
    resultados = executar_tudo(
        store, _projeto_python(tmp_path), modulos=["security"], fabricas=_fabricas(Limpo)
    )
    assert [r.nome for r in resultados] == ["security"]
    store.fechar()


def test_ignora_arquivos_do_venv(tmp_path):
    pasta = tmp_path / ".venv" / "lib"
    pasta.mkdir(parents=True)
    (pasta / "biblioteca.py").write_text("x = 1\n", encoding="utf-8")
    store = Store(":memory:")
    resultados = executar_tudo(
        store, str(tmp_path), modulos=["code_quality"], fabricas=_fabricas(Limpo)
    )
    assert resultados[0].status == "pulado"
    store.fechar()


def test_codigo_de_saida():
    def r(status):
        return ResultadoModulo("m", status)

    assert codigo_saida([r("ok"), r("pulado")]) == 0
    assert codigo_saida([r("ok"), r("falhas")]) == 1
    assert codigo_saida([r("falhas"), r("erro")]) == 2
    assert codigo_saida([r("pulado")]) == 2