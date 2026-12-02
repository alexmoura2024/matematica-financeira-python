"""Capítulo 8 — simulador auditável de SAC e Price.

Taxa efetiva decimal constante por período, prestações ao fim do período.
Extras após a prestação ordinária. Sem indexação, atraso, impostos ou centavos
arredondados a cada etapa. A taxa implícita não é CET regulatório.
"""
from __future__ import annotations
import csv
import math
from pathlib import Path
from collections.abc import Mapping, Sequence
from codigo.amortizacao import cronograma, resumo, prestacao_price, taxa_implicita_periodica


def _finito(x, nome, minimo=None):
    if isinstance(x, bool):
        raise ValueError(f"{nome}: valor inválido")
    try:
        x=float(x)
    except (ValueError, TypeError, OverflowError) as err:
        raise ValueError(f"{nome}: número necessário") from err
    if not math.isfinite(x) or (minimo is not None and x<minimo):
        raise ValueError(f"{nome}: número finito >= {minimo}")
    return x


def brl(x):
    x=_finito(x,'valor')
    return ('-' if x<0 else '') + 'R$ ' + f'{abs(x):,.2f}'.replace(',', '#').replace('.', ',').replace('#','.')


def auditar_cronograma(linhas:Sequence[Mapping], principal:float, taxa:float, *,
                       tolerancia=1e-6):
    """Confronta todos os saldos e reconcilia cada prestação, extra e VP.

    IMPORTANTE: teste de identidades matemáticas, não certificado de contrato.
    """
    capital=_finito(principal,'principal',0)
    if capital<=0: raise ValueError('principal positivo necessário')
    i=_finito(taxa,'taxa',0)
    tol=_finito(tolerancia,'tolerancia',0)
    if not linhas: raise ValueError('cronograma sem linhas')
    anterior=capital
    total_amort=total_juros=total_prest=total_extra=0.0
    vp=0.0
    for t,linha in enumerate(linhas,1):
        campos=('saldo_inicial','juros','amortizacao','prestacao',
                'extra','desembolso','saldo_final')
        vals={campo:_finito(linha[campo], campo, 0) for campo in campos}
        b,j,a,p,e,d,bf=[vals[k] for k in campos]
        margem=max(tol, capital*1e-9)
        def exigir(ok, mensagem):
            if not ok:raise ArithmeticError(f'Mês {t}: {mensagem}')
        exigir(linha['periodo']==t, 'período fora de sequência')
        exigir(abs(b-anterior)<=margem, 'saldo inicial difere do saldo anterior')
        exigir(abs(j-b*i)<=margem, 'juros não conferem')
        exigir(abs(p-j-a)<=margem, 'prestação não reconcilia')
        exigir(abs(d-p-e)<=margem, 'desembolso não reconcilia')
        exigir(abs(bf-(b-a-e))<=margem, 'saldo final inconsistente')
        exigir(bf<=b+margem, 'saldo devedor aumentou sem justificativa')
        anterior=bf
        total_amort+=a;total_juros+=j;total_prest+=p;total_extra+=e
        vp+=d/(1+i)**t
    margem=max(tol, capital*1e-9)
    if abs(anterior)>margem:raise ArithmeticError('Saldo final não zerou')
    if abs(total_amort+total_extra-capital)>margem:
        raise ArithmeticError('Total de amortizações não reconcilia')
    if abs(total_prest+total_extra-capital-total_juros)>margem:
        raise ArithmeticError('Juros totais não reconciliam')
    if abs(vp-capital)>margem:
        raise ArithmeticError('VP dos pagamentos difere do capital')
    return dict(aprovado=True,parcelas=len(linhas),principal=capital,
                amortizacoes=total_amort,extras=total_extra,juros=total_juros,
                desembolso=total_prest+total_extra,saldo_final=anterior,
                vp_pagamentos=vp,desvio_vp=vp-capital)


def simular(principal:float,taxa:float,n:int,*,sistema='PRICE',
            extras:Mapping[int,float]|None=None,estrategia='reduzir_prazo',
            tarifa_inicial:float=0,seguro_periodico:float=0):
    """Gera plano, reconciliação e custo implícito do caixa recebido.

    Tarifa deduzida na data 0; seguro pago em cada vencimento efetivo.
    Descontos contratuais e vencimentos irregulares não modelados.
    """
    L=_finito(principal,'principal',0)
    if L<=0: raise ValueError('Principal positivo obrigatório')
    i=_finito(taxa,'taxa',0)
    tarifa=_finito(tarifa_inicial,'tarifa inicial',0)
    seguro=_finito(seguro_periodico,'seguro periódico',0)
    if tarifa>=L:raise ValueError('Tarifa não pode consumir todo o principal')
    linhas=cronograma(L,i,n,sistema=sistema,extras=extras,estrategia=estrategia)
    auditoria=auditar_cronograma(linhas,L,i)
    liquido=L-tarifa
    saidas=[float(l['desembolso'])+seguro for l in linhas]
    taxa_custo=taxa_implicita_periodica(liquido,saidas)
    if not math.isclose(sum(saidas), auditoria['desembolso']+seguro*len(saidas),abs_tol=1e-5):
        raise ArithmeticError('Fluxos líquidos não reconciliam')
    return dict(linhas=linhas,auditoria=auditoria,principal=L,taxa=i,
                sistema=sistema.upper(),estrategia=estrategia,
                tarifa_inicial=tarifa,seguro_periodico=seguro,
                caixa_liquido=liquido,saidas=saidas,
                taxa_implicita=taxa_custo,
                taxa_anual_implicita=math.expm1(12*math.log1p(taxa_custo)),
                juros=auditoria['juros'],
                desembolso_total_com_seguro=sum(saidas),
                numero_prestacoes=len(linhas))


def comparar_cenarios(principal:float,taxa:float,n:int,*,
                      extras:Mapping[int,float]|None=None):
    """Compara SAC/Price, com e sem extra e com duas estratégias de quitação."""
    saida=[]
    for sistema in ('SAC','PRICE'):
        for politica in ('sem_extra','reduzir_prazo','reduzir_prestacao'):
            ativo={} if politica=='sem_extra' else extras
            modo='reduzir_prazo' if politica=='sem_extra' else politica
            z=simular(principal,taxa,n,sistema=sistema,extras=ativo,estrategia=modo)
            saida.append(dict(sistema=sistema,cenario=politica,
                              meses=z['numero_prestacoes'],
                              primeira_prestacao=z['linhas'][0]['prestacao'],
                              juros=z['juros'],
                              total_pago=z['auditoria']['desembolso'],
                              vp=z['auditoria']['vp_pagamentos'],
                              extraordinario=z['auditoria']['extras']))
    return saida


def exportar_csv(linhas:Sequence[Mapping],arquivo:str|Path):
    if not linhas:raise ValueError('Não é possível exportar tabela vazia')
    tabelas=[dict(x) for x in linhas]
    chaves=list(tabelas[0])
    if any(set(t)!=set(chaves) for t in tabelas):
        raise ValueError('Inconsistência de colunas')
    arq=Path(arquivo);arq.parent.mkdir(parents=True,exist_ok=True)
    with arq.open('w',encoding='utf-8-sig',newline='') as h:
        escritor=csv.DictWriter(h,fieldnames=chaves,delimiter=';')
        escritor.writeheader();escritor.writerows(tabelas)
    return arq


def grafico_comparativo(cenarios:Sequence[Mapping],destino:str|Path|None=None):
    import matplotlib.pyplot as plt
    itens=list(cenarios)
    if not itens:raise ValueError('É necessária ao menos uma comparação')
    labels=[f"{x['sistema']} / {x['cenario']}" for x in itens]
    juros=[_finito(x['juros'],'juros',0) for x in itens]
    fig,ax=plt.subplots(figsize=(8.4,4.4))
    ax.barh(labels,juros)
    ax.set_xlabel('Juros nominais totais (R$) — sem tarifas')
    ax.set_title('SAC e Price: impacto das amortizações extraordinárias')
    ax.invert_yaxis();fig.tight_layout()
    if destino is not None:
        arq=Path(destino);arq.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(arq,dpi=150)
    return fig,ax
