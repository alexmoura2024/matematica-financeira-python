"""Capítulo 4 — Calendários, frações de ano e Taxa DI (MODELO DIDÁTICO).

Convenções implementadas: ACT/360, ACT/365F, 30E/360, dias úteis [início,fim)
com feriados fornecidos pelo usuário. Não contém calendário oficial de B3 ou
Anbima; nenhuma simulação é precificação contratual/regulatória.
Taxas anuais em decimais: 0.11 = 11%; percentual da DI: 1.10 = 110%.
"""
from __future__ import annotations
import csv
import math
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Sequence

from .cap01 import valor_futuro


def _numero(x, nome: str) -> float:
    if isinstance(x, bool):
        raise ValueError(f'{nome}: informe número real, não booleano')
    try:
        v = float(x)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f'{nome}: informe número real') from exc
    if not math.isfinite(v):
        raise ValueError(f'{nome}: valor deve ser finito')
    return v


def _datas(inicio: date, fim: date) -> None:
    if type(inicio) is not date or type(fim) is not date:
        raise TypeError('As datas devem ser datetime.date sem horário')
    if fim < inicio:
        raise ValueError('A data final não pode ser anterior à inicial')


def _feriados(feriados: Iterable[date] | None) -> set[date]:
    if feriados is None:
        raise ValueError('Informe explicitamente a lista de feriados; [] significa hipótese sem feriados')
    try:
        conjunto = set(feriados)
    except TypeError as exc:
        raise TypeError('Feriados precisam ser datas iteráveis') from exc
    if any(type(d) is not date for d in conjunto):
        raise TypeError('Cada feriado deve ser datetime.date')
    return conjunto


def dias_corridos(inicio: date, fim: date) -> int:
    """Intervalo [início,fim) em duração; equivale a excluir início e incluir fim."""
    _datas(inicio, fim)
    return (fim-inicio).days


def dias_30e_360(inicio: date, fim: date) -> int:
    """Regra europeia 30E/360: dias 31 substituídos por 30; sem ajuste especial fevereiro."""
    _datas(inicio, fim)
    return (fim.year-inicio.year)*360 + (fim.month-inicio.month)*30 + min(fim.day,30)-min(inicio.day,30)


def fracao_ano(inicio: date, fim: date, convencao: str) -> float:
    _datas(inicio, fim)
    chave = str(convencao).upper().strip()
    if chave == 'ACT/360': return dias_corridos(inicio, fim)/360
    if chave == 'ACT/365F': return dias_corridos(inicio, fim)/365
    if chave == '30E/360': return dias_30e_360(inicio, fim)/360
    raise ValueError('Convenção inválida: ACT/360, ACT/365F ou 30E/360')


def datas_uteis(inicio: date, fim: date, *, feriados: Iterable[date] | None) -> list[date]:
    """Segunda–sexta [início,fim), descontando EXPLICITAMENTE feriados."""
    _datas(inicio, fim)
    livres = _feriados(feriados)
    return [inicio+timedelta(days=k) for k in range((fim-inicio).days)
            if (inicio+timedelta(days=k)).weekday()<5 and (inicio+timedelta(days=k)) not in livres]


def dias_uteis(inicio: date, fim: date, *, feriados: Iterable[date] | None) -> int:
    return len(datas_uteis(inicio, fim, feriados=feriados))


def montante_calendario(capital: float, taxa_anual: float, inicio: date, fim: date,
                       convencao: str, regime: str='composto') -> float:
    """Modelo anual contratado. Regime composto usa VF do módulo 1."""
    c = _numero(capital, 'capital'); i = _numero(taxa_anual, 'taxa anual')
    if c <= 0: raise ValueError('Capital deve ser positivo')
    tau = fracao_ano(inicio, fim, convencao)
    if regime == 'composto':
        if i <= -1: raise ValueError('Taxa composta deve ser maior que -100%')
        return valor_futuro(c, i, tau)
    if regime == 'simples':
        fator = 1+i*tau
        if fator <= 0: raise ValueError('O fator simples deve permanecer positivo')
        return c*fator
    raise ValueError('regime: simples ou composto')


def montante_252(capital: float, taxa_anual: float, inicio: date, fim: date,
                 *, feriados: Iterable[date] | None) -> float:
    """Modelo (1+i_a)^(d_úteis/252), dependente do calendário fornecido."""
    d = dias_uteis(inicio, fim, feriados=feriados)
    return valor_futuro(_numero(capital,'capital'), _numero(taxa_anual,'taxa'), d/252)


def fator_di(taxas_anuais: Iterable[float], percentual_di: float=1.0) -> float:
    """Modelo didático: produto de 1+p*((1+DI_k)^(1/252)-1)."""
    p = _numero(percentual_di, 'percentual do DI')
    if p < 0: raise ValueError('Percentual deve ser não negativo')
    soma_log = 0.0
    for taxa in taxas_anuais:
        t = _numero(taxa, 'taxa DI anual')
        if t <= -1: raise ValueError('A taxa DI deve ser maior que -100%')
        incremento = math.expm1(math.log1p(t)/252)
        fator = 1+p*incremento
        if fator <= 0: raise ValueError('Fator diário deve ser positivo')
        soma_log += math.log(fator)
    return math.exp(soma_log)


def acumular_serie_di(registros: Sequence[tuple[date,float]], inicio: date, fim: date,
                      *, feriados: Iterable[date] | None, percentual_di:float=1.0,
                      capital:float=100000.0) -> list[dict]:
    """Só acumula quando existe EXATAMENTE uma observação para cada data útil.

    Proíbe séries com dias faltantes, duplicados, fora do período ou sem ordenação.
    Cada taxa anual refere-se ao seu próprio dia útil; cenários hipotéticos.
    """
    esperadas = datas_uteis(inicio, fim, feriados=feriados)
    recebidas = list(registros)
    datas = []
    taxas = []
    for linha in recebidas:
        if not isinstance(linha, (tuple,list)) or len(linha)!=2:
            raise ValueError('Use pares (data útil, taxa DI anual decimal)')
        dia,taxa = linha
        if type(dia) is not date: raise TypeError('Data deve ser datetime.date')
        datas.append(dia)
        taxas.append(_numero(taxa, 'DI anual'))
    if datas != esperadas:
        raise ValueError('A série deve conter cada dia útil uma vez, em ordem, sem lacunas ou extras')
    c=_numero(capital,'capital')
    if c <= 0: raise ValueError('Capital deve ser positivo')
    p=_numero(percentual_di,'percentual')
    if p < 0: raise ValueError('Percentual deve ser não negativo')
    linhas=[]; f=1.0
    for k,(dia,taxa) in enumerate(zip(datas,taxas),1):
        if taxa <= -1: raise ValueError('DI anual deve ser maior que -100%')
        incremento=math.expm1(math.log1p(taxa)/252)
        fator=1+p*incremento
        if fator <= 0: raise ValueError('Fator DI diário não positivo')
        f *= fator
        if not math.isfinite(f): raise ValueError('Acúmulo fora da faixa numérica')
        linhas.append({'dia':dia.isoformat(),'dia_util':k,'di_anual':taxa,
                       'percentual_di':p,'fator_dia':fator,'fator_acumulado':f,
                       'saldo':c*f})
    return linhas


def exportar_csv(linhas: Iterable[dict], caminho:str|Path) -> Path:
    """CSV com ponto decimal para interoperabilidade, separador ponto e vírgula."""
    registros=list(linhas)
    if not registros: raise ValueError('Não há linhas a exportar')
    colunas=list(registros[0].keys())
    destino=Path(caminho);destino.parent.mkdir(parents=True,exist_ok=True)
    with destino.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=colunas,delimiter=';')
        w.writeheader(); w.writerows(registros)
    return destino


def grafico_convencoes(capital:float,taxa_anual:float,inicio:date,fim:date,
                       *,destino:str|Path|None=None):
    """Figura comparativa de montantes simples por três convenções (hipóteses explícitas)."""
    import matplotlib.pyplot as plt
    nomes=('ACT/360','ACT/365F','30E/360')
    montantes=[montante_calendario(capital,taxa_anual,inicio,fim,n,'simples') for n in nomes]
    fig,ax=plt.subplots(figsize=(7.3,4.1))
    ax.bar(nomes,[v-capital for v in montantes])
    ax.set_title('Juros simples por convenção — cenário hipotético')
    ax.set_xlabel('Convenção temporal')
    ax.set_ylabel('Juros (R$)')
    fig.tight_layout()
    if destino is not None:
        p=Path(destino);p.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(p,dpi=190)
    return fig,ax
