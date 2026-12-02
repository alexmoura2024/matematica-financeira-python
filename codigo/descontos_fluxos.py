"""Descontos, equivalência de capitais e custo de fluxos datados.

Todos os valores monetários são hipotéticos. Taxas são decimais, não percentuais;
os cálculos operam com float e não substituem arredondamento ou CET regulatórios.
"""
from datetime import date
from math import isfinite


def _finito(valor, nome):
    if not isinstance(valor, (float, int)) or not isfinite(valor):
        raise ValueError(f'{nome} deve ser um número real finito')
    return float(valor)


def _prazo(prazo):
    prazo = _finito(prazo, 'prazo')
    if prazo < 0:
        raise ValueError('O prazo não pode ser negativo')
    return prazo


def vp_racional_simples(nominal, taxa, periodos):
    """VP = N/(1+i*n); taxa por período, prazo em períodos homogêneos."""
    nominal = _finito(nominal, 'nominal')
    taxa, periodos = _finito(taxa, 'taxa'), _prazo(periodos)
    if nominal < 0 or 1 + taxa * periodos <= 0:
        raise ValueError('Valor nominal negativo ou fator não positivo')
    return nominal / (1 + taxa * periodos)


def vp_comercial_simples(nominal, taxa_desconto, periodos):
    """VP = N(1-d*n), válido para 0<=d*n<1 e N>=0."""
    nominal = _finito(nominal, 'nominal')
    taxa_desconto, periodos = _finito(taxa_desconto, 'taxa_desconto'), _prazo(periodos)
    if nominal < 0 or taxa_desconto < 0 or taxa_desconto * periodos >= 1:
        raise ValueError('Requer N>=0 e 0<=d*n<1')
    return nominal * (1 - taxa_desconto * periodos)


def vp_racional_composto(nominal, taxa_efetiva, periodos):
    """VP = N/(1+i)^n; exige i>-1."""
    nominal = _finito(nominal, 'nominal')
    taxa_efetiva, periodos = _finito(taxa_efetiva, 'taxa_efetiva'), _prazo(periodos)
    if nominal < 0 or taxa_efetiva <= -1:
        raise ValueError('Requer N>=0 e i>-1')
    return nominal / (1 + taxa_efetiva) ** periodos


def vp_comercial_composto(nominal, taxa_desconto, periodos):
    """VP = N(1-d)^n; exige 0<=d<1."""
    nominal = _finito(nominal, 'nominal')
    taxa_desconto, periodos = _finito(taxa_desconto, 'taxa_desconto'), _prazo(periodos)
    if nominal < 0 or not 0 <= taxa_desconto < 1:
        raise ValueError('Requer N>=0 e 0<=d<1')
    return nominal * (1 - taxa_desconto) ** periodos


def taxa_equivalente_desconto_composto(taxa_juros):
    """Taxa de desconto composto d = i/(1+i), para i>=0."""
    taxa_juros = _finito(taxa_juros, 'taxa_juros')
    if taxa_juros < 0:
        raise ValueError('Modelo pressupõe taxa de juros não negativa')
    return taxa_juros / (1 + taxa_juros)


def custo_periodo(recebimento_liquido, pagamento_final):
    """Taxa efetiva de período único: N/L-1, não necessariamente CET."""
    recebimento_liquido = _finito(recebimento_liquido, 'recebimento_liquido')
    pagamento_final = _finito(pagamento_final, 'pagamento_final')
    if recebimento_liquido <= 0 or pagamento_final <= 0:
        raise ValueError('Valores devem ser estritamente positivos')
    return pagamento_final / recebimento_liquido - 1


def anualizar_periodo(taxa_periodo, dias_corridos, base=365):
    """Equivalência composta anual sob base ACT/365F e prazo em dias corridos."""
    taxa_periodo = _finito(taxa_periodo, 'taxa_periodo')
    dias_corridos, base = _finito(dias_corridos, 'dias_corridos'), _finito(base, 'base')
    if taxa_periodo <= -1 or dias_corridos <= 0 or base <= 0:
        raise ValueError('Taxa>-100%, prazo>0 e base>0 necessários')
    return (1 + taxa_periodo) ** (base / dias_corridos) - 1


def valor_presente_fluxos(fluxos, taxa_efetiva_por_periodo):
    """Soma C_t/(1+i)^t. Fluxos são pares (períodos, valor); sinais livres."""
    taxa = _finito(taxa_efetiva_por_periodo, 'taxa')
    if taxa <= -1:
        raise ValueError('Taxa não pode ser <= -100%')
    soma = 0.0
    for periodo, fluxo in fluxos:
        periodo = _prazo(periodo)
        fluxo = _finito(fluxo, 'fluxo')
        soma += fluxo / (1 + taxa) ** periodo
    return soma


def pagamento_equivalente(fluxos, taxa_efetiva_por_periodo, periodo_destino):
    """Montante único na data destino que equivale aos fluxos não negativos."""
    taxa = _finito(taxa_efetiva_por_periodo, 'taxa')
    periodo_destino = _prazo(periodo_destino)
    if taxa <= -1:
        raise ValueError('Taxa não pode ser <= -100%')
    return valor_presente_fluxos(fluxos, taxa) * (1 + taxa) ** periodo_destino


def custo_anual_fluxos(recebimento_liquido, data_inicial, pagamentos):
    """Raiz única de L=sum(P_k/(1+i)^(d_k/365)), P_k>0 futuros.

    Para fluxos convencionais com desembolso líquido positivo na origem e
    pagamentos futuros positivos, VP dos pagamentos é estritamente decrescente
    em i>-1. Retorna taxa anual efetiva sob ACT/365F. Não é implementação
    completa do CET regulatório nem aceita fluxos não convencionais.
    """
    recebimento_liquido = _finito(recebimento_liquido, 'recebimento_liquido')
    if recebimento_liquido <= 0 or not isinstance(data_inicial, date):
        raise ValueError('Recebimento positivo e data de origem são obrigatórios')
    pagamentos = list(pagamentos)
    if not pagamentos:
        raise ValueError('Deve haver pelo menos um pagamento futuro')
    itens = []
    for vencimento, valor in pagamentos:
        valor = _finito(valor, 'pagamento')
        if not isinstance(vencimento, date) or vencimento <= data_inicial or valor <= 0:
            raise ValueError('Pagamentos positivos, em datas estritamente futuras')
        itens.append(((vencimento - data_inicial).days / 365, valor))

    def saldo(taxa):
        return sum(valor / (1 + taxa) ** prazo for prazo, valor in itens) - recebimento_liquido

    esquerdo, direito = -0.999999, 1.0
    while saldo(direito) > 0:
        direito = (1 + direito) * 2 - 1
        if direito > 1e16:
            raise ArithmeticError('Taxa fora do intervalo numérico estável')
    for _ in range(180):
        meio = (esquerdo + direito) / 2
        if saldo(meio) > 0:
            esquerdo = meio
        else:
            direito = meio
    return (esquerdo + direito) / 2
