"""Capítulo 7: séries de pagamentos, rendas e valor temporal.

Todos os tempos são períodos inteiros t>=0, taxas efetivas decimais por período.
A data focal é t=0 salvo quando informada explicitamente. Modelos determinísticos,
sem tributos, crédito, inadimplência, tarifas ou calendário contratual real.
O código é didático; não é um motor de liquidação contratual.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Mapping, Sequence

from .cap01 import FluxoCaixa, valor_presente_liquido


def _num(v, nome: str) -> float:
    if isinstance(v, bool):
        raise ValueError(f'{nome}: não aceite booleano')
    try:
        x=float(v)
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError(f'{nome}: deve ser número finito') from e
    if not math.isfinite(x):
        raise ValueError(f'{nome}: deve ser número finito')
    return x


def _taxa(v) -> float:
    x=_num(v,'taxa efetiva decimal')
    if x <= -1:
        raise ValueError('A taxa deve ser maior que -100%')
    return x


def _inteiro(v,nome,*,minimo=0):
    if isinstance(v,bool) or not isinstance(v,int) or v<minimo:
        raise ValueError(f'{nome}: inteiro >= {minimo}')
    return v


def _positivo(v,nome):
    x=_num(v,nome)
    if x<=0:
        raise ValueError(f'{nome}: precisa ser positivo')
    return x


def brl(v):
    v=_num(v,'montante')
    return ('-' if v<0 else '') + 'R$ '+f'{abs(v):,.2f}'.replace(',', '#').replace('.', ',').replace('#','.')


def fator_vp(n:int, taxa:float):
    n=_inteiro(n,'n');i=_taxa(taxa)
    if n==0: return 0.0
    if i==0: return float(n)
    return -math.expm1(-n*math.log1p(i))/i


def fator_vf(n:int, taxa:float):
    n=_inteiro(n,'n');i=_taxa(taxa)
    if n==0: return 0.0
    if i==0: return float(n)
    return math.expm1(n*math.log1p(i))/i


def calendario_uniforme(parcela:float, n:int, *, modalidade:str='postecipada', carencia:int=0):
    """Datas: postecipada c+1..c+n; antecipada c..c+n-1.
    Para c=0 antecipada começa hoje. Nenhuma parcela em n=0.
    """
    p=_num(parcela,'parcela');n=_inteiro(n,'n');c=_inteiro(carencia,'carência')
    if modalidade not in ('postecipada','antecipada'):
        raise ValueError('Modalidade: postecipada ou antecipada')
    first=c+(1 if modalidade=='postecipada' else 0)
    return [FluxoCaixa(first+k,p) for k in range(n)]


def avaliar_fluxos(fluxos:Sequence[FluxoCaixa], taxa:float, *, data_focal:int=0):
    """Retorna VP em 0 e valor em data focal >=0; preserva sinais.
    Reconcilia o VP contra o motor do Capítulo 1.
    """
    i=_taxa(taxa);t0=_inteiro(data_focal,'data focal')
    fs=list(fluxos)
    if not fs: raise ValueError('Inclua ao menos um fluxo')
    linhas=[]
    for f in fs:
        if not isinstance(f,FluxoCaixa):raise ValueError('Fluxos devem ser FluxoCaixa')
        periodo=_num(f.periodo,'data do fluxo')
        if periodo<0 or not periodo.is_integer():
            raise ValueError('Datas do módulo 7 devem ser períodos inteiros não negativos')
        t=int(periodo)
        c=_num(f.valor,'valor do fluxo')
        v0=c*math.exp(-t*math.log1p(i))
        linhas.append(dict(periodo=t,fluxo=c,fator_desconto=math.exp(-t*math.log1p(i)),
                           vp_fluxo=v0,valor_data_focal=v0*math.exp(t0*math.log1p(i))))
    vp=math.fsum(x['vp_fluxo'] for x in linhas)
    vf=math.fsum(x['valor_data_focal'] for x in linhas)
    check=valor_presente_liquido(fs,i)
    if not math.isclose(vp,check,rel_tol=1e-9,abs_tol=1e-7):
        raise ArithmeticError('Valor presente incompatível com motor do Capítulo 1')
    if not math.isfinite(vp) or not math.isfinite(vf):
        raise ValueError('Excedeu limite numérico')
    return dict(vp=vp,valor_data_focal=vf,data_focal=t0,linhas=linhas)


def vp_uniforme(parcela:float, taxa:float, n:int, *,modalidade='postecipada', carencia=0):
    p=_num(parcela,'parcela');i=_taxa(taxa);n=_inteiro(n,'n');c=_inteiro(carencia,'carência')
    if modalidade not in ('postecipada','antecipada'):
        raise ValueError('Modalidade inválida')
    factor=fator_vp(n,i)
    z=p*factor*(1+i if modalidade=='antecipada' else 1)*math.exp(-c*math.log1p(i))
    if not math.isfinite(z):raise ValueError('Não representável')
    return z


def prestacao(vp:float,taxa:float,n:int,*,modalidade='postecipada',carencia=0):
    capital=_positivo(vp,'capital');n=_inteiro(n,'n',minimo=1)
    factor=vp_uniforme(1.,taxa,n,modalidade=modalidade,carencia=carencia)
    if factor<=0:raise ValueError('Fator inválido')
    return capital/factor


def vp_crescente(primeira:float,taxa:float,crescimento:float,n:int):
    p=_num(primeira,'primeira prestação');i=_taxa(taxa);g=_taxa(crescimento);n=_inteiro(n,'n')
    if n==0:return 0.
    if i==g:return p*n/(1+i)
    dif=math.log1p((g-i)/(1+i))
    # Estável também quando i≈g (evita cancelamento de grandes números).
    result=p*(-math.expm1(n*dif))/(i-g)
    if not math.isfinite(result):raise ValueError('Valor não representável')
    return result


def vp_perpetuidade(primeira:float,taxa:float,*,crescimento:float=0.):
    p=_positivo(primeira,'primeiro pagamento');i=_taxa(taxa);g=_taxa(crescimento)
    if i<=g:raise ValueError('A perpetuidade só converge para taxa > crescimento')
    return p/(i-g)


def taxa_implicita_uniforme(vp:float,parcela:float,n:int,*,
                           modalidade='postecipada',carencia=0,
                           limite_inferior=-0.5,limite_superior=1.,tol=1e-11):
    """Raiz única para P>0, VP>0, n>=1, primeira parcela futura.
    Intervalo explícito: se não contiver raiz, erro (não extrapolamos).
    """
    capital=_positivo(vp,'capital');p=_positivo(parcela,'parcela')
    n=_inteiro(n,'n',minimo=1);c=_inteiro(carencia,'carência')
    lo=_taxa(limite_inferior);hi=_taxa(limite_superior)
    if not lo<hi:raise ValueError('Intervalo inválido')
    if modalidade=='antecipada' and c==0 and n==1:
        raise ValueError('Parcela única em t=0 não identifica taxa')
    def f(i):return vp_uniforme(p,i,n,modalidade=modalidade,carencia=c)-capital
    flo=f(lo);fhi=f(hi)
    if abs(flo) <= tol:return lo
    if abs(fhi) <= tol:return hi
    if flo*fhi>0:raise ValueError('Sem solução no intervalo pesquisado')
    for _ in range(150):
        mid=(lo+hi)/2
        fm=f(mid)
        if abs(fm)<=tol or hi-lo<=tol:return mid
        if flo*fm>0:lo,flo=mid,fm
        else:hi=mid
    return (lo+hi)/2


def resumo_uniforme(parcela:float,n:int,taxa:float,*,modalidade='postecipada',carencia=0):
    fs=calendario_uniforme(parcela,n,modalidade=modalidade,carencia=carencia)
    if not fs:raise ValueError('n deve ser >=1')
    # Data focal n+c: permite comparar postecipada/antecipada na mesma data.
    target=n+carencia
    raw=avaliar_fluxos(fs,taxa,data_focal=target)
    closed=vp_uniforme(parcela,taxa,n,modalidade=modalidade,carencia=carencia)
    if not math.isclose(raw['vp'],closed,rel_tol=1e-9,abs_tol=1e-7):
        raise ArithmeticError('Inconsistência fórmula x cronograma')
    raw.update(vp_formula=closed,parcelas=n,modalidade=modalidade,carencia=carencia,
               soma_nominal=parcela*n,fluxos=fs)
    return raw


def exportar_csv(linhas:Sequence[Mapping],destino:str|Path):
    rows=[dict(r) for r in linhas]
    if not rows:raise ValueError('Tabela vazia')
    headers=list(rows[0])
    if any(set(r)!=set(headers) for r in rows):raise ValueError('Colunas inconsistentes')
    path=Path(destino);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=headers,delimiter=';')
        w.writeheader();w.writerows(rows)
    return path


def grafico_cronograma(linhas:Sequence[Mapping],destino:str|Path|None=None):
    import matplotlib.pyplot as plt
    rows=list(linhas)
    if not rows:raise ValueError('Tabela vazia')
    x=[_inteiro(int(r['periodo']),'período') for r in rows]
    y=[_num(r['fluxo'],'fluxo') for r in rows]
    pv=[_num(r['vp_fluxo'],'valor presente') for r in rows]
    fig,ax=plt.subplots(figsize=(8,4.5))
    ax.axhline(0,lw=1,color='black')
    ax.vlines(x,[0]*len(y),y,linewidth=2)
    ax.scatter(x,y,label='Fluxo na data')
    ax.scatter(x,pv,marker='s',label='Valor presente individual')
    ax.set(xlabel='Período',ylabel='Valor (R$)',title='Fluxos periódicos e valores presentes')
    ax.legend();ax.grid(alpha=.22)
    fig.tight_layout()
    if destino is not None:
        p=Path(destino);p.parent.mkdir(parents=True,exist_ok=True);fig.savefig(p,dpi=180)
    return fig,ax
