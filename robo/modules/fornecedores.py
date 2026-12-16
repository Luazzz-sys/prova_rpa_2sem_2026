import re
from openpyxl import load_workbook

CAMINHO_XLSX = "dados/fornecedores.xlsx"


def carregar_fornecedores():

    pasta = load_workbook(CAMINHO_XLSX, read_only=True)
    planilha = pasta.active

    fornecedores = {}

    cabecalho = [celula.value for celula in next(planilha.iter_rows(min_row=1, max_row=1))]

    for linha in planilha.iter_rows(min_row=2, values_only=True):

        if linha[0] is None:
            continue

        documento = re.sub(r"\D", "", str(linha[0]))
        fornecedores[documento] = dict(zip(cabecalho, linha))

    pasta.close()

    return fornecedores


if __name__ == "__main__":
    fornecedores = carregar_fornecedores()
    print(f"Total de fornecedores: {len(fornecedores)}")
    for documento, dados in fornecedores.items():
        print(documento, dados)