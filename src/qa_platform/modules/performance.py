import math
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from urllib.parse import urlparse

from qa_platform.modules.base import Falha

NOME = "performance"
USUARIOS = 5
REQUISICOES = 50
LIMITE_P95 = 1.0  # segundos
LIMITE_ERROS = 1.0  # porcentagem
TIMEOUT = 10
MAX_USUARIOS = 50
MAX_REQUISICOES = 1000
LOCAIS = {"127.0.0.1", "localhost", "::1"}


def eh_local(url: str) -> bool:
    return (urlparse(url).hostname or "").lower() in LOCAIS


def _uma_requisicao(url: str) -> tuple[float, bool]:
    inicio = time.perf_counter()
    try:
        # o endereço já foi validado: só http:// ou https://
        with urllib.request.urlopen(url, timeout=TIMEOUT) as resposta:  # nosec B310
            resposta.read(1024)
            ok = resposta.status < 400
    except (OSError, HTTPException):
        ok = False
    return time.perf_counter() - inicio, ok


def _percentil(valores: list[float], percentual: float) -> float:
    ordenados = sorted(valores)
    posicao = max(0, math.ceil(percentual / 100 * len(ordenados)) - 1)
    return ordenados[posicao]


def avaliar(
    resultados: list[tuple[float, bool]], limite_p95: float, limite_erros: float
) -> list[str]:
    total = len(resultados)
    erros = sum(1 for _, ok in resultados if not ok)
    taxa = erros / total * 100
    # só mede lentidão nas respostas que deram certo: uma conexão que falha
    # demora por motivos de rede, e isso já aparece como erro
    tempos_ok = [tempo for tempo, ok in resultados if ok]
    mensagens = []
    if taxa > limite_erros:
        mensagens.append(
            f"Erros sob carga: {erros} de {total} requisições falharam ({taxa:.0f}%)"
        )
    if tempos_ok:
        p95 = _percentil(tempos_ok, 95)
        if p95 > limite_p95:
            mensagens.append(
                f"Resposta lenta sob carga: 95% das requisições levaram até {p95:.1f} s "
                f"(limite {limite_p95:g} s)"
            )
    return mensagens


class Performance:
    nome = NOME

    def __init__(
        self,
        usuarios: int = USUARIOS,
        requisicoes: int = REQUISICOES,
        limite_p95: float = LIMITE_P95,
        limite_erros: float = LIMITE_ERROS,
        autorizado: bool = False,
    ):
        self.usuarios = min(max(1, usuarios), MAX_USUARIOS)
        self.requisicoes = min(max(1, requisicoes), MAX_REQUISICOES)
        self.limite_p95 = limite_p95
        self.limite_erros = limite_erros
        self.autorizado = autorizado

    def rodar(self, caminho: str) -> list[Falha]:
        if not caminho.lower().startswith(("http://", "https://")):
            raise RuntimeError("O teste de carga precisa de um endereço (http:// ou https://)")
        if not self.autorizado and not eh_local(caminho):
            raise RuntimeError(
                "O teste de carga só roda em endereços locais, a menos que você "
                "autorize com --autorizo-carga (apenas em sites seus ou com permissão)"
            )
        with ThreadPoolExecutor(max_workers=self.usuarios) as pool:
            resultados = list(pool.map(_uma_requisicao, [caminho] * self.requisicoes))
        mensagens = avaliar(resultados, self.limite_p95, self.limite_erros)
        return [Falha(NOME, mensagem, caminho) for mensagem in mensagens]