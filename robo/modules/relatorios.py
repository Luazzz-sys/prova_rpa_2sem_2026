import csv
import re
from pathlib import Path
from datetime import datetime
import pandas as pd
import asyncio
from robo.modules.cotacao import consultar_cotacoes
from robo.config.configuracoes import limite_auditoria


def formatar_cnpj(cnpj):
    numeros = re.sub(r"\D", "", str(cnpj))

    if len(numeros) == 14:
        return (
            f"{numeros[:2]}.{numeros[2:5]}."
            f"{numeros[5:8]}/{numeros[8:12]}-{numeros[12:]}"
        )

    return cnpj


def formatar_valor(valor):
    try:
        texto = str(valor).strip().replace("R$", "").replace(" ", "")

        if "," in texto:
            texto = texto.replace(".", "").replace(",", ".")

        return f"{float(texto):.2f}"

    except ValueError:
        return valor


def formatar_vencimento(vencimento):
    try:
        if "/" in vencimento:
            return datetime.strptime(
                vencimento, "%d/%m/%Y"
            ).strftime("%Y-%m-%d")

        return vencimento

    except ValueError:
        return vencimento

def exportar_lote(resultados, nome_lote, modo="w"):
    pasta_saida = Path("robo/saida")
    pasta_saida.mkdir(parents=True, exist_ok=True)

    caminho = pasta_saida / "lote_resultado.csv"

    colunas = [
        "lote",
        "id_pagamento",
        "cnpj",
        "valor",
        "vencimento",
        "status"
    ]

    with open(caminho, modo, newline="", encoding="utf-8") as arquivo:

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
            delimiter=","
        )

        if modo == "w":
            escritor.writeheader()

        for resultado in resultados:
            escritor.writerow({
                "lote": nome_lote,
                "id_pagamento": resultado["id_pagamento"],
                "cnpj": formatar_cnpj(resultado["cnpj_fornecedor"]),
                "valor": formatar_valor(resultado["valor"]),
                "vencimento": formatar_vencimento(resultado["vencimento"]),
                "status": resultado["status"]
            })
def exportar_faturas():
    pasta = Path("robo/saida")

    df = pd.read_csv(
        pasta / "faturas.csv",
        dtype={"documento": str}
    )
    moedas = df.loc[
        df["status"] == "OK", "moeda"
    ].dropna().unique().tolist()

    cotacoes = asyncio.run(consultar_cotacoes(moedas))

    df["cotacao"] = df["moeda"].map(cotacoes)

    df["valor_brl"] = (
        df["valor"] * df["cotacao"]
    ).round(2)

    pendencias = df[df["status"] == "ERRO"][["arquivo", "motivo"]].copy()

    validas = df[df["status"] == "OK"].copy()

    resumo = validas.groupby(
        ["fornecedor"]
    ).agg(
        qtd_faturas=("numero", "count"),
        
        total_brl=("valor_brl", "sum")
    ).reset_index().rename(
        columns={"fornecedor": "razao_social"}
    ).sort_values("total_brl", ascending=False)

    lista_anomalias = []

    duplicadas = df[
        df["numero"].notna() &
        df.duplicated(subset="numero", keep=False)
    ]

    for _, linha in duplicadas.iterrows():
        lista_anomalias.append({
            "arquivo": linha["arquivo"],
            "tipo": "NUMERO_DUPLICADO",
            "detalhe": f"Numero repetido: {linha['numero']}"
        })

    emissao = pd.to_datetime(df["emissao"], errors="coerce")
    vencimento = pd.to_datetime(df["vencimento"], errors="coerce")

    datas_invalidas = df[vencimento < emissao]

    for _, linha in datas_invalidas.iterrows():
        lista_anomalias.append({
            "arquivo": linha["arquivo"],
            "tipo": "VENCIMENTO_ANTES_EMISSAO",
            "detalhe": f"Vencimento {linha['vencimento']} anterior a emissao {linha['emissao']}"
        })
    valores_acima = df[df["valor_brl"] > limite_auditoria]

    for _, linha in valores_acima.iterrows():
        lista_anomalias.append({
            "arquivo": linha["arquivo"],
            "tipo": "VALOR_ACIMA_ALCADA",
            "detalhe": f"Valor R$ {linha['valor_brl']:.2f} acima do limite de R$ {limite_auditoria:.2f}"
        })
    anomalias = pd.DataFrame(
        lista_anomalias,
        columns=["arquivo", "tipo", "detalhe"]
    )

    caminho = pasta / "relatorio_faturas.xlsx"
    
    faturas_excel = validas.rename(columns={
        "fornecedor": "razao_social",
        "valor": "valor_original",
        "email": "email_contato"
    })

    faturas_excel["documento"] = faturas_excel["documento"].apply(formatar_cnpj)

    faturas_excel = faturas_excel[[
        "arquivo",
        "numero",
        "documento",
        "razao_social",
        "categoria",
        "emissao",
        "vencimento",
        "moeda",
        "valor_original",
        "cotacao",
        "valor_brl",
        "email_contato"
    ]]

    with pd.ExcelWriter(caminho, engine="openpyxl") as writer:
        faturas_excel.to_excel(writer, sheet_name="faturas", index=False)

        pendencias.to_excel(
            writer, sheet_name="pendencias", index=False
        )

        resumo.to_excel(
            writer, sheet_name="resumo_fornecedor", index=False
        )

        anomalias.to_excel(
            writer, sheet_name="anomalias", index=False
        )

    print(f"Relatorio salvo: {caminho}")    