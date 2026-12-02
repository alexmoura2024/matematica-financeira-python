"""Capítulo 9 — auditoria de VPL e decisão de investimento.

Fluxos no fim de períodos igualmente espaçados; FC[0] é o caixa de hoje.
Taxas efetivas decimais > -1 por período, mesma unidade dos fluxos.
Modelos ilustrativos, não substituem projeções, orçamento nem avaliação de risco.
Reutiliza o núcleo historicamente verificado em codigo/vpl_investimentos.py.
"""
from __future__ import annotations
import csv
import math
from pathlib import Path
from typing import Sequence, Mapping
from codigo.vpl_investimentos import (vpl as _vpl_base,
    vpl_taxas_variaveis as _vpl_curva, diferenca_incremental as _incremental,
    valor_anual_equivalente as _vae, vpl_cenarios as _vpl_cenarios)
from .cap01 import FluxoCaixa, valor_presente_liquido as _vp_cap01

def _num(v, nome):
    if isinstance(v, bool): raise ValueError(f'{nome} deve ser número, não booleano')
    try: x=float(v)
    except (TypeError,ValueError,OverflowError) as e: raise ValueError(f'{nome} inválido') from e
    if not math.isfinite(x): raise ValueError(f'{nome} deve ser finito')
    return x

def _taxa(i):
    i=_num(i,'taxa');
    if i<=-1: raise ValueError('Taxa efetiva deve ser maior que -100%')
    return i

def _fluxos(seq):
    try: f=tuple(_num(x,'fluxo') for x in seq)
    except TypeError as e: raise ValueError('Fluxos devem formar sequência') from e
    if not f: raise ValueError('Fluxos não podem estar vazios')
    return f

def brl(v):
    x=_num(v,'valor')
    return ('-' if x<0 else '') + 'R$ '+f'{abs(x):,.2f}'.replace(',','#').replace('.',',').replace('#','.')

def auditar_vpl(fluxos:Sequence[float], taxa:float):
    """Tabela rastreável e reconciliação com núcleo histórico e módulo 1."""
    fs=_fluxos(fluxos);i=_taxa(taxa)
    ln=math.log1p(i)
    linhas=[]
    for t,fc in enumerate(fs):
        d=math.exp(-t*ln)
        vp=fc*d
        if not math.isfinite(vp): raise ValueError('Valor presente não representável')
        linhas.append(dict(periodo=t,fluxo=fc,fator_desconto=d,
                           valor_presente=vp,acumulado_vp=0.0))
    total=0.0
    for row in linhas:
        total=math.fsum([total,row['valor_presente']])
        row['acumulado_vp']=total
    valor=math.fsum(x['valor_presente'] for x in linhas)
    a=_vpl_base(i,fs)
    b=_vp_cap01([FluxoCaixa(t,fc) for t,fc in enumerate(fs)],i)
    tol=max(1e-7,abs(valor)*2e-10)
    if any(abs(valor-x)>tol for x in (a,b)):
        raise ArithmeticError('Divergência entre motores financeiros')
    return dict(vpl=valor,taxa=i,fluxos=fs,linhas=linhas,
                verificacoes={'nucleo_historico':a,'modulo_1':b,'aprovado':True},
                decisao=('cria valor' if valor>1e-7 else 'destrói valor' if valor < -1e-7 else 'marginal à TMA'))

def auditar_taxas_variaveis(fluxos:Sequence[float],taxas_intervalo:Sequence[float]):
    fs=_fluxos(fluxos);taxas=tuple(_taxa(t) for t in taxas_intervalo)
    if len(taxas)!=len(fs)-1:raise ValueError('Uma taxa por intervalo entre fluxos')
    linhas=[];ln_acum=0.0
    for t,fc in enumerate(fs):
        if t:ln_acum+=math.log1p(taxas[t-1])
        fator=math.exp(-ln_acum)
        linhas.append(dict(periodo=t,fluxo=fc,
                           taxa_intervalo=(taxas[t-1] if t else None),
                           fator_desconto=fator,valor_presente=fc*fator))
    valor=math.fsum(x['valor_presente'] for x in linhas)
    historico=_vpl_curva(taxas,fs)
    if not math.isclose(valor,historico,rel_tol=2e-10,abs_tol=1e-7):
        raise ArithmeticError('Divergência com curva histórica')
    return dict(vpl=valor,linhas=linhas,taxas=taxas)

def comparar_projetos(a:Sequence[float],b:Sequence[float],taxa:float):
    fa,fb=_fluxos(a),_fluxos(b);i=_taxa(taxa)
    inc=_incremental(fb,fa)
    av,bv,dv=(_vpl_base(i,z) for z in (fa,fb,inc))
    if not math.isclose(bv-av,dv,rel_tol=1e-10,abs_tol=1e-6):
        raise ArithmeticError('Falha de linearidade do VPL incremental')
    escolha='B' if dv>1e-7 else ('A' if dv < -1e-7 else 'indiferente pela TMA')
    return dict(vpl_a=av,vpl_b=bv,incremental=inc,vpl_incremental=dv,
                preferencia_condicional=escolha)

def analisar_sensibilidade(fluxos:Sequence[float],taxas:Sequence[float]):
    fs=_fluxos(fluxos);out=[]
    for taxa in taxas:
        r=auditar_vpl(fs,taxa)
        out.append(dict(taxa=r['taxa'],vpl=r['vpl'],decisao=r['decisao']))
    if not out:raise ValueError('Informe ao menos uma taxa')
    return out

def cenarios_ponderados(taxa:float,cenarios:Sequence[Mapping]):
    i=_taxa(taxa);rows=list(cenarios)
    if not rows:raise ValueError('Inclua cenários')
    pares=[];resultados=[];h=None
    for c in rows:
        nome=str(c['nome']);p=_num(c['probabilidade'],'probabilidade');f=_fluxos(c['fluxos'])
        if p<0 or p>1:raise ValueError('Probabilidade em [0,1]')
        if h is None:h=len(f)
        if len(f)!=h: raise ValueError('Cenários exigem horizonte alinhado')
        pares.append((p,f));resultados.append(dict(nome=nome,probabilidade=p,vpl=_vpl_base(i,f)))
    expected=_vpl_cenarios(i,pares)
    weighted=math.fsum(r['probabilidade']*r['vpl'] for r in resultados)
    if not math.isclose(expected,weighted,abs_tol=1e-7,rel_tol=1e-10):
        raise ArithmeticError('Cenários não reconciliam')
    return dict(vpl_medio=expected,cenarios=resultados,
                ressalva='Média de cenários não é VPL ajustado ao risco nem promessa de retorno')

def comparar_vae(a,b,taxa):
    """Apenas períodos uniformes, serviços comparáveis e hipótese de reposição."""
    fa,fb=_fluxos(a),_fluxos(b);i=_taxa(taxa)
    if min(len(fa),len(fb))<2:raise ValueError('Exige pelo menos um período futuro')
    return dict(vae_a=_vae(_vpl_base(i,fa),i,len(fa)-1),
                vae_b=_vae(_vpl_base(i,fb),i,len(fb)-1))

def exportar_csv(linhas:Sequence[Mapping],destino:str|Path):
    rows=[dict(x) for x in linhas]
    if not rows: raise ValueError('Não é possível exportar sem dados')
    keys=list(rows[0]);
    if any(set(r)!=set(keys) for r in rows):raise ValueError('Colunas inconsistentes')
    p=Path(destino);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=keys,delimiter=';');w.writeheader();w.writerows(rows)
    return p

def grafico_vpl(fluxos:Sequence[float],taxa:float,destino:str|Path|None=None):
    import matplotlib.pyplot as plt
    z=auditar_vpl(fluxos,taxa);r=z['linhas'];x=[q['periodo'] for q in r]
    f=[q['fluxo'] for q in r];p=[q['valor_presente'] for q in r]
    fig,ax=plt.subplots(figsize=(8.6,4.5))
    ax.bar([t-.18 for t in x],f,width=.34,label='Caixa nominal')
    ax.bar([t+.18 for t in x],p,width=.34,label='Valor presente')
    ax.axhline(0,color='black',linewidth=.8)
    ax.set_xlabel('Período (unidade da TMA)');ax.set_ylabel('R$')
    ax.set_title('Fluxos do projeto: nominal e presente');ax.legend()
    fig.tight_layout()
    if destino is not None:
        path=Path(destino);path.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(path,dpi=160)
    return fig,ax
