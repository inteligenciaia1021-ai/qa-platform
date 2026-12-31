CATALOGO_FLUXOS = {
    "Fluxo com erro de escrita": {
        "o_que_aconteceu": "Uma linha do arquivo .fluxo não segue o formato que a "
        "ferramenta entende, então esse fluxo nem chegou a rodar.",
        "por_que": "Quase sempre é um comando escrito errado, falta algum dado na linha "
        "ou o fluxo não começa com 'abrir'.",
        "como_resolver": "1. Abra o arquivo .fluxo e vá até a linha indicada em 'Onde'.\n"
        "2. A primeira palavra da linha deve ser uma destas: abrir, preencher, clicar, "
        "esperar_texto, esperar_elemento (ou 'fluxo', para dar nome ao fluxo).\n"
        "3. Modelos de cada linha:\n"
        "   abrir /\n"
        "   preencher #email ana@exemplo.com\n"
        "   clicar #comprar\n"
        "   esperar_texto Pedido feito\n"
        "   esperar_elemento #mensagem\n"
        "4. O primeiro passo precisa ser 'abrir'. Linhas que começam com # são "
        "comentários e são ignoradas.",
        "como_confirmar": "Rode a análise de novo. O aviso deve sumir e o fluxo deve rodar.",
        "se_nao_funcionou": "Confira se não há letra ou espaço sobrando no começo da "
        "linha e se salvou o arquivo (Ctrl+S).",
    },
    "Elemento não encontrado no fluxo": {
        "o_que_aconteceu": "Um passo tentou clicar, preencher ou esperar por algo que "
        "não apareceu na página a tempo.",
        "por_que": "O nome do elemento (seletor) pode estar errado, o elemento pode só "
        "aparecer depois de outra ação, ou a página mudou desde que o fluxo foi escrito.",
        "como_resolver": "1. Abra a página no navegador e aperte F12.\n"
        "2. Use a seta no canto do painel (inspecionar) e clique no elemento.\n"
        "3. Veja o id ou a classe dele. Um id='comprar' vira #comprar no fluxo. "
        "Uma class='botao' vira .botao.\n"
        "4. Corrija o seletor na linha indicada em 'Onde'.\n"
        "5. Se o elemento só aparece depois de uma ação, acrescente antes: "
        "esperar_elemento #seletor",
        "como_confirmar": "Rode a análise de novo. O passo deve passar.",
        "se_nao_funcionou": "Se o elemento está dentro de um quadro embutido (iframe), "
        "esta versão ainda não alcança. Se o site é lento para carregar, tente de novo "
        "com o servidor já aquecido.",
    },
    "Texto esperado não apareceu": {
        "o_que_aconteceu": "O fluxo esperava ver um texto na tela, mas ele não "
        "apareceu a tempo.",
        "por_que": "Ou o site não fez o que devia (um defeito real, que é justamente "
        "o que o teste procura), ou o texto esperado está escrito diferente do que o "
        "site mostra, ou a resposta demora.",
        "como_resolver": "1. Faça os mesmos passos à mão no navegador.\n"
        "2. Veja o que aparece na tela depois do último passo.\n"
        "3. Se aparece outro texto, corrija o texto esperado no fluxo. Maiúsculas e "
        "minúsculas não importam, mas acentos importam.\n"
        "4. Se não aparece nada, ou aparece uma mensagem de erro, o defeito está no "
        "site: corrija o site.",
        "como_confirmar": "Rode a análise de novo. O passo deve passar.",
        "se_nao_funcionou": "Use um trecho menor do texto, só a parte que não muda "
        "(por exemplo, 'Pedido feito' em vez da frase inteira).",
    },
    "Fluxo não abriu a página": {
        "o_que_aconteceu": "O passo 'abrir' não conseguiu carregar a página.",
        "por_que": "O caminho pode estar errado (erro 404), o servidor pode estar "
        "desligado ou o site pode ter falhado internamente (erro 500).",
        "como_resolver": "1. Veja o motivo na mensagem.\n"
        "2. Se diz HTTP 404, a página não existe nesse caminho: confira o caminho "
        "do 'abrir' e abra o mesmo endereço no navegador.\n"
        "3. Se fala de conexão recusada, o servidor não está rodando: ligue-o.\n"
        "4. Se diz HTTP 500, olhe o terminal do servidor: o erro detalhado aparece lá.",
        "como_confirmar": "Rode a análise de novo. A página deve abrir.",
        "se_nao_funcionou": "Confira o endereço informado em --url e se o caminho "
        "começa com a barra (/).",
    },
    "Passo do fluxo falhou": {
        "o_que_aconteceu": "Um passo do fluxo falhou por um motivo diferente de "
        "'não encontrado a tempo'.",
        "por_que": "Casos comuns: o seletor corresponde a vários elementos ao mesmo "
        "tempo, ou o campo escolhido não aceita digitação.",
        "como_resolver": "1. Leia a mensagem depois do traço.\n"
        "2. Se menciona vários elementos (strict mode violation), deixe o seletor "
        "mais específico, de preferência usando o id (#algo).\n"
        "3. Se é um passo 'preencher', confirme que o seletor aponta para um campo de "
        "digitação (input ou textarea).",
        "como_confirmar": "Rode a análise de novo. O passo deve passar.",
        "se_nao_funcionou": "Inspecione o elemento com F12 e confira o id e o tipo dele.",
    },
    "Nenhum fluxo encontrado": {
        "o_que_aconteceu": "Foi pedido para rodar fluxos, mas não existe nenhum arquivo "
        ".fluxo na pasta.",
        "por_que": "Os fluxos são arquivos de texto com a extensão .fluxo que você "
        "mesmo escreve.",
        "como_resolver": "1. Crie um arquivo, por exemplo pedido.fluxo, na pasta do "
        "projeto.\n"
        "2. Escreva um passo por linha, por exemplo:\n"
        "   abrir /\n"
        "   clicar #comprar\n"
        "   esperar_texto Pedido feito",
        "como_confirmar": "Rode a análise de novo. O fluxo deve ser executado.",
        "se_nao_funcionou": "Confira se o arquivo termina mesmo em .fluxo e não em "
        ".fluxo.txt (o Windows pode esconder a extensão).",
    },
}


def buscar_no_catalogo_fluxos(mensagem: str) -> dict | None:
    for prefixo, playbook in CATALOGO_FLUXOS.items():
        if mensagem.startswith(prefixo):
            return dict(playbook)
    return None