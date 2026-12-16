import csv
import re
from datetime import datetime

from robo.modules.fornecedores import carregar_fornecedores
from robo.config.configuracoes import limite_auditoria, limite_marketing
from robo.modules.relatorios import exportar_lote
from pathlib import Path

CAMINHO_CSV = "dados/lotes/lote_03.csv"


def normalizar_cnpj(cnpj):

    return re.sub(r"\D", "", cnpj)


def validar_cnpj(cnpj):

    if len(cnpj) != 14 or not cnpj.isdigit():
        return False

    if cnpj == cnpj[0] * 14:
        return False

    pesos_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos_2 = [6] + pesos_1

    soma_1 = sum(int(d) * p for d, p in zip(cnpj[:12], pesos_1))
    resto_1 = soma_1 % 11
    digito_1 = "0" if resto_1 < 2 else str(11 - resto_1)

    soma_2 = sum(int(d) * p for d, p in zip(cnpj[:12] + digito_1, pesos_2))
    resto_2 = soma_2 % 11
    digito_2 = "0" if resto_2 < 2 else str(11 - resto_2)

    return cnpj[12:] == digito_1 + digito_2


def normalizar_valor(valor):

    texto = valor.strip().replace("R$", "").replace(" ", "")

    if "," in texto:

        texto = texto.replace(".", "").replace(",", ".")

    return float(texto)


def normalizar_data(data):

    texto = data.strip()

    if "/" in texto:
        objeto_data = datetime.strptime(texto, "%d/%m/%Y")
    else:
        objeto_data = datetime.strptime(texto, "%Y-%m-%d")

    return objeto_data.strftime("%Y-%m-%d")


def montar_resultado(registro, status, motivo):

    resultado = dict(registro)
    resultado["cnpj_fornecedor"] = registro["cnpj_fornecedor"].strip()
    resultado["status"] = status
    resultado["motivo"] = motivo

    return resultado


def main(caminho_csv=CAMINHO_CSV):

    fornecedores = carregar_fornecedores()

    resultados = []

    try:
        with open(caminho_csv, newline="", encoding="utf-8") as arquivo:
            registros = list(csv.DictReader(arquivo, delimiter=";"))
    except FileNotFoundError:
        print(f"Arquivo não encontrado: {caminho_csv}")
        return
    except PermissionError:
        print(f"Sem permissão para ler: {caminho_csv}")
        return
    except UnicodeDecodeError:
        print(f"Não foi possível decodificar {caminho_csv} como UTF-8.")
        return

    for posicao, registro in enumerate(registros):

        cnpj_original = registro["cnpj_fornecedor"].strip()
        cnpj_normalizado = normalizar_cnpj(cnpj_original)

        motivo_erro = None

        try:
            valor = normalizar_valor(registro["valor"])
            if valor <= 0:
                motivo_erro = f"Valor menor ou igual a zero: {valor}"
        except ValueError:
            motivo_erro = f"Valor inválido ou vazio: {registro['valor']!r}"

        if motivo_erro:
            resultados.append(montar_resultado(registro, "ERRO_CRITICO", motivo_erro))

            for pendente in registros[posicao + 1:]:
                resultados.append(
                    montar_resultado(
                        pendente,
                        "NAO_PROCESSADO",
                        "Processamento interrompido por erro crítico",
                    )
                )
            break

        if not validar_cnpj(cnpj_normalizado):
            resultados.append(
                montar_resultado(registro, "REJEITADO_CADASTRO", "CNPJ inválido")
            )
            continue

        fornecedor = fornecedores.get(cnpj_normalizado)

        if fornecedor is None:
            resultados.append(
                montar_resultado(
                    registro, "REJEITADO_CADASTRO", "Fornecedor não cadastrado"
                )
            )
            continue

        try:
            vencimento = normalizar_data(registro["vencimento"])
        except ValueError:
            resultados.append(
                montar_resultado(registro, "REJEITADO_CADASTRO", "Data inválida")
            )
            continue

        registro["cnpj_fornecedor"] = cnpj_normalizado
        registro["valor"] = valor
        registro["vencimento"] = vencimento
        registro["razao_social"] = fornecedor["razao_social"]
        registro["categoria"] = fornecedor["categoria"]
        registro["moeda"] = fornecedor["moeda"]

        if valor > limite_auditoria:
            resultados.append(
                montar_resultado(
                    registro,
                    "AUDITORIA",
                    f"Valor acima do limite de auditoria ({limite_auditoria:.2f})",
                )
            )
            continue

        categoria = str(registro["categoria"]).strip().lower()

        if categoria == "marketing" and valor > limite_marketing:
            resultados.append(
                montar_resultado(
                    registro,
                    "AUDITORIA",
                    f"Marketing acima do limite ({limite_marketing:.2f})",
                )
            )
            continue

        resultados.append(montar_resultado(registro, "APROVADO", ""))

    for resultado in resultados:
        print(resultado)
    return resultados

if __name__ == "__main__":
    resultados = main()

    if resultados is not None:
        nome_lote = Path(CAMINHO_CSV).stem
        