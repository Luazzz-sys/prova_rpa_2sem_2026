# Robô de Contas a Pagar - ContaFacil BPO

## 1. Objetivo

Robô em Python que automatiza as rotinas de contas a pagar da ContaFacil BPO:

- validar lotes de pagamentos (CNPJ, valor, cadastro do fornecedor e alçada);
- extrair dados de faturas em PDF e gerar um relatório em Excel;
- coletar preços do catálogo web;
- lançar dados no sistema desktop (ERP).

Cada pagamento ou fatura processado recebe um status e um motivo, para que nada fique sem rastro.

## 2. Arquitetura

```
prova_rpa_2sem_2026/
├── dados/
│   ├── lotes/*.csv            # entrada: lotes de pagamento (separador ;)
│   ├── faturas/*.pdf          # entrada: faturas
│   └── fornecedores.xlsx      # entrada: cadastro de fornecedores
├── robo/
│   ├── main.py                # ponto de entrada (comandos lote, desktop, faturas)
│   ├── config/
│   │   └── configuracoes.py   # variáveis de ambiente
│   ├── modules/
│   │   ├── lote.py            # validação e regras dos pagamentos
│   │   ├── fornecedores.py    # leitura do cadastro (openpyxl)
│   │   ├── faturas.py         # extração de dados dos PDFs
│   │   ├── cotacao.py         # cotação de moedas (API, com asyncio)
│   │   ├── relatorios.py      # lote_resultado.csv e relatorio_faturas.xlsx
│   │   ├── catalogo.py        # coleta do catálogo web
│   │   └── desktop.py         # lançamento no sistema desktop
│   ├── saida/                 # arquivos gerados
│   ├── docs/                  # PDD.md e USO_DE_IA.md
│   └── tests/
└── sistema/                   # sistemas de apoio (servidor, ERP desktop, web)
```

| Módulo | Responsabilidade |
|---|---|
| `lote.py` | Normaliza e valida CNPJ, valor e data; aplica as regras de alçada |
| `fornecedores.py` | Carrega `fornecedores.xlsx` em um dicionário, com o documento como chave |
| `faturas.py` | Extrai campos dos PDFs com expressões regulares |
| `cotacao.py` | Consulta a cotação das moedas na API |
| `relatorios.py` | Gera os arquivos de saída |
| `catalogo.py` | Percorre as páginas do catálogo com `requests` e `BeautifulSoup` |

## 3. Fluxo de execução

**Comando `lote`**

1. Lê cada `dados/lotes/*.csv`.
2. Para cada pagamento, verifica nesta ordem:

| Ordem | Verificação | Resultado |
|---|---|---|
| 1 | Valor vazio, inválido ou menor ou igual a zero | `ERRO_CRITICO` e o lote é encerrado |
| 2 | CNPJ inválido | `REJEITADO_CADASTRO` |
| 3 | Fornecedor não cadastrado | `REJEITADO_CADASTRO` |
| 4 | Valor acima de `LIMITE_AUDITORIA` | `AUDITORIA` |
| 5 | Categoria Marketing e valor acima de `LIMITE_MARKETING` | `AUDITORIA` |
| 6 | Nenhuma das anteriores | `APROVADO` |

3. Os pagamentos após um `ERRO_CRITICO` entram como `NAO_PROCESSADO`.
4. O resultado é gravado em `robo/saida/lote_resultado.csv`.

**Comando `faturas`**

1. Extrai os dados dos PDFs e grava `robo/saida/faturas.csv` (status `OK` ou `ERRO`).
2. Consulta as cotações das moedas em paralelo.
3. Gera `robo/saida/relatorio_faturas.xlsx` com as abas `faturas`, `pendencias`, `resumo_fornecedor` e `anomalias`.

**Comando `desktop`**

Lança os dados no sistema desktop. *(Completar com o fluxo implementado em `desktop.py`.)*

**Catálogo**

`catalogo.py` percorre todas as páginas, espera 1 segundo entre elas e grava `robo/saida/catalogo.csv` com o cabeçalho `sku,nome,fornecedor,preco,em_promocao`.

## 4. Instalação

Requisitos: Python 3.15 (ou o da sua `.venv`) e acesso ao servidor local do catálogo.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r robo/requirements.txt
```

O `requirements.txt` deve incluir, no mínimo: `requests`, `beautifulsoup4`, `openpyxl`, `pandas`.

## 5. Configuração

As configurações vêm de variáveis de ambiente, lidas em `robo/config/configuracoes.py`. Use o `.env.example` como modelo. O arquivo `.env` real não deve ser versionado.

| Variável | Padrão | Função |
|---|---|---|
| `MODO_PRODUCAO` | `false` | Indica execução em produção (`true` ou `false`, sem diferenciar maiúsculas) |
| `LIMITE_AUDITORIA` | `10000.00` | Limite geral de alçada |
| `LIMITE_MARKETING` | `5000.00` | Limite para a categoria Marketing |
| `URL_API` | `http://localhost:8000` | Endereço do catálogo e da API de cotação |

Use ponto como separador decimal nos limites (`10000.00`, não `10000,00`). Nenhuma senha fica escrita no código.

## 6. Execução

Execute sempre a partir da **raiz do projeto**, porque os caminhos (`dados/...`) e os imports (`robo.modules...`) são relativos a ela. O servidor local (`http://localhost:8000`) precisa estar ativo para `faturas` e para o catálogo.

```
python -m robo.main lote
python -m robo.main faturas
python -m robo.main desktop
python -m robo.modules.catalogo
```

Sem argumento, `main` executa o comando `lote`. Um comando desconhecido mostra a lista de comandos disponíveis.

Saídas geradas em `robo/saida/`: `lote_resultado.csv`, `faturas.csv`, `relatorio_faturas.xlsx` e `catalogo.csv`.

## 7. Testes automatizados

Os testes ficam em `robo/tests/`.

```
pytest robo/tests
```

Casos que devem estar cobertos: *(ajustar ao que existe na pasta)*

- `normalizar_cnpj`, mantendo o resultado como texto e preservando zeros à esquerda;
- `validar_cnpj` com CNPJ válido, dígito verificador errado, tamanho errado e dígitos repetidos;
- `normalizar_valor` com `"1.250,00"`, `"830.40"`, `"R$ 12.500,00"`, `"450,9"`, `"10000.00"` e `"R$ 10.000,01"`;
- `normalizar_data` com `05/12/2026` e `2026-12-06`;
- regras de alçada nos limites: valor igual ao limite é aprovado e valor acima vai para auditoria.

## 8. Decisões e limitações

**Decisões**

- **CNPJ como texto:** nunca é convertido para inteiro, para não perder zeros à esquerda. A normalização não substitui a validação.
- **Valor primeiro:** o valor é validado antes do CNPJ, como o README da prova exige. Valor inválido encerra o lote, e os demais pagamentos ficam registrados como `NAO_PROCESSADO`.
- **CNPJ original nas rejeições:** pagamentos `REJEITADO_CADASTRO` mantêm o CNPJ como veio no arquivo, só sem espaços nas pontas.
- **Limites configuráveis:** vêm de variáveis de ambiente, sem valores fixos no código. A comparação é estrita (`>`).
- **Saídas regeneradas:** cada execução sobrescreve os arquivos de saída, então reexecutar não duplica linhas.

**Limitações**

- Não há retomada automática: após um `ERRO_CRITICO`, o lote é reprocessado desde o início.
- Os limites de alçada do lote não consideram a moeda do pagamento.
- Faturas digitalizadas (imagem) ou corrompidas não são lidas e vão para a aba `pendencias`.
- Data de vencimento inválida sai como `REJEITADO_CADASTRO`, que é um status provisório.
- Depende do servidor local e da estabilidade da interface do sistema desktop.