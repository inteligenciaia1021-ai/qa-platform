from qa_platform.core.qa import ResultadoModulo, executar_tudo
from qa_platform.knowledge.store import Store
from qa_platform.modules.base import Falha
from qa_platform.reporters.resumo import formatar_resumo, veredito


class ComFalhas:
    def rodar(self, caminho):
        return [
            Falha("x", "Erro na linha 1", "a.py", 1),
            Falha("x", "Erro na linha 2", "b.py", 2),
        ]


def _r(status, detalhe=""):
    return ResultadoModulo("modulo", status, detalhe)


def test_falhas_iguais_aparecem_agrupadas_com_um_guia(tmp_path):
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    store = Store(":memory:")
    resultados = executar_tudo(
        store, str(tmp_path), modulos=["code_quality"], fabricas={"code_quality": ComFalhas}
    )
    texto = formatar_resumo(resultados)
    assert "2 ocorrência(s), 1 tipo(s) de problema" in texto
    assert "Apareceu 2 vezes nesta análise." in texto
    assert "a.py:1" in texto
    assert "b.py:2" in texto
    assert texto.count("Ainda não existe") == 1
    store.fechar()


def test_resumo_mostra_o_motivo_de_cada_pulo():
    texto = formatar_resumo([_r("pulado", "sem Dockerfile e sem endereço")])
    assert "PULADO (sem Dockerfile e sem endereço)" in texto


def test_veredito_com_erro_avisa_que_esta_incompleto():
    assert "incompleto" in veredito([_r("ok"), _r("erro", "falhou")])


def test_veredito_quando_nada_rodou():
    assert veredito([_r("pulado")]).startswith("Nada foi verificado")


def test_veredito_com_pulados_nao_diz_que_esta_tudo_limpo():
    texto = veredito([_r("ok"), _r("pulado")])
    assert "1 módulo(s) que rodaram" in texto
    assert "1 pulado(s)" in texto


def test_veredito_tudo_certo():
    assert veredito([_r("ok"), _r("ok")]) == "Nenhum problema encontrado."