"""Convenções para ensino: ACT/360, ACT/365F, 30E/360 e DI.

Nenhuma função implementa TODAS as práticas de um mercado específico.
Ao usar dias úteis é OBRIGATÓRIO informar a lista de feriados
adequada ao instrumento, além da convenção de inclusão de datas.
Taxas em forma decimal anual efetiva, não percentuais (0.11 = 11%).
"""
from datetime import date
from math import exp, isfinite, log1p
from typing import Iterable


def _validar_datas(inicio: date, fim: date):
    if not isinstance(inicio, date) or not isinstance(fim, date):
        raise TypeError('As datas devem ser datetime.date')
    if fim < inicio:
        raise ValueError('fim deve ser posterior ou igual a inicio')


def dias_corridos(inicio: date, fim: date) -> int:
    """Diferença civil em dias: início excluído e fim incluído (mesmo total)."""
    _validar_datas(inicio, fim)
    return (fim-inicio).days


def dias_30e_360(inicio: date, fim: date) -> int:
    """30E/360 europeu: substituir o dia 31 por dia 30 em ambas datas."""
    _validar_datas(inicio, fim)
    d0, d1 = min(inicio.day, 30), min(fim.day, 30)
    return 360*(fim.year-inicio.year)+30*(fim.month-inicio.month)+(d1-d0)


def fracao_ano(inicio: date, fim: date, convencao: str) -> float:
    """Retorna fração do ano: ACT/360, ACT/365F ou 30E/360."""
    _validar_datas(inicio, fim)
    nome = convencao.upper()
    if nome == 'ACT/360': return dias_corridos(inicio,fim)/360
    if nome == 'ACT/365F': return dias_corridos(inicio,fim)/365
    if nome == '30E/360': return dias_30e_360(inicio,fim)/360
    raise ValueError('Convenção não implementada. Use ACT/360, ACT/365F ou 30E/360.')


def dias_uteis(inicio: date, fim: date, *, feriados: Iterable[date] | None) -> int:
    """Seg-sex com feriados explícitos, intervalo [inicio, fim).

    A função NÃO carrega calendário B3/ANBIMA automaticamente.
    `feriados=[]` é permitido somente como hipótese didática explícita.
    """
    _validar_datas(inicio, fim)
    if feriados is None:
        raise ValueError('Informe explicitamente a lista de feriados do calendário adotado.')
    import numpy as np
    lista = []
    for d in feriados:
        if not isinstance(d, date):
            raise TypeError('Feriados devem ser objetos datetime.date.')
        lista.append(np.datetime64(d.isoformat(), 'D'))
    return int(np.busday_count(inicio.isoformat(), fim.isoformat(), holidays=lista))


def fator_efetivo_anual(taxa_efetiva: float, fracao: float) -> float:
    """F=(1+i_a)^fracao no modelo composto explicitamente acordado."""
    if not isfinite(taxa_efetiva) or not isfinite(fracao):
        raise ValueError('Entradas devem ser finitas.')
    if taxa_efetiva <= -1 or fracao < 0:
        raise ValueError('taxa > -100%, fração não negativa.')
    return exp(fracao*log1p(taxa_efetiva))


def juros_simples_base(capital: float, taxa_anual_simples: float,
                       inicio: date, fim: date, convencao: str) -> float:
    """Montante sob juros simples, com a convenção indicada de fração de ano."""
    if not (isfinite(capital) and isfinite(taxa_anual_simples)):
        raise ValueError('Entradas devem ser finitas')
    return capital*(1+taxa_anual_simples*fracao_ano(inicio,fim,convencao))


def fator_di(taxas_anuais: Iterable[float], percentual: float = 1.0) -> float:
    """Fator produto (1+p*((1+DI_k)^(1/252)-1)).

    `percentual=1.10` significa 110% dos incrementos diários DI.
    Simplificação didática; regras de arredondamento dependem do ativo.
    """
    if not isfinite(percentual) or percentual < 0:
        raise ValueError('percentual deve ser finito e não negativo.')
    f = 1.0
    for a in taxas_anuais:
        if not isfinite(a) or a <= -1:
            raise ValueError('Cada DI anual deve ser finita e maior que -100%.')
        diario = exp(log1p(a) / 252) - 1
        fator_dia = 1 + percentual * diario
        if fator_dia <= 0:
            raise ValueError('Fator diário não positivo; cheque taxa e percentual.')
        f *= fator_dia
    return f
