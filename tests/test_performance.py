import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from qa_platform.modules.performance import Performance, avaliar, eh_local


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/lento":
            time.sleep(0.3)
        codigo = 500 if self.path == "/erro" else 200
        self.send_response(codigo)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


@pytest.fixture
def servidor():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_servidor_saudavel_nao_gera_falhas(servidor):
    assert Performance(usuarios=3, requisicoes=15).rodar(f"{servidor}/ok") == []


def test_erros_sob_carga_sao_reportados(servidor):
    falhas = Performance(usuarios=3, requisicoes=15).rodar(f"{servidor}/erro")
    assert len(falhas) == 1
    assert falhas[0].mensagem.startswith("Erros sob carga")
    assert "15 de 15" in falhas[0].mensagem


def test_resposta_lenta_sob_carga_e_reportada(servidor):
    falhas = Performance(usuarios=2, requisicoes=6, limite_p95=0.1).rodar(f"{servidor}/lento")
    assert len(falhas) == 1
    assert falhas[0].mensagem.startswith("Resposta lenta sob carga")


def test_servidor_fora_do_ar_aparece_como_erros():
    falhas = Performance(usuarios=2, requisicoes=4).rodar("http://127.0.0.1:1/")
    assert len(falhas) == 1
    assert "4 de 4" in falhas[0].mensagem


def test_endereco_externo_exige_autorizacao():
    with pytest.raises(RuntimeError, match="autoriz"):
        Performance().rodar("http://exemplo.com/")


def test_exige_um_endereco():
    with pytest.raises(RuntimeError, match="endereço"):
        Performance().rodar("minha_pasta")


def test_tetos_de_seguranca():
    p = Performance(usuarios=9999, requisicoes=999999)
    assert p.usuarios == 50
    assert p.requisicoes == 1000


def test_reconhece_enderecos_locais():
    assert eh_local("http://localhost:8000")
    assert eh_local("http://127.0.0.1/")
    assert eh_local("http://[::1]:8000/")
    assert not eh_local("https://exemplo.com")
    assert not eh_local("http://127.0.0.1.exemplo.com/")


def test_avaliar_taxa_de_erros():
    resultados = [(0.1, True)] * 19 + [(0.1, False)]
    mensagens = avaliar(resultados, limite_p95=1.0, limite_erros=1.0)
    assert len(mensagens) == 1
    assert mensagens[0].startswith("Erros sob carga")


def test_avaliar_lentidao():
    mensagens = avaliar([(2.0, True)] * 10, limite_p95=1.0, limite_erros=1.0)
    assert len(mensagens) == 1
    assert mensagens[0].startswith("Resposta lenta sob carga")


def test_avaliar_ignora_o_tempo_das_requisicoes_que_falharam():
    mensagens = avaliar([(3.0, False)] * 10, limite_p95=1.0, limite_erros=1.0)
    assert len(mensagens) == 1
    assert mensagens[0].startswith("Erros sob carga")