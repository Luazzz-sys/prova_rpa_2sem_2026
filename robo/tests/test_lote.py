from robo.modules.lote import(
    normalizar_cnpj,
    validar_cnpj,
    normalizar_valor,
    normalizar_data
)


def test_normalizar_cnpj():
    assert normalizar_cnpj("11.222.333/0001-81") == "11222333000181"


def test_cnpj_valido():
    assert validar_cnpj("11222333000181") is True


def test_cnpj_invalido():
    assert validar_cnpj("11111111111111") is False


def test_normalizar_valor():
    assert normalizar_valor("R$ 1.234,56") == 1234.56


def test_normalizar_data():
    assert normalizar_data("15/12/2026") == "2026-12-15"

from robo.modules import lote


def test_regras_lote(tmp_path, monkeypatch):
    monkeypatch.setattr(lote, "limite_auditoria", 10000)
    monkeypatch.setattr(lote, "limite_marketing", 5000)

    monkeypatch.setattr(
        lote,
        "carregar_fornecedores",
        lambda: {
            "11222333000181": {
                "razao_social": "Alfa Tecnologia",
                "categoria": "Tecnologia",
                "moeda": "BRL"
            }
        }
    )

    arquivo = tmp_path / "lote_teste.csv"

    arquivo.write_text(
        "cnpj_fornecedor;valor;vencimento\n"
        "11222333000181;1500;15/12/2026\n"
        "11111111111111;500;15/12/2026\n"
        "11222333000181;15000;15/12/2026\n"
        "11222333000181;-100;15/12/2026\n"
        "11222333000181;200;15/12/2026\n",
        encoding="utf-8"
    )

    resultados = lote.main(str(arquivo))

    assert resultados[0]["status"] == "APROVADO"
    assert resultados[1]["status"] == "REJEITADO_CADASTRO"
    assert resultados[2]["status"] == "AUDITORIA"
    assert resultados[3]["status"] == "ERRO_CRITICO"
    assert resultados[4]["status"] == "NAO_PROCESSADO"

def test_limite_marketing(tmp_path, monkeypatch):
    monkeypatch.setattr(lote, "limite_auditoria", 10000)
    monkeypatch.setattr(lote, "limite_marketing", 5000)

    monkeypatch.setattr(
        lote,
        "carregar_fornecedores",
        lambda: {
            "11222333000181": {
                "razao_social": "Empresa Marketing",
                "categoria": "Marketing",
                "moeda": "BRL"
            }
        }
    )

    arquivo = tmp_path / "marketing.csv"

    arquivo.write_text(
        "cnpj_fornecedor;valor;vencimento\n"
        "11222333000181;4000;15/12/2026\n"
        "11222333000181;6000;15/12/2026\n",
        encoding="utf-8"
    )

    resultados = lote.main(str(arquivo))

    assert resultados[0]["status"] == "APROVADO"
    assert resultados[1]["status"] == "AUDITORIA"

    