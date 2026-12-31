import json
import urllib.error

import pytest

from qa_platform import ia

MENSAGENS = [{"role": "user", "content": "oi"}]


class _Resposta:
    def __init__(self, dados=None, bruto=None):
        self._bytes = bruto if bruto is not None else json.dumps(dados).encode("utf-8")
        self.status = 200
        self.url = ia.ENDERECO
        self.headers = {"Content-Type": "application/json"}

    def read(self):
        return self._bytes

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _simular(monkeypatch, resultado):
    chamadas = []

    def falso(pedido, timeout=None):
        chamadas.append(pedido)
        if isinstance(resultado, Exception):
            raise resultado
        return resultado

    monkeypatch.setattr(ia.urllib.request, "urlopen", falso)
    return chamadas


def _ok(texto="OK"):
    return _Resposta({"choices": [{"message": {"content": texto}}]})


def _http(codigo, cabecalhos=None):
    return urllib.error.HTTPError("https://exemplo", codigo, "erro", cabecalhos or {}, None)


@pytest.fixture(autouse=True)
def _ambiente(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "token-secreto")
    monkeypatch.delenv("QA_MODELO", raising=False)


def test_devolve_o_texto_e_envia_o_pedido_certo(monkeypatch):
    chamadas = _simular(monkeypatch, _ok("  OK  "))
    assert ia.perguntar(MENSAGENS) == "OK"
    pedido = chamadas[0]
    assert pedido.get_header("Authorization") == "Bearer token-secreto"
    assert json.loads(pedido.data)["model"] == ia.MODELO_PADRAO
    assert json.loads(pedido.data)["messages"] == MENSAGENS


def test_modelo_pode_vir_da_variavel_de_ambiente(monkeypatch):
    monkeypatch.setenv("QA_MODELO", "outro/modelo")
    chamadas = _simular(monkeypatch, _ok())
    ia.perguntar(MENSAGENS)
    assert json.loads(chamadas[0].data)["model"] == "outro/modelo"


def test_sem_token_explica_o_que_fazer(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    with pytest.raises(ia.IAIndisponivelError, match="GITHUB_TOKEN"):
        ia.perguntar(MENSAGENS)


@pytest.mark.parametrize(
    ("codigo", "trecho"),
    [
        (401, "models: read"),
        (403, "models: read"),
        (429, "limite"),
        (404, ia.MODELO_PADRAO),
        (500, "HTTP 500"),
    ],
)
def test_erros_http_explicam_o_motivo(monkeypatch, codigo, trecho):
    _simular(monkeypatch, _http(codigo))
    with pytest.raises(ia.IAIndisponivelError) as erro:
        ia.perguntar(MENSAGENS)
    assert trecho in str(erro.value)


def test_limite_mostra_quanto_esperar(monkeypatch):
    _simular(monkeypatch, _http(429, {"Retry-After": "30"}))
    with pytest.raises(ia.IAIndisponivelError) as erro:
        ia.perguntar(MENSAGENS)
    assert "30" in str(erro.value)


def test_rede_fora_do_ar(monkeypatch):
    _simular(monkeypatch, urllib.error.URLError("sem internet"))
    with pytest.raises(ia.IAIndisponivelError, match="Não consegui falar"):
        ia.perguntar(MENSAGENS)


@pytest.mark.parametrize(
    "dados",
    [{"choices": []}, {"choices": [{"message": {"content": None}}]}],
)
def test_resposta_em_formato_inesperado(monkeypatch, dados):
    _simular(monkeypatch, _Resposta(dados))
    with pytest.raises(ia.IAIndisponivelError, match="formato inesperado"):
        ia.perguntar(MENSAGENS)


def test_resposta_vazia(monkeypatch):
    _simular(monkeypatch, _ok("   "))
    with pytest.raises(ia.IAIndisponivelError, match="vazia"):
        ia.perguntar(MENSAGENS)


def test_endereco_sem_https_e_recusado():
    with pytest.raises(ia.IAIndisponivelError, match="https"):
        ia.perguntar(MENSAGENS, endereco="http://exemplo.com")


def test_token_nunca_aparece_nas_mensagens(monkeypatch):
    for codigo in (401, 403, 429, 404, 500):
        _simular(monkeypatch, _http(codigo))
        with pytest.raises(ia.IAIndisponivelError) as erro:
            ia.perguntar(MENSAGENS)
        assert "token-secreto" not in str(erro.value)


def test_main_sem_token(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_TOKEN")
    assert ia.main([]) == 2
    assert "GITHUB_TOKEN" in capsys.readouterr().out


def test_main_com_sucesso(monkeypatch, capsys):
    _simular(monkeypatch, _ok("OK"))
    assert ia.main([]) == 0
    saida = capsys.readouterr().out
    assert "Resposta da IA: OK" in saida
    assert ia.MODELO_PADRAO in saida


def test_resposta_que_nao_e_json_mostra_o_que_veio(monkeypatch):
    _simular(monkeypatch, _Resposta(bruto=b"<html>Pagina de erro</html>"))
    with pytest.raises(ia.IAIndisponivelError) as erro:
        ia.perguntar(MENSAGENS)
    mensagem = str(erro.value)
    assert "HTTP 200" in mensagem
    assert "Pagina de erro" in mensagem


def test_resposta_com_bytes_invalidos(monkeypatch):
    _simular(monkeypatch, _Resposta(bruto=b"\xff\xfe"))
    with pytest.raises(ia.IAIndisponivelError, match="formato que não consegui ler"):
        ia.perguntar(MENSAGENS)


def test_trecho_da_resposta_nao_vaza_o_token(monkeypatch):
    _simular(monkeypatch, _Resposta(bruto=b"erro com token-secreto no meio"))
    with pytest.raises(ia.IAIndisponivelError) as erro:
        ia.perguntar(MENSAGENS)
    assert "token-secreto" not in str(erro.value)