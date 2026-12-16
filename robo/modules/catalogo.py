import requests
import time
import csv

from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

URL_CATALOGO = "http://localhost:8000/catalogo/"
TEMPO_ESPERA = 1


def consultar_catalogo():
    url = URL_CATALOGO
    total = 0
    pagina = 1
    registros = []

    robots = RobotFileParser()
    robots.set_url("http://localhost:8000/robots.txt")
    robots.read()

    espera = robots.crawl_delay("*") or TEMPO_ESPERA

    while url:
        if not robots.can_fetch("*", url):
            print(f"Acesso proibido: {url}")
            break
        print(f"\nConsultando pagina {pagina}")

        resposta = requests.get(url, timeout=15)
        resposta.raise_for_status()

        soup = BeautifulSoup(resposta.text, "html.parser")

        produtos = soup.select(".produto-card")

        for produto in produtos:
            nome = produto.select_one(".produto-nome").get_text(strip=True)
            sku = produto.select_one(".sku").get_text(strip=True)
            fornecedor = produto.select_one(".fornecedor").get_text(strip=True)

            regular = produto.select_one(".preco--regular")
            promocional = produto.select_one(".preco--promocional")

            if promocional:
                preco = promocional.get_text(strip=True)
                em_promocao = "sim"
            else:
                preco = regular.get_text(strip=True)
                em_promocao = "nao"

            preco = preco.replace("R$", "").strip()
            preco = preco.replace(".", "").replace(",", ".")

            registros.append({
                "sku": sku,
                "nome": nome,
                "fornecedor": fornecedor,
                "preco": preco,
                "em_promocao": em_promocao
            })

            print(sku, nome, fornecedor, preco, em_promocao)
            total += 1

        proxima = soup.select_one("a.proxima")

        if proxima:
            url = urljoin(url, proxima["href"])
            pagina += 1
            time.sleep(espera)
        else:
            url = None

    pasta = Path("robo/saida")
    pasta.mkdir(parents=True, exist_ok=True)

    caminho = pasta / "catalogo.csv"

    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=["sku", "nome", "fornecedor", "preco", "em_promocao"]
        )

        escritor.writeheader()
        escritor.writerows(registros)

    print(f"\nTotal de produtos encontrados: {total}")
    print(f"Arquivo salvo: {caminho}")


if __name__ == "__main__":
    consultar_catalogo()