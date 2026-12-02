"""Modelos didáticos originais de renda fixa, valores como fração decimal.

Esta biblioteca não reproduz o regulamento específico de cada emissão.
Sem custos, impostos, ágio/deságio operacional, feriados, risco de crédito
ou convenções próprias, salvo quando declarados explicitamente.
"""
from math import isfinite, prod


def _taxa(t: float) -> float:
    t = float(t)
    if not isfinite(t) or t <= -1:
        raise ValueError('A taxa deve ser finita e maior que -100%.')
    return t


def taxa_diaria_252(taxa_anual: float) -> float:
    """Taxa diária efetiva de um anual efetivo em ano-base de 252 DU."""
    return (1 + _taxa(taxa_anual)) ** (1 / 252) - 1


def fator_di_anual(taxas_anuais, percentual_di=1.0) -> float:
    """Acumula cada DI anual equivalente por 1 DU, multiplicando o juro diário.

    percentual_di=1.05 significa 105% do DI, NÃO DI+5 pp anuais.
    """
    p = float(percentual_di)
    if not isfinite(p) or p < 0:
        raise ValueError('Percentual do DI não pode ser negativo.')
    fatores = []
    for r in taxas_anuais:
        incremento = taxa_diaria_252(r)
        f = 1 + p * incremento
        if f <= 0:
            raise ValueError('Fator diário inválido.')
        fatores.append(f)
    return prod(fatores)


def fator_di_percentuais_diarios(taxas_pct_diarias, percentual_di=1.0) -> float:
    """Acumula SGS 12 em unidades *percentual ao dia*, não anual.

    Ex.: taxa_pct=0.05 corresponde a 0,05% no dia, isto é, 0,0005.
    """
    p = float(percentual_di)
    if not isfinite(p) or p < 0:
        raise ValueError('Percentual do DI não pode ser negativo.')
    fatores=[]
    for v in taxas_pct_diarias:
        v=float(v)
        if not isfinite(v) or 1+p*v/100 <= 0:
            raise ValueError('Taxa diária inválida.')
        fatores.append(1+p*v/100)
    return prod(fatores)


def taxa_periodo_du(taxa_anual: float, dias_uteis: int) -> float:
    if not isinstance(dias_uteis, int) or dias_uteis < 0:
        raise ValueError('O prazo precisa ser um inteiro não negativo de dias úteis.')
    return (1+_taxa(taxa_anual))**(dias_uteis/252)-1


def taxa_nominal_ipca_mais(inflacao_periodo: float, taxa_real_periodo: float) -> float:
    return (1+_taxa(inflacao_periodo))*(1+_taxa(taxa_real_periodo))-1


def taxa_real_exata(taxa_nominal: float, inflacao: float) -> float:
    return (1+_taxa(taxa_nominal))/(1+_taxa(inflacao))-1


def preco_zero_cupom(valor_face: float, taxa_aa: float, du_ate_vencimento: int) -> float:
    """Preço teórico pré-impostos de pagamento único na data final."""
    if not isfinite(valor_face) or valor_face <= 0:
        raise ValueError('Valor de face deve ser positivo.')
    if not isinstance(du_ate_vencimento, int) or du_ate_vencimento < 0:
        raise ValueError('DU deve ser inteiro não negativo.')
    return valor_face/(1+_taxa(taxa_aa))**(du_ate_vencimento/252)


def valor_liquido_aliquota_exemplo(principal: float, taxa_periodo: float, aliquota: float) -> float:
    """Modelo meramente didático: tributo somente sobre rendimentos positivos."""
    if principal <= 0 or not isfinite(principal):
        raise ValueError('Principal deve ser positivo.')
    _taxa(taxa_periodo)
    if not (0 <= aliquota <= 1):
        raise ValueError('Alíquota fora do intervalo [0,1].')
    rendimento=principal*taxa_periodo
    return principal + rendimento - aliquota*max(0.,rendimento)
