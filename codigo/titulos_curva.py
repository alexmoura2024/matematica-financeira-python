"""Modelos matemáticos originais de precificação de títulos sem opção embutida.

Taxas em FRAÇÃO decimal por ano efetivo: 0.12 = 12% a.a.
Tempos em anos de 252 dias úteis CONVENCIONAIS quando explicitado.
Fluxos financeiros no final de cada tempo. Não substitui regras oficiais
para PU, VNA, cupom, cálculo de calendário nem preços executáveis.
"""
from math import isfinite


def _rate(rate):
    v = float(rate)
    if not isfinite(v) or v <= -1.0:
        raise ValueError("Taxa finita e > -100% requerida")
    return v


def _schedule(cashflows, times):
    c = tuple(float(x) for x in cashflows)
    t = tuple(float(x) for x in times)
    if len(c) != len(t) or not c or any(not isfinite(x) for x in c):
        raise ValueError("Fluxos finitos e períodos de mesmo comprimento")
    if any(not isfinite(v) or v <= 0 for v in t) or any(t[j] <= t[j-1] for j in range(1,len(t))):
        raise ValueError("Prazos positivos, finitos, estritamente crescentes")
    if any(x < 0 for x in c) or not any(x > 0 for x in c):
        raise ValueError("Fluxos de renda fixa não negativos com algum positivo")
    return c, t


def fator_desconto(taxa_spot, tempo_anos):
    """(1+s_t)^-t com tempo fracionário em anos padronizados."""
    r = _rate(taxa_spot)
    t = float(tempo_anos)
    if not isfinite(t) or t < 0:
        raise ValueError("Tempo não negativo, finito")
    return (1+r)**(-t)


def preco_plano(cashflows, times, ytm):
    """Preço teórico integral sob YTM efetiva anual (sem custos)."""
    c,t = _schedule(cashflows,times)
    y=_rate(ytm)
    return sum(cf*(1+y)**(-time) for cf,time in zip(c,t))


def preco_spot(cashflows, times, spots):
    """Preço sob curva zero-cupom; cada spot em fração anual da maturidade."""
    c,t = _schedule(cashflows,times)
    s=tuple(spots)
    if len(s)!=len(t):
        raise ValueError("Precisamos de uma spot para cada prazo")
    return sum(cf*fator_desconto(rate,time) for cf,time,rate in zip(c,t,s))


def taxa_forward(spot_inicio, spot_fim, inicio, fim):
    """Taxa forward EFETIVA por ano para intervalo (inicio,fim).
    (1+f)^(fim-inicio)=(1+s_fim)^fim/(1+s_inicio)^inicio.
    Não é previsão física ou taxa livre de risco operacional.
    """
    s1 = _rate(spot_inicio)
    s2 = _rate(spot_fim)
    t1,t2=float(inicio),float(fim)
    if not (isfinite(t1) and isfinite(t2) and 0 <= t1 < t2):
        raise ValueError("Prazos devem cumprir 0 <= inicio < fim")
    return ((1+s2)**t2/(1+s1)**t1)**(1/(t2-t1))-1


def spot_por_bootstrap_2anos(preco_2anos, cupom_ano, valor_face, spot_1ano):
    """Exemplo de bootstrap com pagamentos anuais nos anos 1 e 2.
    P=C/(1+s1)+(F+C)/(1+s2)^2.
    """
    p,c,f = float(preco_2anos),float(cupom_ano),float(valor_face)
    s1=_rate(spot_1ano)
    if not all(isfinite(z) for z in (p,c,f)) or p<=0 or c<0 or f<=0:
        raise ValueError("Preço e face positivos e cupom não negativo")
    residual=p-c/(1+s1)
    if residual<=0:
        raise ValueError("Preço líquido do primeiro cupom não positivo")
    return ((f+c)/residual)**.5-1


def duration_convexidade(cashflows,times,ytm):
    """Retorna D_Macaulay (anos), D_mod (anos), convexidade (anos^2).
    Derivadas exatas quando um único y efetivo anual desloca-se em paralelo.
    """
    c,t=_schedule(cashflows,times)
    y=_rate(ytm)
    prices=[v/(1+y)**tau for v,tau in zip(c,t)]
    p=sum(prices)
    dmac=sum(tau*pv for tau,pv in zip(t,prices))/p
    dmod=dmac/(1+y)
    conv=sum(tau*(tau+1)*pv for tau,pv in zip(t,prices))/(p*(1+y)**2)
    return dmac,dmod,conv


def dv01(cashflows,times,ytm,delta=.0001):
    """Sensibilidade de preço a 1 ponto-base, diferença central positiva."""
    y=_rate(ytm)
    if not isfinite(delta) or delta<=0 or y-delta<=-1:
        raise ValueError("Choque de taxa inválido")
    return (preco_plano(cashflows,times,y-delta)-preco_plano(cashflows,times,y+delta))/2


def variacao_aproximada(cashflows,times,ytm,delta,ordem=2):
    """Retorno relativo aproximado do preço (duração + convexidade)."""
    if not isfinite(delta) or ytm+delta<=-1:
        raise ValueError("Choque invalido")
    if ordem not in (1,2):
        raise ValueError("ordem 1 ou 2")
    _,d,c=duration_convexidade(cashflows,times,ytm)
    return -d*delta + (.5*c*delta**2 if ordem==2 else 0)


def pu_zero_252(face, taxa_aa, dias_uteis):
    """Caso prefixado sem cupom, prazo em DU; NAO gera PU oficial."""
    f=float(face)
    if not isfinite(f) or f<=0 or not isinstance(dias_uteis,int) or dias_uteis<0:
        raise ValueError("Face e DU inválidos")
    return f*fator_desconto(taxa_aa,dias_uteis/252)
