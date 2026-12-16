from pathlib import Path
from pypdf import PdfReader
import re
from datetime import datetime
import pandas as pd

def extrair_campo(texto, padrao):
    resultado = re.search(padrao, texto, re.IGNORECASE)

    if resultado:
        return resultado.group(1).strip()

    return None
def normalizar_documento(documento):
    if not documento:
        return None

    return re.sub(r"\D", "", documento)


def normalizar_data(data):
    if not data:
        return None

    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(
                data, formato
            ).strftime("%Y-%m-%d")
        except ValueError:
            continue

    return None


def normalizar_valor(valor):
    if not valor:
        return None, None

    moeda = "BRL"

    if "USD" in valor:
        moeda = "USD"
    elif "EUR" in valor:
        moeda = "EUR"

    if "R$" in valor:
        valor = valor.replace("R$", "").strip()
        valor = valor.replace(".", "").replace(",", ".")
    else:
        valor = valor.replace("USD", "")
        valor = valor.replace("EUR", "")
        valor = valor.replace(",", "").strip()

    try:
        return float(valor), moeda
    except ValueError:
        return None, moeda
    
def extrair_dados(texto):
    numero = extrair_campo(
        texto, r"(?:Numero:|Doc No\.|Invoice number:)\s*(NF-[\d-]+)"
    )

    fornecedor = extrair_campo(
        texto, r"(?:Fornecedor:|Supplier:|From:)[ \t]*([^\n]+)"
    )

    documento = extrair_campo(
        texto, r"(?:CNPJ:|Supplier ID|Tax ID:)\s*([\d./-]+)"
    )

    emissao = extrair_campo(
        texto, r"(?:Emissao:|Issue date|(?<!Due )Date:)\s*([\d/-]+)"
    )

    vencimento = extrair_campo(
        texto, r"(?:Vencimento:|Due date:|Due)\s*([\d/-]+)"
    )

    valor = extrair_campo(
        texto, r"(?:VALOR TOTAL:|Total:)[ \t]*([^\n]+)"
    )

    email = extrair_campo(
        texto, r"([\w.+-]+@[\w.-]+\.[a-zA-Z]{2,})"
    )

    documento = normalizar_documento(documento)
    emissao = normalizar_data(emissao)
    vencimento = normalizar_data(vencimento)
    valor, moeda = normalizar_valor(valor)
    

    return {
        "numero": numero,
        "fornecedor": fornecedor,
        "documento": documento,
        "emissao": emissao,
        "vencimento": vencimento,
        "valor": valor,
        "moeda": moeda,
        "email": email
    }
def carregar_fornecedores():
    df = pd.read_excel(
        "dados/fornecedores.xlsx",
        dtype=str
    )

    df["documento"] = df["documento"].str.replace(
        r"\D", "", regex=True
    )

    return df.set_index("documento").to_dict("index")
def ler_faturas():
    pasta = Path("dados/faturas")
    fornecedores = carregar_fornecedores()
    registros = []

    for arquivo in sorted(pasta.glob("*.pdf")):
        print("\n" + "=" * 60)
        print(f"Arquivo: {arquivo.name}")
        print("=" * 60)

        try:
            leitor = PdfReader(arquivo)
            texto = ""

            for pagina in leitor.pages:
                texto += (pagina.extract_text() or "") + "\n"

            dados = extrair_dados(texto)
            dados["arquivo"] = arquivo.name
            documento = dados["documento"]

            if documento not in fornecedores:
                dados["status"] = "ERRO"
                dados["motivo"] = "Fornecedor nao cadastrado"

            elif dados["valor"] is None:
                dados["status"] = "ERRO"
                dados["motivo"] = "Valor ausente"

            else:
                dados["status"] = "OK"
                dados["motivo"] = ""
                dados["categoria"] = fornecedores[documento]["categoria"]

            registros.append(dados)
            print(dados)

        except Exception as erro:
            registros.append({
                "arquivo": arquivo.name,
                "status": "ERRO",
                "motivo": f"Erro ao ler PDF: {erro}"
            })

            print(f"Erro ao ler PDF: {erro}")

    saida = Path("robo/saida")
    saida.mkdir(parents=True, exist_ok=True)

    df = pd.DataFrame(registros)

    caminho = saida / "faturas.csv"

    df.to_csv(caminho, index=False, encoding="utf-8")

    print(f"\nTotal de arquivos: {len(df)}")
    print(f"Faturas OK: {(df['status'] == 'OK').sum()}")
    print(f"Faturas com erro: {(df['status'] == 'ERRO').sum()}")
    print(f"Arquivo salvo: {caminho}")


if __name__ == "__main__":
    ler_faturas()