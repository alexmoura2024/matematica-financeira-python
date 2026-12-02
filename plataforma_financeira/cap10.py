"""Capítulo 10 — auditoria de TIR, TIRM e decisão pelo VPL.

Reutiliza os motores historicamente presentes em ``codigo.tir_modelos`` e
``plataforma_financeira.cap09``. Taxas periódicas efetivas em decimal; fluxos
igualmente espaçados e vistos de uma perspectiva explicitada pelo estudante.
Raízes polinomiais são candidatos numéricos, não certificação geral para grau alto.
Todos os exemplos são hipotéticos.
"""
from __future__ import annotations

import csv
from datetime import date
import math
from pathlib import Path
from collections.abc import Sequence, Mapping

import numpy as np

from codigo.tir_modelos import (
    tirs_reais as _tirs_reais, mudancas_sinal as _mudancas_sinal,
    tir_bissecao as _tir_bissecao, tirm as _tirm_historica,
    tir_datas as _tir_datas_historica,
)
from .cap09 import auditar_vpl as _auditar_vpl, comparar_projetos as _comparar_vpl


def _numero(x: object, nome: str) -> float:
    if isinstance(x, bool):
        raise ValueError(f'{nome}: booleano não é valor financeiro válido')
    try:
        v = float(x)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f'{nome}: número inválido') from exc
    if not math.isfinite(v):
        raise ValueError(f'{nome}: use número finito')
    return v


def _taxa(x: object, nome: str = 'taxa') -> float:
    v = _numero(x, nome)
    if v <= -1:
        raise ValueError(f'{nome}: taxa deve ser maior que -100%')
    return v


def _fluxos(seq: Sequence[float]) -> tuple[float, ...]:
    try:
        valores = tuple(_numero(x, 'fluxo') for x in seq)
    except TypeError as exc:
        raise ValueError('Forneça sequência de fluxos') from exc
    if len(valores) < 2:
        raise ValueError('São necessários ao menos dois períodos')
    return valores


def _perfil(fs: tuple[float, ...]) -> str:
    if fs[0] < 0 and any(x > 0 for x in fs[1:]) and all(x >= 0 for x in fs[1:]):
        return 'investimento_convencional'
    if fs[0] > 0 and any(x < 0 for x in fs[1:]) and all(x <= 0 for x in fs[1:]):
        return 'financiamento_convencional'
    if not any(x > 0 for x in fs) or not any(x < 0 for x in fs):
        return 'sem_fluxos_de_sinais_opostos'
    return 'nao_convencional'


def auditar_tir(fluxos: Sequence[float], tma: float = .10) -> dict:
    """Apresenta todas as raízes candidatas admissíveis, VPL/TMA e resíduos.

    O método legado usa o polinômio em x=1/(1+r), portanto evita faixas
    arbitrárias como [0%,100%]. Em graus elevados, raízes quase repetidas
    podem não ser numericamente separáveis; há aviso explícito.
    """
    fs = _fluxos(fluxos)
    k = _taxa(tma, 'TMA')
    if all(x == 0 for x in fs):
        return dict(fluxos=fs,tma=k,perfil='fluxo_nulo',
                    estado='nao_identificavel',quantidade=0,raizes=[],
                    mudancas_sinal=0,vpl_tma=0.0,decisao='indiferente em VPL, sem TIR identificável',
                    observacoes=['VPL é identicamente zero: toda taxa admissível é raiz.'])
    perfil = _perfil(fs)
    raizes = _tirs_reais(fs)
    escala = max(1.0, math.fsum(abs(x) for x in fs))
    rows = []
    for r in raizes:
        v = _auditar_vpl(fs,r)['vpl']
        resid = abs(v)/escala
        if resid > 1e-6:
            raise ArithmeticError('Raiz candidata não reconcilia com VPL')
        # Uma raiz tangente pode ser múltipla: avaliar P e P´ em x.
        x = 1/(1+r)
        coef = np.array(fs,dtype=float)/max(abs(z) for z in fs)
        deriv = math.fsum(t * coef[t] * x**(t-1) for t in range(1,len(fs)))
        aviso_tangencia = abs(deriv)<1e-5
        rows.append(dict(taxa=r,taxa_percentual=100*r,residuo_reais=v,
                         residuo_relativo=resid,possivel_raiz_multipla=aviso_tangencia))
    audit = _auditar_vpl(fs,k)
    if not rows:
        estado='sem_raiz_candidata'
    elif len(rows)==1:
        estado='uma_raiz_candidata'
    else:
        estado='multiplas_raizes'
    observacoes=['Critério decisório: VPL à TMA; TIR é indicador complementar.']
    if perfil=='nao_convencional':
        observacoes.append('Raízes não implicam monotonicidade nem escolha por maior TIR.')
    if any(x['possivel_raiz_multipla'] for x in rows):
        observacoes.append('Possível raiz tangente/múltipla; não usar apenas troca de sinal.')
    if len(fs)>13:
        observacoes.append('Polinômio de grau elevado: candidatos numéricos sem certificação de completude.')
    if perfil=='financiamento_convencional':
        observacoes.append('Sob a ótica do devedor, TIR positiva pode representar custo, não rendimento.')
    return dict(fluxos=fs,tma=k,perfil=perfil,estado=estado,
                mudancas_sinal=_mudancas_sinal(fs),quantidade=len(rows),
                raizes=rows,vpl_tma=audit['vpl'],decisao=audit['decisao'],
                observacoes=observacoes)


def bissecao_verificada(fluxos: Sequence[float], a: float, b: float) -> dict:
    fs = _fluxos(fluxos)
    lo,hi=_taxa(a,'extremo inferior'),_taxa(b,'extremo superior')
    if lo>=hi:
        raise ValueError('Intervalo deve ter a < b')
    va,vb=_auditar_vpl(fs,lo)['vpl'],_auditar_vpl(fs,hi)['vpl']
    taxa=_tir_bissecao(fs,lo,hi)
    res=_auditar_vpl(fs,taxa)['vpl']
    return dict(intervalo=(lo,hi),vpl_extremos=(va,vb),taxa=taxa,
                residuo=res,aviso='Bisseção não certifica raízes fora do intervalo')


def comparar_projetos_tir(a: Sequence[float], b: Sequence[float], tma: float) -> dict:
    fa,fb=_fluxos(a),_fluxos(b)
    k=_taxa(tma,'TMA')
    z=_comparar_vpl(fa,fb,k)
    da=auditar_tir(fa,k)
    db=auditar_tir(fb,k)
    di=auditar_tir(z['incremental'],k)
    return dict(vpl_a=z['vpl_a'],vpl_b=z['vpl_b'],
                vpl_incremental=z['vpl_incremental'],preferencia=z['preferencia_condicional'],
                tir_a=da['raizes'],tir_b=db['raizes'],tir_incremental=di['raizes'],
                aviso='Projetos excludentes: comparar o VPL incremental; TIRs não ordenam riqueza.')


def auditar_tirm(fluxos: Sequence[float], financiamento: float, reinvestimento: float) -> dict:
    fs=_fluxos(fluxos)
    f,j=_taxa(financiamento,'financiamento'),_taxa(reinvestimento,'reinvestimento')
    if not any(x>0 for x in fs) or not any(x<0 for x in fs):
        raise ValueError('TIRM exige entradas e saídas')
    n=len(fs)-1
    vp_neg=-math.fsum(v/(1+f)**t for t,v in enumerate(fs) if v<0)
    vf_pos=math.fsum(v*(1+j)**(n-t) for t,v in enumerate(fs) if v>0)
    if not math.isfinite(vp_neg) or not math.isfinite(vf_pos) or vp_neg<=0 or vf_pos<=0:
        raise ValueError('Valores agregados da TIRM inválidos')
    taxa=(vf_pos/vp_neg)**(1/n)-1
    historico=_tirm_historica(fs,f,j)
    if not math.isclose(taxa,historico,rel_tol=1e-11,abs_tol=1e-11):
        raise ArithmeticError('TIRM não coincide com motor histórico')
    return dict(tirm=taxa,vp_saidas=vp_neg,vf_entradas=vf_pos,
                financiamento=f,reinvestimento=j,horizonte=n,
                observacao='Hipóteses explícitas; não substitui VPL nem taxa observada.')


def auditar_tir_datas(fluxos: Sequence[float], datas: Sequence[date], a: float=-.90, b: float=2) -> dict:
    fs=_fluxos(fluxos)
    ds=tuple(datas)
    if len(ds)!=len(fs) or not all(isinstance(d,date) for d in ds):
        raise ValueError('Datas precisam corresponder aos fluxos')
    if any(d0>=d1 for d0,d1 in zip(ds,ds[1:])):
        raise ValueError('Datas devem ser crescentes')
    r=_tir_datas_historica(fs,ds,_taxa(a,'a'),_taxa(b,'b'))
    anos=[(d-ds[0]).days/365 for d in ds]
    res=math.fsum(v/(1+r)**y for v,y in zip(fs,anos))
    if abs(res)>max(1e-5,1e-8*math.fsum(abs(v) for v in fs)):
        raise ArithmeticError('TIR em datas não reconcilia')
    return dict(taxa_anual=r,base='ACT/365F',dias=(ds[-1]-ds[0]).days,
                intervalo=(a,b),residuo=res,
                observacao='Uma raiz no intervalo informado; nenhuma certificação fora dele.')


def curva_vpl(fluxos: Sequence[float], taxas: Sequence[float]) -> list[dict]:
    fs=_fluxos(fluxos)
    try:
        ts=tuple(_taxa(x) for x in taxas)
    except TypeError as exc:
        raise ValueError('Forneça uma sequência de taxas') from exc
    if not ts:raise ValueError('Informe ao menos uma taxa')
    return [dict(taxa=i,taxa_percentual=100*i,vpl=_auditar_vpl(fs,i)['vpl']) for i in ts]


def exportar_csv(linhas: Sequence[Mapping], caminho: str | Path) -> Path:
    rows=list(linhas)
    if not rows or not isinstance(rows[0],Mapping):
        raise ValueError('Tabela vazia ou inválida')
    chaves=list(rows[0].keys())
    if any(not isinstance(x,Mapping) or set(x.keys())!=set(chaves) for x in rows):
        raise ValueError('Colunas inconsistentes')
    p=Path(caminho)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=chaves,delimiter=';')
        writer.writeheader();writer.writerows(rows)
    return p


def grafico_tir(fluxos: Sequence[float], inicio: float=-.25, fim: float=.5,
                caminho: str | Path | None = None):
    a,b=_taxa(inicio),_taxa(fim)
    if a>=b:raise ValueError('Intervalo crescente obrigatório')
    import matplotlib.pyplot as plt
    fs=_fluxos(fluxos)
    taxas=np.linspace(a,b,401)
    valores=[_auditar_vpl(fs,float(x))['vpl'] for x in taxas]
    fig,ax=plt.subplots(figsize=(8.4,4.7))
    ax.plot(100*taxas,valores,label='VPL(r)')
    ax.axhline(0,linewidth=1,linestyle='--',color='gray')
    for row in auditar_tir(fs)['raizes']:
        r=row['taxa']
        if a<=r<=b:
            ax.scatter([100*r],[0],zorder=3)
            ax.annotate(f'{100*r:.2f}%',(100*r,0),xytext=(0,12),
                        textcoords='offset points',ha='center',fontsize=9)
    ax.set(xlabel='Taxa por período (%)',ylabel='VPL (unidade monetária do fluxo)',
           title='TIR: zeros da curva de VPL; não confundir raiz com decisão')
    ax.grid(alpha=.25);fig.tight_layout()
    if caminho is not None:
        p=Path(caminho);p.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(p,dpi=160)
    return fig,ax
