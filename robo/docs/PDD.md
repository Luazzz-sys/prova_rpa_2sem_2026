# PDD - ContaFacil BPO

## 1. Objetivo

O robô automatiza rotinas de back-office da ContaFacil BPO que hoje são feitas manualmente: conferência de lotes de pagamentos, leitura de faturas em PDF, consulta de preços no catálogo web e lançamento de dados no sistema desktop.

Problemas que ele resolve:

- Pagamentos aprovados sem conferir CNPJ, cadastro do fornecedor ou alçada.
- Digitação manual de dados de faturas, sujeita a erro e a duplicidade.
- Falta de rastreabilidade: nem todo pagamento ou fatura processada deixava registro do que aconteceu.

O robô lê os lotes, valida cada pagamento, extrai os dados das faturas, consulta o catálogo e gera relatórios, tudo com status e motivo registrados.

# 2. Matriz de viabilidade

| Atividade | Regras claras | Volume | Repetição | Estabilidade | Viabilidade |
|---|---|---|---|---|---|
| Leitura de lotes CSV | Sim | Não medido | Por lote | Alta | Alta |
| Normalização de dados | Sim | Não medido | Por registro | Alta | Alta |
| Validação de CNPJ | Sim | Não medido | Por registro | Alta | Alta |
| Consulta de fornecedores | Sim | Não medido | Por pagamento | Alta | Alta |
| Aplicação das regras de alçada | Sim | Não medido | Por pagamento | Alta | Alta |
| Extração de faturas PDF | Parcial | Não medido | Por fatura | Média | Parcial |
| Consulta ao catálogo web | Sim | Não medido | Por página | Média | Alta |
| Consulta de cotação | Sim | Não medido | Por moeda | Média | Alta |
| Lançamento no ERP desktop | Sim | Não medido | Por lançamento | Média | Parcial |
| Decisão de auditoria | Parcial | Não medido | Por exceção | Baixa | Baixa |

As atividades com regras claras e dados estruturados
possuem maior potencial de automação.

As atividades que dependem de interfaces gráficas,
documentos ilegíveis ou julgamento humano possuem
limitações e exigem controles adicionais.

O volume operacional e a frequência real das rotinas
não foram medidos. A estabilidade apresentada é uma
estimativa qualitativa.

## 3. AS-IS (Processo manual)

1. O analista abre cada lote de pagamentos (CSV) no Excel.
2. Confere visualmente o CNPJ, o valor e o vencimento de cada linha, com formatos variados (`R$ 12.500,00`, `830.40`, datas com `/` ou `-`).
3. Procura o fornecedor na planilha de cadastro para saber razão social, categoria e moeda.
4. Compara o valor com o limite de alçada e, para Marketing, com o limite específico, de memória ou por consulta a um documento.
5. Abre as faturas em PDF uma a uma e digita número, fornecedor, documento, datas e valor em uma planilha.
6. Consulta o catálogo de preços no navegador, página por página, copiando SKU, nome, fornecedor e preço.
7. Consulta a cotação das moedas manualmente para converter valores em reais.
8. Monta o relatório de pendências e anomalias à mão.

Dores: lentidão, erros de digitação, faturas duplicadas passando despercebidas, regras aplicadas de forma inconsistente e ausência de trilha de auditoria.

## 4. TO-BE (Processo automatizado)

O robô é executado por `main.py` com um comando: `lote` (padrão), `desktop` ou `faturas`.

**Comando `lote`** (`robo/modules/lote.py`)

1. Percorre os arquivos `dados/lotes/*.csv` em ordem.
2. Para cada pagamento, normaliza CNPJ, valor e data.
3. Valida o valor, depois o CNPJ, depois consulta o fornecedor em `dados/fornecedores.xlsx`.
4. Aplica as regras de alçada e de Marketing.
5. Grava o resultado de cada pagamento, com status e motivo, em `robo/saida/lote_resultado.csv`.

**Comando `faturas`** (`robo/modules/faturas.py` e `relatorios.py`)

1. Lê os PDFs de `dados/faturas` e extrai, por expressões regulares, número, fornecedor, documento, emissão, vencimento, valor, moeda e e-mail.
2. Grava `robo/saida/faturas.csv`, com status `OK` ou `ERRO` por fatura.
3. Consulta as cotações das moedas em paralelo (`asyncio`) na API `/api/cotacao/{moeda}-BRL`.
4. Gera `robo/saida/relatorio_faturas.xlsx` com quatro abas: `faturas`, `pendencias`, `resumo_fornecedor` e `anomalias`.

**Catálogo** (`robo/modules/catalogo.py`)

1. Percorre as páginas de `http://localhost:8000/catalogo/`, com 1 segundo de espera entre elas.
2. Extrai SKU, nome, fornecedor, preço e se o item está em promoção.
3. Grava `robo/saida/catalogo.csv` com o cabeçalho `sku,nome,fornecedor,preco,em_promocao`.

**Comando `desktop`** (`robo/modules/desktop.py`): lançamento no sistema desktop. *(Completar com a descrição do fluxo implementado.)*

## 5. Regras de negócio e exceções

### 5.1 Pagamentos (ordem de verificação)

| Ordem | Verificação | Resultado | Fluxo |
|---|---|---|---|
| 1 | Valor vazio, não numérico ou menor ou igual a zero | `ERRO_CRITICO` | Encerra o lote (`break`) |
| 2 | CNPJ inválido (tamanho, dígitos repetidos ou dígitos verificadores) | `REJEITADO_CADASTRO` | Próximo pagamento (`continue`) |
| 3 | CNPJ válido, mas ausente do cadastro de fornecedores | `REJEITADO_CADASTRO` | Próximo pagamento |
| 4 | Data de vencimento inválida | `REJEITADO_CADASTRO` (provisório) | Próximo pagamento |
| 5 | Valor maior que `limite_auditoria` (padrão R$ 10.000,00) | `AUDITORIA` | Próximo pagamento |
| 6 | Categoria Marketing e valor maior que `limite_marketing` (padrão R$ 5.000,00) | `AUDITORIA` | Próximo pagamento |
| 7 | Nenhuma das anteriores | `APROVADO` | Registrado como aprovado |

Detalhes importantes:

- Os limites usam comparação estrita (`>`): valor igual ao limite continua aprovado.
- Os limites são configuráveis pelas variáveis de ambiente `LIMITE_AUDITORIA` e `LIMITE_MARKETING`.
- Em `REJEITADO_CADASTRO`, o CNPJ é mantido como veio no arquivo, só sem espaços nas pontas. Nos aprovados e em auditoria, o CNPJ sai normalizado, só com dígitos.
- Quando ocorre `ERRO_CRITICO`, o pagamento com problema e todos os seguintes do mesmo lote são registrados (os seguintes como `NAO_PROCESSADO`, com motivo). Nenhum pagamento some do resultado.
- A normalização do CNPJ **não substitui** a validação, que é uma etapa separada.

### 5.2 Faturas

- Fatura que não pode ser lida (por exemplo, PDF corrompido ou digitalizado) recebe status `ERRO` e vai para a aba `pendencias`.
- Anomalias registradas na aba `anomalias`:
  - `NUMERO_DUPLICADO`: o mesmo número de fatura aparece mais de uma vez.
  - `VENCIMENTO_ANTES_EMISSAO`: vencimento anterior à emissão.
  - `VALOR_ACIMA_ALCADA`: valor em reais acima de `limite_auditoria`.
- Valores em moeda estrangeira são convertidos para reais pela cotação (`bid`) consultada na API. Moeda BRL usa cotação 1,0.

### 5.3 Exceções técnicas tratadas

- CSV inexistente, sem permissão ou com codificação inválida: mensagem clara e encerramento sem erro de execução.
- Valor com formato inválido: tratado como `ERRO_CRITICO`, sem `traceback`.
- Fornecedor não cadastrado, CNPJ inválido e data inválida: pagamento rejeitado e processamento segue.

## 6. Sistemas, credenciais, entradas e saídas

**Sistemas**

| Sistema | Uso |
|---|---|
| Servidor local `http://localhost:8000` | Catálogo web e API de cotação (URL em `URL_API`) |
| Sistema desktop (ERP) | Lançamento de dados via `desktop.py` |
| Python 3 com `requests`, `beautifulsoup4`, `openpyxl`, `pandas` | Execução do robô |

**Credenciais e configuração**

Os parâmetros ficam em variáveis de ambiente, lidas em `robo/config/configuracoes.py`. O arquivo `.env.example` documenta os nomes, e o `.env` real não deve ser versionado.

| Variável | Padrão | Função |
|---|---|---|
| `MODO_PRODUCAO` | `false` | Indica execução em produção |
| `LIMITE_AUDITORIA` | `10000.00` | Limite geral de alçada |
| `LIMITE_MARKETING` | `5000.00` | Limite para a categoria Marketing |
| `URL_API` | `http://localhost:8000` | Endereço do catálogo e da API de cotação |

Nenhuma senha fica escrita no código. *(Se o sistema desktop exigir login, descrever aqui onde a credencial é guardada.)*

**Entradas**

- `dados/lotes/*.csv` (separador `;`, campos como `id_pagamento`, `cnpj_fornecedor`, `valor`, `vencimento`)
- `dados/fornecedores.xlsx` (documento, razão social, categoria e moeda)
- `dados/faturas/*.pdf`
- Catálogo web e API de cotação

**Saídas** (em `robo/saida`)

| Arquivo | Conteúdo |
|---|---|
| `lote_resultado.csv` | Lote, id do pagamento, CNPJ, valor, vencimento e status |
| `faturas.csv` | Dados extraídos de cada fatura e status `OK` ou `ERRO` |
| `relatorio_faturas.xlsx` | Abas `faturas`, `pendencias`, `resumo_fornecedor` e `anomalias` |
| `catalogo.csv` | `sku,nome,fornecedor,preco,em_promocao` |

## 7. Controles e riscos

| Risco | Controle |
|---|---|
| CNPJ inválido ou falso aprovado | Validação dos 14 dígitos e dos dois dígitos verificadores, e consulta ao cadastro |
| Valor corrompido gerando pagamento errado | Valor validado primeiro; vazio, inválido ou menor ou igual a zero interrompe o lote |
| Aprovação acima da alçada | Regras de auditoria geral e de Marketing com limites configuráveis |
| Perda de rastreabilidade | Todo pagamento, inclusive os não processados, entra no resultado com status e motivo |
| Perda de zeros à esquerda no CNPJ | O CNPJ é sempre tratado como texto, nunca convertido para inteiro |
| Fatura duplicada | Detecção de `NUMERO_DUPLICADO` na aba `anomalias` |
| Datas incoerentes | Detecção de `VENCIMENTO_ANTES_EMISSAO` |
| Sobrecarga do site do catálogo | Espera de 1 segundo entre páginas e `timeout` nas requisições |
| API de cotação indisponível | `timeout` de 10 segundos e `raise_for_status()`; a falha é visível, não silenciosa |
| Limites diferentes entre ambientes | Limites vêm de variáveis de ambiente, sem valores fixos no código |

Riscos conhecidos e ainda abertos:

- Os limites de alçada do lote são comparados com o valor como vem no arquivo, **sem conversão de moeda**. Se houver pagamentos em moeda estrangeira, isso precisa ser definido com o negócio.
- Faturas digitalizadas (imagem) não são lidas e dependem de tratamento manual.
- Datas inválidas hoje saem como `REJEITADO_CADASTRO`, e o status definitivo depende do README.

## 8. Idempotência e retomada

**Reexecução**

- Os arquivos de saída são **regerados** a cada execução. `lote_resultado.csv` começa em modo de escrita (`w`) no primeiro lote e usa anexação (`a`) nos seguintes dentro da mesma execução, então rodar duas vezes não duplica linhas. `faturas.csv`, `relatorio_faturas.xlsx` e `catalogo.csv` também são sobrescritos.
- O robô não altera os arquivos de entrada, então reprocessar o mesmo lote produz o mesmo resultado, desde que as entradas e os limites não mudem.
- A planilha de fornecedores é lida uma vez por execução.

**Interrupção**

- Em `ERRO_CRITICO`, o robô termina de forma controlada: grava o pagamento com erro e marca os seguintes como `NAO_PROCESSADO`. Assim é possível saber exatamente o que ficou pendente.
- Falhas de leitura de arquivo encerram a execução com mensagem, sem deixar um resultado parcial.

**Retomada**

- Não há ponto de retomada automático. Após corrigir a causa (por exemplo, o valor vazio no CSV), o lote é reprocessado desde o início, e a saída anterior é substituída.
- Os registros `NAO_PROCESSADO` indicam ao operador quais pagamentos precisam ser reexecutados.
- *(Completar: como o comando `desktop` evita lançar duas vezes o mesmo registro no ERP, por exemplo, conferindo `sistema/registros` antes de lançar.)*