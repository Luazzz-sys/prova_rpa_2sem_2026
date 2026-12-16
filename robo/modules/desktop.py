import pyautogui
import csv
import time
from pathlib import Path
from datetime import datetime

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5
def localizar_erp():
    janelas = pyautogui.getWindowsWithTitle(
        "ERP Legado - Contas a Pagar"
    )

    if not janelas:
        print("ERP não encontrado.")
        return False

    janela = janelas[0]

    if janela.isMinimized:
        janela.restore()

    try:
        janela.activate()
    except Exception:
        print("Clique na janela do ERP. Você tem 5 segundos.")
        time.sleep(5)

    time.sleep(1)

    if not janela.isActive:
        print("Não foi possível ativar o ERP.")
        return False

    return True
def carregar_aprovados():
    aprovados = []

    with open("robo/saida/lote_resultado.csv", newline="", encoding="utf-8") as arquivo:
        registros = csv.DictReader(arquivo, delimiter=",")

        for registro in registros:
            if registro["status"] == "APROVADO":
                aprovados.append(registro)

    return aprovados
def capturar_tela(nome):
    pasta = Path("robo/saida/evidencias")
    pasta.mkdir(parents=True, exist_ok=True)

    caminho = pasta / f"{nome}.png"

    pyautogui.screenshot().save(str(caminho))

    print(f"Evidência salva: {caminho}")

def preencher_pagamento(pagamento):
    pyautogui.write(pagamento["id_pagamento"])
    pyautogui.press("tab")

    pyautogui.write(pagamento["cnpj"])
    pyautogui.press("tab")

    pyautogui.write(pagamento["valor"].replace(".", ",")) 
    pyautogui.press("tab")

    vencimento = datetime.strptime(
        pagamento["vencimento"], "%Y-%m-%d"
    ).strftime("%d/%m/%Y")

    pyautogui.write(vencimento)

    capturar_tela(f"{pagamento['id_pagamento']}_antes")

    pyautogui.press("tab")
    pyautogui.press("space")
    time.sleep(2)

    capturar_tela(f"{pagamento['id_pagamento']}_depois")

def carregar_lancados():
    caminho = Path("sistema/registros/erp_desktop.csv")

    if not caminho.exists():
        return set()

    with open(caminho, newline="", encoding="utf-8") as arquivo:
        registros = csv.DictReader(arquivo)
        return {registro["id_pagamento"] for registro in registros}


def main():
    aprovados = carregar_aprovados()
    lancados = carregar_lancados()

    pendentes = [
        pagamento for pagamento in aprovados
        if pagamento["id_pagamento"] not in lancados
    ]

    print(f"Pagamentos aprovados: {len(aprovados)}")
    print(f"Pagamentos pendentes: {len(pendentes)}")

    if pendentes and localizar_erp():
        capturar_tela("antes_lancamentos")

        for pagamento in pendentes:
            if not localizar_erp():
                break

            preencher_pagamento(pagamento)

            resposta = input("Pagamento salvo corretamente? (s/n): ")

            if resposta.lower() != "s":
                break

            if pagamento["id_pagamento"] not in carregar_lancados():
                print("Pagamento não encontrado nos registros.")
                break
    lancados_final = carregar_lancados()

    total_lancados = sum(
        pagamento["id_pagamento"] in lancados_final
        for pagamento in aprovados
    )

    print(f"Total de pagamentos registrados: {total_lancados}")
    print(f"Novos lançamentos: {len(lancados_final - lancados)}")

    if localizar_erp():
        capturar_tela("depois_lancamentos")


if __name__ == "__main__":
    main()