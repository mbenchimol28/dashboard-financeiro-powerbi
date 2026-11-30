"""Gera dados financeiros FICTÍCIOS no mesmo formato do projeto Power BI (fTransacoes, fFaturas, dContas).

Uso:  python gerar_dados.py              -> 12 meses de 2025, CSVs na pasta powerbi/ ao lado deste script
      python gerar_dados.py 2024 24      -> 24 meses a partir de jan/2024

Só usa a biblioteca padrão. A semente fixa faz os arquivos saírem iguais toda vez.
Regras iguais às do projeto real:
- Transferência e Pagamento de fatura nunca são Despesa (as compras do cartão já contam uma a uma).
- Nos cartões, competencia = mês da fatura (compra depois do dia de fechamento vai para o mês seguinte).
- recorrente = Sim quando o mesmo estabelecimento tem despesa em 2+ meses de competência.
"""
import csv
import hashlib
import os
import random
import sys
from datetime import date, timedelta

random.seed(2025)

CONTAS = {  # conta: (tipo, saldo_inicial, limite)
    "Bradesco": ("Conta corrente", 1200.00, None),
    "Nubank": ("Conta corrente", 700.00, None),
    "Crefisa": ("Cartão de crédito", None, 1800.00),
    "RecargaPay": ("Cartão de crédito", None, 300.00),
}
FECHAMENTO, VENCIMENTO = 3, 10  # dia de fechamento e de vencimento das faturas

# Despesas: (estabelecimento, categoria, grupo, natureza, meio, conta, vmin, vmax, vezes_min, vezes_max, dia_fixo)
DESPESAS = [
    # fixas
    ("Aluguel Imobiliária Lar", "Contas da casa", "Essenciais", "Fixo", "Pix", "Bradesco", 1150, 1150, 1, 1, 8),
    ("Operadora Fibra Net", "Contas da casa", "Essenciais", "Fixo", "Cartão de crédito", "Crefisa", 99.9, 99.9, 1, 1, 15),
    ("Energia Paulista", "Débitos automáticos", "Essenciais", "Fixo", "Débito automático", "Bradesco", 110, 230, 1, 1, 18),
    ("Água e Esgoto", "Débitos automáticos", "Essenciais", "Fixo", "Débito automático", "Bradesco", 60, 95, 1, 1, 20),
    ("Faculdade EAD", "Educação", "Essenciais", "Fixo", "Pix", "Bradesco", 289, 289, 1, 1, 10),
    ("Streaming Filmes", "Assinaturas e apps", "Estilo de vida", "Fixo", "Cartão de crédito", "Crefisa", 44.9, 44.9, 1, 1, 12),
    ("Streaming Música", "Assinaturas e apps", "Estilo de vida", "Fixo", "Cartão de crédito", "RecargaPay", 21.9, 21.9, 1, 1, 6),
    ("App de Nuvem", "Assinaturas e apps", "Estilo de vida", "Fixo", "Débito", "Nubank", 9.9, 9.9, 1, 1, 22),
    ("Academia Corpo Ativo", "Saúde", "Essenciais", "Fixo", "Pix", "Nubank", 99, 99, 1, 1, 5),
    ("Diarista", "Serviços", "Pessoas", "Fixo", "Pix", "Nubank", 180, 180, 1, 1, 25),
    # variáveis
    ("Supermercado Bom Preço", "Mercado", "Essenciais", "Variável", "Débito", "Nubank", 40, 220, 2, 3, None),
    ("Atacadão do Bairro", "Mercado", "Essenciais", "Variável", "Cartão de crédito", "Crefisa", 120, 380, 1, 2, None),
    ("Padaria Central", "Mercado", "Essenciais", "Variável", "Pix", "Nubank", 8, 35, 2, 4, None),
    ("Posto Rodovia", "Transporte", "Essenciais", "Variável", "Cartão de crédito", "Crefisa", 80, 220, 2, 4, None),
    ("App de Corrida", "Transporte", "Essenciais", "Variável", "Débito", "Nubank", 12, 48, 1, 5, None),
    ("Bilhete Metropolitano", "Transporte", "Essenciais", "Variável", "Pix", "Nubank", 20, 50, 0, 2, None),
    ("App de Delivery", "Alimentação fora", "Estilo de vida", "Variável", "Cartão de crédito", "Crefisa", 28, 75, 1, 4, None),
    ("Lanchonete da Esquina", "Alimentação fora", "Estilo de vida", "Variável", "Pix", "Nubank", 15, 60, 1, 4, None),
    ("Farmácia Saúde Já", "Saúde", "Essenciais", "Variável", "Débito", "Nubank", 15, 140, 0, 2, None),
    ("Pet Shop Amigo", "Pets", "Essenciais", "Variável", "Cartão de crédito", "RecargaPay", 40, 160, 0, 2, None),
    ("Pix para amigos", "Pix para pessoas", "Pessoas", "Variável", "Pix", "Nubank", 20, 150, 0, 3, None),
    ("Ajuda à família", "Família", "Pessoas", "Variável", "Pix", "Bradesco", 100, 300, 0, 1, None),
    ("Juros do rotativo", "Tarifas e juros", "Obrigações", "Variável", "Cartão de crédito", "Crefisa", 8, 45, 0, 1, None),
    # eventuais
    ("Loja de Roupas Estilo", "Compras", "Estilo de vida", "Eventual", "Cartão de crédito", "Crefisa", 90, 320, 0, 1, None),
    ("Loja Online Tudo", "Compras", "Estilo de vida", "Eventual", "Pix", "Nubank", 40, 250, 0, 1, None),
    ("Viagem fim de semana", "Lazer e viagem", "Estilo de vida", "Eventual", "Cartão de crédito", "Crefisa", 200, 600, 0, 1, None),
    ("Taxa de documento", "Impostos e taxas", "Obrigações", "Eventual", "Boleto", "Bradesco", 40, 180, 0, 1, None),
]


def dia(ano, mes, d):
    return date(ano, mes, min(d, 28))


def competencia(conta, d):
    if CONTAS[conta][0] != "Cartão de crédito" or d.day <= FECHAMENTO:
        return f"{d.year}-{d.month:02d}"
    prox = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return f"{prox.year}-{prox.month:02d}"


def linha(d, conta, desc, estab, tipo, categoria, valor, grupo="", natureza="", meio="Pix", comp=None):
    return dict(data=d, competencia=comp or competencia(conta, d), conta=conta, tipo_conta=CONTAS[conta][0],
                descricao=desc, estabelecimento=estab, tipo=tipo, categoria=categoria, valor=round(valor, 2),
                grupo=grupo, natureza=natureza, meio=meio)


def gerar(ano_inicio, meses):
    t = []
    for i in range(meses):
        ano, mes = ano_inicio + i // 12, i % 12 + 1
        # receitas
        t.append(linha(dia(ano, mes, 5), "Bradesco", "Salário Empresa Exemplo", "Empresa Exemplo", "Receita", "Salário", 4800))
        t.append(linha(dia(ano, mes, 28), "Nubank", "Rendimento da conta", "Rendimento", "Receita", "Rendimentos",
                       random.uniform(1.5, 9), meio="Transferência"))
        if random.random() < 0.3:
            t.append(linha(dia(ano, mes, random.randint(1, 28)), "Nubank", "Freelance de planilhas", "Cliente Freelance",
                           "Receita", "Renda extra", random.uniform(250, 900)))
        # despesas
        for estab, cat, grupo, nat, meio, conta, vmin, vmax, qmin, qmax, dfixo in DESPESAS:
            for _ in range(random.randint(qmin, qmax)):
                d = dia(ano, mes, dfixo or random.randint(1, 28))
                t.append(linha(d, conta, estab, estab, "Despesa", cat, -random.uniform(vmin, vmax), grupo, nat, meio))
        # estorno eventual (volta dinheiro de uma compra)
        if random.random() < 0.2:
            t.append(linha(dia(ano, mes, random.randint(1, 28)), "Nubank", "Estorno Lanchonete da Esquina",
                           "Lanchonete da Esquina", "Estorno", "Alimentação fora", random.uniform(10, 40),
                           "Estilo de vida", "Variável"))
        # transferências Bradesco -> Nubank para o dia a dia
        for _ in range(2):
            d, v = dia(ano, mes, random.randint(5, 28)), round(random.uniform(400, 600), 2)
            t.append(linha(d, "Bradesco", "Transferência para Nubank", "Nubank", "Transferência", "Transferência entre contas", -v))
            t.append(linha(d, "Nubank", "Transferência do Bradesco", "Bradesco", "Transferência", "Transferência entre contas", v))

    # faturas e pagamentos
    ultimo = f"{ano_inicio + (meses - 1) // 12}-{(meses - 1) % 12 + 1:02d}"
    faturas = []
    for cartao in ("Crefisa", "RecargaPay"):
        comps = sorted({x["competencia"] for x in t if x["conta"] == cartao})
        for comp in comps:
            total = -round(sum(x["valor"] for x in t if x["conta"] == cartao and x["competencia"] == comp), 2)
            a, m = map(int, comp.split("-"))
            venc = date(a, m, VENCIMENTO)
            pago = total if comp <= ultimo else 0.0  # fatura do mês seguinte ao período ainda está em aberto
            faturas.append(dict(cartao=cartao, competencia=comp, vencimento=venc, total=total,
                                minimo=round(max(total * 0.073, min(total, 10)), 2), pago=pago))
            if pago:
                t.append(linha(venc, "Bradesco", f"Pagamento fatura {cartao}", cartao, "Pagamento de fatura",
                               "Pagamento de fatura", -total, meio="Boleto"))

    # recorrente e id
    meses_por_estab = {}
    for x in t:
        if x["tipo"] == "Despesa":
            meses_por_estab.setdefault(x["estabelecimento"], set()).add(x["competencia"])
    t.sort(key=lambda x: (x["data"], x["conta"], x["descricao"]))
    for n, x in enumerate(t):
        x["recorrente"] = "Sim" if x["tipo"] == "Despesa" and len(meses_por_estab[x["estabelecimento"]]) >= 2 else "Não"
        # Identificador de exibição, não de segurança: usedforsecurity=False mantém a saída idêntica.
        x["id"] = hashlib.md5(f"{n}{x['data']}{x['conta']}{x['descricao']}{x['valor']}".encode(), usedforsecurity=False).hexdigest()[:12]

    contas = []
    for c, (tipo, inicial, limite) in CONTAS.items():
        final = round(inicial + sum(x["valor"] for x in t if x["conta"] == c), 2) if inicial is not None else None
        contas.append(dict(conta=c, tipo=tipo, saldo_inicial=inicial, saldo_final=final, limite=limite))
    return t, faturas, contas


def salvar(pasta, nome, linhas, colunas):
    with open(os.path.join(pasta, nome), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, colunas, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for l in linhas:
            w.writerow({k: ("" if v is None else v) for k, v in l.items()})


if __name__ == "__main__":
    ano = int(sys.argv[1]) if len(sys.argv) > 1 else 2025
    meses = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    t, faturas, contas = gerar(ano, meses)

    # autoconferências
    assert not any(x["tipo"] in ("Transferência", "Pagamento de fatura") and x["categoria"] not in
                   ("Transferência entre contas", "Pagamento de fatura") for x in t)
    assert abs(sum(x["valor"] for x in t if x["tipo"] == "Transferência")) < 0.01  # transferências se anulam
    for f in faturas:  # fatura = soma das compras do cartão na competência
        soma = -sum(x["valor"] for x in t if x["conta"] == f["cartao"] and x["competencia"] == f["competencia"])
        assert abs(soma - f["total"]) < 0.01, f

    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "powerbi")
    os.makedirs(pasta, exist_ok=True)
    salvar(pasta, "fTransacoes.csv", t, ["id", "data", "competencia", "conta", "tipo_conta", "descricao", "estabelecimento",
                                         "tipo", "categoria", "valor", "grupo", "natureza", "meio", "recorrente"])
    salvar(pasta, "fFaturas.csv", faturas, ["cartao", "competencia", "vencimento", "total", "minimo", "pago"])
    salvar(pasta, "dContas.csv", contas, ["conta", "tipo", "saldo_inicial", "saldo_final", "limite"])
    print(f"{len(t)} transações, {len(faturas)} faturas e {len(contas)} contas gravadas em {pasta}")
