CATALOGO_PERFORMANCE = {
    "Erros sob carga": {
        "o_que_aconteceu": "Quando o servidor recebeu várias visitas ao mesmo tempo, "
        "parte delas falhou.",
        "por_que": "Com muitas visitas simultâneas, o servidor pode ficar sem memória, "
        "atingir o limite de conexões ou o banco de dados pode não dar conta.",
        "como_resolver": "1. Rode a análise de novo para ver se o problema se repete.\n"
        "2. Olhe o terminal ou os logs do servidor durante o teste: o erro detalhado "
        "aparece lá.\n"
        "3. Confira os limites do seu plano de hospedagem: planos gratuitos costumam "
        "limitar memória e conexões simultâneas.\n"
        "4. Se há banco de dados, confira o limite de conexões dele.\n"
        "5. Se o problema só aparece com muitas visitas, peça a quem desenvolve para "
        "otimizar o código ou considere um plano maior.",
        "como_confirmar": "Rode a análise de novo. Nenhuma requisição deve falhar.",
        "se_nao_funcionou": "Se funciona com poucas visitas e falha com muitas, o "
        "servidor está no limite da capacidade dele.",
    },
    "Resposta lenta sob carga": {
        "o_que_aconteceu": "O servidor ficou lento quando recebeu várias visitas ao "
        "mesmo tempo (teste de carga).",
        "por_que": "Cada visita extra disputa os mesmos recursos: processador, memória "
        "e banco de dados. Consultas pesadas e imagens grandes pioram isso.",
        "como_resolver": "1. Rode de novo para ver se o resultado se repete: o "
        "primeiro teste pode pegar o servidor 'frio'.\n"
        "2. Descubra qual página demora: abra o F12 do navegador, aba 'Network'.\n"
        "3. Peça a quem desenvolve para revisar as consultas ao banco de dados e "
        "guardar em cache o que não muda.\n"
        "4. Se o servidor é pequeno, considere um plano com mais memória e processador.",
        "como_confirmar": "Rode a análise de novo. 95 de cada 100 respostas devem ficar "
        "abaixo do limite.",
        "se_nao_funcionou": "Teste em outro horário. Em planos gratuitos, o servidor "
        "pode ficar lento se outros sites dividem a mesma máquina.",
    },
}


def buscar_no_catalogo_performance(mensagem: str) -> dict | None:
    for prefixo, playbook in CATALOGO_PERFORMANCE.items():
        if mensagem.startswith(prefixo):
            return dict(playbook)
    return None