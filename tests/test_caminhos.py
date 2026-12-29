from pathlib import Path

from qa_platform.core.caminhos import para_relativo
from qa_platform.core.qa import executar_tudo
from qa_platform.knowledge.store import Store
from qa_platform.modules.base import Falha


def _arquivo(pasta, nome="app.py"):
    destino = pasta / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("x = 1\n", encoding="utf-8")
    return destino


def test_caminho_absoluto_vira_relativo(tmp_path):
    arquivo = _arquivo(tmp_path)
    assert para_relativo(str(arquivo), str(tmp_path)) == "app.py"


def test_subpastas_usam_barras_normais(tmp_path):
    arquivo = _arquivo(tmp_path, "src/pacote/app.py")
    assert para_relativo(str(arquivo), str(tmp_path)) == "src/pacote/app.py"


def test_caminho_relativo_ao_diretorio_atual(tmp_path, monkeypatch):
    _arquivo(tmp_path / "proj")
    (tmp_path / "trabalho").mkdir()
    monkeypatch.chdir(tmp_path / "trabalho")
    arquivo = str(Path("..") / "proj" / "app.py")
    assert para_relativo(arquivo, str(Path("..") / "proj")) == "app.py"


def test_enderecos_da_web_ficam_como_estao(tmp_path):
    assert para_relativo("http://127.0.0.1:8000/", str(tmp_path)) == "http://127.0.0.1:8000/"


def test_nome_de_teste_fica_como_esta(tmp_path):
    assert para_relativo("test_app::test_soma", str(tmp_path)) == "test_app::test_soma"


def test_caminho_que_nao_existe_fica_como_esta(tmp_path):
    assert para_relativo("nao_existe.py", str(tmp_path)) == "nao_existe.py"


def test_vazio_fica_como_esta(tmp_path):
    assert para_relativo(None, str(tmp_path)) is None
    assert para_relativo("", str(tmp_path)) == ""


def test_arquivo_fora_do_projeto_fica_como_esta(tmp_path):
    projeto = tmp_path / "proj"
    projeto.mkdir()
    fora = _arquivo(tmp_path / "outro")
    assert para_relativo(str(fora), str(projeto)) == str(fora)


def test_relatorio_mostra_caminho_relativo_ao_projeto(tmp_path):
    arquivo = _arquivo(tmp_path)

    class Modulo:
        def rodar(self, caminho):
            return [Falha("x", "Erro na linha 1", str(arquivo), 1)]

    store = Store(":memory:")
    resultados = executar_tudo(
        store, str(tmp_path), modulos=["code_quality"], fabricas={"code_quality": Modulo}
    )
    assert resultados[0].achados[0][0].arquivo == "app.py"
    store.fechar()