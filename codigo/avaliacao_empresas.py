"""Modelos didáticos originais para avaliação de ações e empresas.

Todas as taxas são frações efetivas anuais (0.12 = 12% a.a.).
Fluxos são pagos no FIM dos respectivos anos e expressos na mesma unidade monetária.
Resultados são condicionais às premissas, não recomendações de investimento.
"""
from __future__ import annotations
from math import isfinite
from typing import Sequence


def _finite(*args: float):
    if not all(isfinite(float(x)) for x in args):
        raise ValueError('Todos os parâmetros devem ser finitos')


def gordon(dividendo_proximo: float, retorno_exigido: float, crescimento: float) -> float:
    """P0 = D1/(Ke-g), válido apenas com Ke > g e g > -1."""
    _finite(dividendo_proximo, retorno_exigido, crescimento)
    if dividendo_proximo < 0 or crescimento <= -1 or retorno_exigido <= crescimento:
        raise ValueError('Exige D1>=0, g>-1 e Ke>g')
    return dividendo_proximo / (retorno_exigido - crescimento)


def ddm_duas_fases(dividendo_atual: float, crescimentos: Sequence[float],
                   ke: float, g_terminal: float) -> dict:
    """Crescimento anual explícito em cada período, seguido de Gordon no fim do ano N."""
    _finite(dividendo_atual, ke, g_terminal)
    if dividendo_atual < 0 or not crescimentos or ke <= g_terminal or g_terminal <= -1 or ke <= -1:
        raise ValueError('Parâmetros incompatíveis com o DDM em duas fases')
    d = float(dividendo_atual)
    divs=[]
    for g in crescimentos:
        _finite(g)
        if g <= -1:
            raise ValueError('Cada taxa de crescimento deve ser maior que -100%')
        d *= 1+g
        divs.append(d)
    n = len(divs)
    vp_divs = sum(x/(1+ke)**t for t,x in enumerate(divs,1))
    valor_terminal = gordon(divs[-1]*(1+g_terminal),ke,g_terminal)
    vp_terminal = valor_terminal/(1+ke)**n
    return {'dividendos':divs,'vp_dividendos':vp_divs,
            'terminal_no_ano_n':valor_terminal,'vp_terminal':vp_terminal,
            'preco':vp_divs+vp_terminal,'participacao_terminal':vp_terminal/(vp_divs+vp_terminal) if vp_divs+vp_terminal>0 else 0.0}


def capm(taxa_livre_risco: float, beta: float, premio_mercado: float) -> float:
    _finite(taxa_livre_risco, beta, premio_mercado)
    return taxa_livre_risco+beta*premio_mercado


def wacc(valor_equity: float, valor_divida: float, ke: float, kd: float, aliquota: float) -> float:
    """Pesos a valores de mercado; benefício fiscal simplificado da dívida."""
    _finite(valor_equity,valor_divida,ke,kd,aliquota)
    if valor_equity<0 or valor_divida<0 or valor_equity+valor_divida<=0 or not 0<=aliquota<=1 or ke<=-1 or kd<=-1:
        raise ValueError('Pesos, taxa de imposto ou custos de capital inválidos')
    t=valor_equity+valor_divida
    return valor_equity/t*ke + valor_divida/t*kd*(1-aliquota)


def fluxo_livre_firma(ebit: float, imposto: float, depreciacao: float, capex: float, delta_ncg: float) -> float:
    """FCFF = EBIT(1-T) + D&A - CAPEX - DeltaNCG, imposto normalizado."""
    _finite(ebit,imposto,depreciacao,capex,delta_ncg)
    if not 0<=imposto<=1 or depreciacao<0 or capex<0:
        raise ValueError('Imposto fora de [0,1] ou D&A/CAPEX negativos')
    return ebit*(1-imposto)+depreciacao-capex-delta_ncg


def fluxo_livre_acionista(lucro_liquido: float, depreciacao: float,
                          capex: float, delta_ncg: float, endividamento_liquido: float) -> float:
    """FCFE = LL + D&A - CAPEX - DeltaNCG + captação líquida de dívida."""
    _finite(lucro_liquido,depreciacao,capex,delta_ncg,endividamento_liquido)
    return lucro_liquido+depreciacao-capex-delta_ncg+endividamento_liquido


def avaliar_fcff(fluxos: Sequence[float], custo_medio_capital: float, g_terminal: float,
                  caixa_nao_operacional: float=0.0, divida_financeira: float=0.0,
                  acoes: float=1.0, outros_ajustes_liquidos: float=0.0) -> dict:
    """PV dos FCFF anos 1..N + TV_N, depois ponte EV -> patrimônio (equity).

    A ponte é simplificada; contingências, participações de minoritários, pensões etc.
    devem entrar em outros_ajustes_liquidos com sinal apropriado.
    """
    _finite(custo_medio_capital,g_terminal,caixa_nao_operacional,divida_financeira,acoes,outros_ajustes_liquidos)
    if not fluxos or custo_medio_capital<=g_terminal or g_terminal<=-1 or acoes<=0 or custo_medio_capital<=-1:
        raise ValueError('Horizonte, taxa ou quantidade de ações inválidos')
    if caixa_nao_operacional<0 or divida_financeira<0:
        raise ValueError('Use caixa e dívida brutos não negativos')
    if not all(isfinite(float(x)) for x in fluxos):
        raise ValueError('FCFF deve ser finito')
    n=len(fluxos)
    vp_exp=sum(cf/(1+custo_medio_capital)**i for i,cf in enumerate(fluxos,1))
    tv=fluxos[-1]*(1+g_terminal)/(custo_medio_capital-g_terminal)
    vp_tv=tv/(1+custo_medio_capital)**n
    ev=vp_exp+vp_tv
    equity=ev+caixa_nao_operacional-divida_financeira+outros_ajustes_liquidos
    return {'vp_explicito':vp_exp,'terminal_no_ano_n':tv,'vp_terminal':vp_tv,
            'valor_firma':ev,'valor_patrimonio':equity,
            'valor_acao':equity/acoes,
            'participacao_terminal':vp_tv/ev if ev!=0 else float('nan')}


def avaliar_fcfe(fluxos: Sequence[float], ke: float, g_terminal: float, acoes: float=1) -> float:
    """Valor de equity diretamente pelo FCFE, sem subtrair dívida novamente."""
    _finite(ke,g_terminal,acoes)
    if ke<=g_terminal or g_terminal<=-1 or acoes<=0 or not fluxos:
        raise ValueError('ke precisa exceder g_terminal e acoes positivas')
    n=len(fluxos)
    return (sum(cf/(1+ke)**i for i,cf in enumerate(fluxos,1)) +
           fluxos[-1]*(1+g_terminal)/(ke-g_terminal)/(1+ke)**n)/acoes


def crescimento_implicito_gordon(d1: float, preco: float, ke: float) -> float:
    _finite(d1,preco,ke)
    if preco<=0 or d1<0:
        raise ValueError('Preço positivo e D1 não negativo')
    g=ke-d1/preco
    if g<=-1 or g>=ke:
        raise ValueError('Taxa implícita fora do domínio de Gordon')
    return g


def participacao_valor_terminal(fluxos: Sequence[float], ke:float, g:float) -> float:
    return avaliar_fcff(fluxos,ke,g)['participacao_terminal']
