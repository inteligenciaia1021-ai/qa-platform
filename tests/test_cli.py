from qa_platform.cli import main


def _argumentos(tmp_path, *extras):
    banco = str(tmp_path / "k.db")
    contexto = str(tmp_path / "ctx")
    return ["--banco", banco, "--contexto", contexto, *extras]


def test_roda_no_projeto_e_gera_o_contexto(tmp_path, capsys):
    projeto = tmp_path / "proj"
    projeto.mkdir()
    (projeto / "Dockerfile").write_text("FROM python:latest\n", encoding="utf-8")
    codigo = main([str(projeto), *_argumentos(tmp_path)])
    saida = capsys.readouterr().out
    assert codigo == 1
    assert "Imagem base sem versão fixa" in saida
    assert "PULADO" in saida
    assert (tmp_path / "ctx" / "INDEX.md").is_file()


def test_pasta_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "nao_existe")]) == 2
    assert "Pasta não encontrada" in capsys.readouterr().out


def test_modulo_desconhecido(tmp_path, capsys):
    assert main([str(tmp_path), "--modulos", "banana"]) == 2
    assert "Módulo desconhecido" in capsys.readouterr().out


def test_projeto_vazio_nao_parece_sucesso(tmp_path, capsys):
    projeto = tmp_path / "vazio"
    projeto.mkdir()
    codigo = main([str(projeto), *_argumentos(tmp_path)])
    assert codigo == 2
    assert "Nada foi verificado" in capsys.readouterr().out