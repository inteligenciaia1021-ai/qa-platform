import subprocess  # nosec B404 - comandos fixos, sem texto de fora
import sys
import tempfile
from pathlib import Path
from xml.etree.ElementTree import Element  # nosec B405 - só para dicas de tipo

from defusedxml.ElementTree import parse

from qa_platform.modules.base import Falha


def _resumo(elemento: Element) -> str:
    primeira = (elemento.get("message") or "").splitlines()
    texto = primeira[0] if primeira else "sem mensagem"
    # Erros de importação vêm só como "collection failure"; o motivo real
    # está no corpo, nas linhas que começam com "E ".
    if texto == "collection failure":
        linhas_e = [
            linha[1:].strip()
            for linha in (elemento.text or "").splitlines()
            if linha.startswith("E ")
        ]
        if linhas_e:
            texto = linhas_e[-1]
    return texto


def _nome_do_teste(caso: Element) -> str:
    classe = caso.get("classname")
    nome = caso.get("name")
    return f"{classe}::{nome}" if classe else nome


class Backend:
    nome = "backend"

    def rodar(self, caminho: str) -> list[Falha]:
        with tempfile.TemporaryDirectory() as pasta:
            relatorio = Path(pasta) / "resultado.xml"
            resultado = subprocess.run(  # nosec B603 - comando fixo
                [
                    sys.executable, "-m", "pytest",
                    "--continue-on-collection-errors",
                    f"--junitxml={relatorio}", "-p", "no:cacheprovider", "-q",
                ],
                cwd=caminho,
                capture_output=True,
                text=True,
                check=False,
            )
            # código 5 = o pytest não encontrou nenhum teste
            if resultado.returncode == 5:
                return [Falha(self.nome, "Nenhum teste foi encontrado neste projeto")]
            if not relatorio.exists():
                detalhe = (resultado.stdout + resultado.stderr).strip()
                raise RuntimeError(f"pytest não gerou relatório: {detalhe}")
            return self._ler(relatorio)

    def _ler(self, relatorio: Path) -> list[Falha]:
        falhas = []
        for caso in parse(relatorio).getroot().iter("testcase"):
            for filho in caso:
                if filho.tag in ("failure", "error"):
                    falhas.append(
                        Falha(
                            modulo=self.nome,
                            mensagem=_resumo(filho),
                            arquivo=_nome_do_teste(caso),
                        )
                    )
        return falhas