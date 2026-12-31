from qa_platform.modules.fluxos import Fluxos, achar_fluxos, interpretar

PAGINA = (
    '<!doctype html><html><head><meta charset="utf-8"><title>Loja</title></head><body>'
    '<input id="email"><button id="comprar">Comprar</button><p id="mensagem"></p>'
    "<script>"
    'document.getElementById("comprar").addEventListener("click", function () {'
    'var e = document.getElementById("email").value;'
    'document.getElementById("mensagem").textContent = '
    'e.indexOf("@") === -1 ? "Email invalido" : "Pedido feito";'
    "});"
    "</script></body></html>"
)

FLUXO_OK = (
    "abrir /\n"
    "preencher #email ana@exemplo.com\n"
    "clicar #comprar\n"
    "esperar_texto Pedido feito\n"
)


def _rodar(pasta, *fluxos, timeout_ms=1500):
    (pasta / "index.html").write_text(PAGINA, encoding="utf-8")
    for nome, conteudo in fluxos:
        (pasta / nome).write_text(conteudo, encoding="utf-8")
    return Fluxos(pasta=str(pasta), timeout_ms=timeout_ms).rodar(str(pasta))


# ---------- leitura do arquivo (sem navegador) ----------


def test_interpreta_fluxo_valido():
    texto = (
        "fluxo Fazer pedido\n"
        "abrir /\n"
        "preencher #email ana@x.com\n"
        "clicar #comprar\n"
        "esperar_texto Pedido feito\n"
    )
    fluxo, erros = interpretar(texto, "pedido.fluxo")
    assert erros == []
    assert fluxo.nome == "Fazer pedido"
    assert [p.comando for p in fluxo.passos] == [
        "abrir", "preencher", "clicar", "esperar_texto",
    ]
    assert fluxo.passos[1].args == ("#email", "ana@x.com")


def test_comentarios_e_linhas_vazias_sao_ignorados():
    texto = "# comentario\n\nabrir /\n   \n# outro\nclicar #x\n"
    fluxo, erros = interpretar(texto, "dir/meu_fluxo.fluxo")
    assert erros == []
    assert len(fluxo.passos) == 2
    assert fluxo.nome == "meu_fluxo"


def test_valor_pode_ter_espacos():
    fluxo, erros = interpretar("abrir /\npreencher #nome Ana Maria Silva\n", "x.fluxo")
    assert erros == []
    assert fluxo.passos[1].args == ("#nome", "Ana Maria Silva")


def test_comando_desconhecido_e_reportado_com_a_linha():
    _, erros = interpretar("abrir /\nclique #comprar\n", "x.fluxo")
    assert len(erros) == 1
    assert erros[0][0] == 2
    assert "desconhecido" in erros[0][1]


def test_abrir_recusa_endereco_completo():
    _, erros = interpretar("abrir http://exemplo.com\n", "x.fluxo")
    assert len(erros) == 1
    assert "só aceita caminhos do próprio site" in erros[0][1]


def test_preencher_precisa_de_valor():
    _, erros = interpretar("abrir /\npreencher #email\n", "x.fluxo")
    assert len(erros) == 1
    assert "preencher" in erros[0][1]


def test_fluxo_deve_comecar_com_abrir():
    _, erros = interpretar("clicar #comprar\n", "x.fluxo")
    assert len(erros) == 1
    assert "começar com 'abrir'" in erros[0][1]


def test_fluxo_sem_passos():
    _, erros = interpretar("# só um comentário\n", "x.fluxo")
    assert len(erros) == 1
    assert "nenhum passo" in erros[0][1]


def test_encontra_fluxos_em_subpastas_e_ignora_venv(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / ".venv").mkdir()
    (tmp_path / "node_modules").mkdir()
    for caminho in ("a.fluxo", "sub/b.fluxo", ".venv/c.fluxo", "node_modules/d.fluxo", "e.txt"):
        (tmp_path / caminho).write_text("abrir /\n", encoding="utf-8")
    assert [p.name for p in achar_fluxos(str(tmp_path))] == ["a.fluxo", "b.fluxo"]


# ---------- execução no navegador ----------


def test_fluxo_que_passa_nao_gera_falhas(tmp_path):
    assert _rodar(tmp_path, ("pedido.fluxo", FLUXO_OK), timeout_ms=5000) == []


def test_elemento_inexistente_e_reportado(tmp_path):
    fluxo = "abrir /\nclicar #nao_existe\n"
    falhas = _rodar(tmp_path, ("x.fluxo", fluxo))
    assert len(falhas) == 1
    assert falhas[0].mensagem == "Elemento não encontrado no fluxo: #nao_existe (passo: clicar)"
    assert falhas[0].arquivo.endswith("x.fluxo")
    assert falhas[0].linha == 2


def test_texto_que_nao_aparece_e_reportado(tmp_path):
    fluxo = "abrir /\nclicar #comprar\nesperar_texto Pedido feito\n"
    falhas = _rodar(tmp_path, ("sem_email.fluxo", fluxo))
    assert len(falhas) == 1
    assert falhas[0].mensagem == "Texto esperado não apareceu no fluxo: Pedido feito"
    assert falhas[0].linha == 3


def test_pagina_inexistente_e_reportada(tmp_path):
    falhas = _rodar(tmp_path, ("x.fluxo", "abrir /nada.html\n"))
    assert len(falhas) == 1
    assert falhas[0].mensagem.startswith("Fluxo não abriu a página")
    assert "404" in falhas[0].mensagem


def test_erro_de_escrita_e_reportado_e_o_fluxo_nao_roda(tmp_path):
    falhas = _rodar(tmp_path, ("x.fluxo", "abrir /\nclique #comprar\n"))
    assert len(falhas) == 1
    assert falhas[0].mensagem.startswith("Fluxo com erro de escrita")
    assert falhas[0].linha == 2


def test_valor_digitado_nao_vai_para_o_relatorio(tmp_path):
    fluxo = "abrir /\npreencher #email segredo123\nclicar #nao_existe\n"
    falhas = _rodar(tmp_path, ("x.fluxo", fluxo))
    assert len(falhas) == 1
    assert "segredo123" not in falhas[0].mensagem
    assert "#nao_existe" in falhas[0].mensagem


def test_sem_arquivos_de_fluxo(tmp_path):
    falhas = Fluxos(pasta=str(tmp_path)).rodar(str(tmp_path))
    assert len(falhas) == 1
    assert falhas[0].mensagem.startswith("Nenhum fluxo encontrado")


def test_um_fluxo_com_falha_nao_impede_os_outros(tmp_path):
    falhas = _rodar(
        tmp_path,
        ("a_bom.fluxo", FLUXO_OK),
        ("b_ruim.fluxo", "abrir /\nclicar #nao_existe\n"),
        timeout_ms=3000,
    )
    assert len(falhas) == 1
    assert falhas[0].arquivo.endswith("b_ruim.fluxo")