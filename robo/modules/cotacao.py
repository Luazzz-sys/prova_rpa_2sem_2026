import asyncio
import requests

from robo.config.configuracoes import url_api


def consultar_cotacao(moeda):

    if moeda == "BRL":
        return 1.0

    url = f"{url_api}/api/cotacao/{moeda}-BRL"

    resposta = requests.get(url, timeout=10)
    resposta.raise_for_status()

    dados = resposta.json()

    return float(dados[f"{moeda}BRL"]["bid"])

async def consultar_cotacoes(moedas):
    moedas = list(set(moedas))

    tarefas = [
        asyncio.to_thread(consultar_cotacao, moeda)
        for moeda in moedas
    ]

    resultados = await asyncio.gather(*tarefas)

    return dict(zip(moedas, resultados))