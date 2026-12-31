from qa_platform.modules.fluxos import Fluxos, interpretar
from qa_platform.sugerir import Rascunho, descrever, main, montar_texto

PAGINA_FORM = (
    '<!doctype html><html><head><meta charset="utf-8"><title>Loja</title></head><body>'
    '<input id="email" type="email"><button id="comprar">Comprar</button>'
    '<p id="mensagem"></p><script>'
    'document.getElementById("comprar").addEventListener("click", function () {'
    'document.getElementById("mensagem").textContent = "Pedido feito";});'
    "</script></body></html>"
)


def _el(**extras):
    base = {
        "tag": "input",
        "tipo": "text",
        "id": "",
        "nome": "",
        "texto": "",
        "rotulo": "",
        "visivel": True,
        "desativado": False,
    }
    return {**base, **extras}


def _unico(_seletor):
    return 1


def _repetido(_seletor):
    return 2


# ---------- decisão, sem navegador ----------


def test_campo_com_id_vira_preencher():
    r = descrever([_el(id="nome")], _unico)
    assert r.campos == ["preencher #nome texto de exemplo"]


def test_campo_sem_id_usa_o_name():
    r = descrever([_el(nome="cidade")], _unico)
    assert r.campos == ['preencher [name="cidade"] texto de exemplo']


def test_seletor_repetido_vira_aviso():
    r = descrever([_el(id="x", rotulo="Campo X")], _repetido)
    assert r.campos == []
    assert len(r.avisos) == 1
    assert "Campo X" in r.avisos[0]


def test_ignora_escondidos_desativados_e_hidden():
    r = descrever(
        [
            _el(id="a", visivel=False),
            _el(id="b", desativado=True),
            _el(id="c", tipo="hidden"),
        ],
        _unico,
    )
    assert r.campos == []
    assert r.avisos == []


def test_senha_nao_e_preenchida():
    r = descrever([_el(id="senha", tipo="password", rotulo="Senha")], _unico)
    assert r.campos == []
    assert len(r.avisos) == 1
    assert "senha" in r.avisos[0]


def test_tipos_sem_suporte_viram_aviso():
    r = descrever(
        [_el(id="aceito", tipo="checkbox"), _el(tag="select", tipo="", id="pais")],
        _unico,
    )
    assert r.campos == []
    assert len(r.avisos) == 2
    assert "checkbox" in r.avisos[0]
    assert "select" in r.avisos[1]


def test_botao_sem_id_usa_o_texto():
    r = descrever([_el(tag="button", tipo="", texto="Cancelar")], _unico)
    assert r.botoes == ["clicar text=Cancelar"]


def test_valores_de_exemplo_por_tipo():
    r = descrever(
        [
            _el(id="e", tipo="email"),
            _el(id="n", tipo="number"),
            _el(id="t", tipo="text"),
            _el(tag="textarea", tipo="", id="obs"),
        ],
        _unico,
    )
    assert r.campos == [
        "preencher #e ana@exemplo.com",
        "preencher #n 1",
        "preencher #t texto de exemplo",
        "preencher #obs texto de exemplo",
    ]


def test_so_o_primeiro_botao_e_clicado():
    texto = montar_texto("/", Rascunho(botoes=["clicar #enviar", "clicar #cancelar"]))
    assert "\nclicar #enviar\n" in texto
    assert "# outro botão: clicar #cancelar" in texto
    assert "\nclicar #cancelar" not in texto


def test_rascunho_montado_e_um_fluxo_valido():
    r = Rascunho(
        campos=["preencher #email ana@exemplo.com"],
        botoes=["clicar #comprar"],
        avisos=["campo de senha não foi preenchido"],
    )
    fluxo, erros = interpretar(montar_texto("/", r), "rascunho.fluxo")
    assert erros == []
    assert [p.comando for p in fluxo.passos] == ["abrir", "preencher", "clicar"]


# ---------- comando, com e sem navegador ----------


def test_gera_rascunho_de_pagina_real_e_ele_roda(tmp_path):
    (tmp_path / "index.html").write_text(PAGINA_FORM, encoding="utf-8")
    saida = tmp_path / "rascunho.fluxo"
    assert main([str(tmp_path), "--saida", str(saida)]) == 0
    texto = saida.read_text(encoding="utf-8")
    assert "preencher #email ana@exemplo.com" in texto
    assert "clicar #comprar" in texto
    assert Fluxos(pasta=str(tmp_path), timeout_ms=5000).rodar(str(tmp_path)) == []


def test_nao_sobrescreve_arquivo_existente(tmp_path, capsys):
    arquivo = tmp_path / "meu.fluxo"
    arquivo.write_text("conteudo original", encoding="utf-8")
    assert main(["qualquer", "--saida", str(arquivo)]) == 2
    assert "já existe" in capsys.readouterr().out
    assert arquivo.read_text(encoding="utf-8") == "conteudo original"


def test_nome_do_arquivo_precisa_terminar_em_fluxo(tmp_path, capsys):
    assert main(["qualquer", "--saida", str(tmp_path / "r.txt")]) == 2
    assert ".fluxo" in capsys.readouterr().out


def test_pagina_sem_elementos_nao_gera_arquivo(tmp_path, capsys):
    (tmp_path / "index.html").write_text("<h1>Nada aqui</h1>", encoding="utf-8")
    saida = tmp_path / "r.fluxo"
    assert main([str(tmp_path), "--saida", str(saida)]) == 1
    assert "Não encontrei campos nem botões" in capsys.readouterr().out
    assert not saida.exists()


def test_pagina_com_erro_http(tmp_path, capsys):
    (tmp_path / "index.html").write_text(PAGINA_FORM, encoding="utf-8")
    assert main([str(tmp_path), "--pagina", "/nada.html"]) == 2
    assert "404" in capsys.readouterr().out


def test_servidor_fora_do_ar(capsys):
    assert main(["http://127.0.0.1:1/"]) == 2
    assert "Não consegui abrir a página" in capsys.readouterr().out


def test_pagina_com_endereco_completo_e_recusada(capsys):
    assert main(["qualquer", "--pagina", "http://exemplo.com"]) == 2
    assert "só aceita caminhos" in capsys.readouterr().out