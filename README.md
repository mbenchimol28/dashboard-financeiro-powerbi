# Finanças pessoais em Power BI

Painel que reúne duas contas correntes e dois cartões de crédito num lugar só. Ele responde quanto entra, quanto sai, para onde vai o dinheiro e quanto sobra por mês.

[Versão para celular](https://mbenchimol28.github.io/dashboard-financeiro-powerbi/)

> Os dados deste repositório são fictícios. O painel foi montado com meus extratos e faturas reais, mas para publicar eu escrevi um gerador de dados com o mesmo formato e as mesmas regras, e troquei a fonte. Nomes de empresas, valores e a pessoa são inventados.

![Visão geral](prints/1-visao-geral.png)

Também há um [relatório financeiro de 2025, com diagnóstico e planejamento](RELATORIO.md).

## Páginas

| Página | O que responde |
|---|---|
| Visão geral | Quanto entrou, quanto saiu, quanto sobrou e para onde foi (treemap por grupo e categoria) |
| Gastos | Despesas por categoria e estabelecimento, meio de pagamento e divisão entre fixo, variável e eventual por mês |
| Fluxo de caixa | Saldo diário de cada conta, origem do dinheiro e despesas por dia |
| Cartões | Faturas em relação ao limite, pagamento mínimo, juros e uso do cartão por estabelecimento |
| Recorrentes e extrato | Gastos que se repetem todo mês e o extrato consolidado, com filtro por tipo |

<details>
<summary>Ver as outras páginas</summary>

![Gastos](prints/2-gastos.png)
![Fluxo de caixa](prints/3-fluxo-de-caixa.png)
![Cartões](prints/4-cartoes.png)
![Recorrentes e extrato](prints/5-recorrentes-e-extrato.png)

</details>

## Modelo de dados

| Tabela | Conteúdo |
|---|---|
| `fTransacoes` | 527 lançamentos com data, competência, conta, estabelecimento, tipo, categoria, valor com sinal, grupo, natureza, meio de pagamento e a marcação de recorrente |
| `fFaturas` | 25 faturas com total, mínimo, vencimento e valor pago |
| `dContas` | Contas, saldo inicial, saldo final e limite dos cartões |
| `dCalendario` | Tabela de datas criada em DAX |

Relacionamentos: `fTransacoes[conta]` → `dContas[conta]`, `fTransacoes[data]` → `dCalendario[Date]` e `fFaturas[cartao]` → `dContas[conta]`.

### Regras de negócio

- Transferência entre contas e pagamento de fatura não entram como despesa. As compras do cartão já aparecem uma a uma; contar também o pagamento da fatura duplicaria o gasto.
- No cartão, a competência é o mês da fatura, e não o mês da compra. Compras feitas depois do dia de fechamento vão para a fatura seguinte.
- Um estabelecimento é recorrente quando tem despesa em 2 ou mais meses de competência.

O projeto tem mais de 30 medidas DAX, todas em [`powerbi/medidas.dax`](powerbi/medidas.dax). Entre elas estão Receitas, Despesas, Resultado, Taxa de Poupança, Gasto Médio por Dia, % Custos Fixos, Saldo Acumulado, Uso do Limite e Custo Recorrente por Mês.

## Dados fictícios

O script [`gerar_dados.py`](gerar_dados.py) usa só a biblioteca padrão do Python e grava os 3 CSVs na pasta `powerbi/`:

```bash
python gerar_dados.py          # 12 meses a partir de jan/2025
python gerar_dados.py 2024 24  # 24 meses a partir de jan/2024
```

O gerador simula salário, contas fixas, gastos variáveis e eventuais, transferências entre contas, compras no cartão com fechamento de fatura, pagamentos de fatura e estornos. Antes de gravar, ele confere três coisas:
- cada fatura é igual à soma das compras do cartão naquela competência;
- as transferências entre contas se anulam;
- transferência e pagamento de fatura nunca são classificados como despesa.

## Como abrir

O [pacote Power BI para download](https://mbenchimol28.github.io/dashboard-financeiro-powerbi/power-bi.zip) inclui o layout original, o layout de telefone e a base fictícia embutida. Extraia o pacote, abra `powerbi/FinancasMichel.pbip` e selecione **Atualizar**.

O projeto inclui layouts de telefone para as cinco páginas, com filtros, cartões e gráficos reorganizados em coluna. Use o seletor de layout no Power BI Desktop para conferir a versão vertical.

Para trabalhar diretamente com os CSVs do repositório:

1. Baixe o repositório e abra `powerbi/FinancasMichel.pbip` no Power BI Desktop.
2. Vá em **Transformar dados > Editar parâmetros** e troque **PastaDados** pelo caminho da pasta `powerbi` no seu computador, terminando com `\`.
3. Clique em **Atualizar**.

## Estrutura

```
├── README.md
├── RELATORIO.md            relatório financeiro com diagnóstico e planejamento
├── gerar_dados.py          gerador da base fictícia
├── prints/                 imagens das 5 páginas
└── powerbi/
    ├── FinancasMichel.pbip projeto Power BI (formato PBIP, legível no Git)
    ├── fTransacoes.csv · fFaturas.csv · dContas.csv
    ├── medidas.dax         todas as medidas
    └── tema-roxo.json      tema do relatório
```

## Ferramentas

Power BI Desktop (Power Query, DAX, PBIP) e Python.

## Licença

O código está sob a [licença MIT](LICENSE). Os dados deste repositório são fictícios.
