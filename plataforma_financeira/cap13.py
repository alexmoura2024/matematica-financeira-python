"""Capítulo 13 — Auditor didático de avaliação de ações e empresas (R15).

Somente hipóteses simuladas. Taxas efetivas anuais EM FRAÇÃO; dividendos no
fim do ano; FCFF/FCFE, dívida e caixa na mesma unidade; ações nessa unidade
correspondente (p.ex. milhões de R$ e milhões de ações -> R$/ação).

Reutiliza codigo.avaliacao_empresas (motor histórico), sem produzir cotação,
laudo CVM, recomendação ou preços reais de mercado.
"""
from __future__ import annotations
import csv
from math import isfinite
from pathlib import Path
from codigo import avaliacao_empresas as motor


def _n(v, nome='valor'):
    if isinstance(v, bool):
        raise ValueError(f'{nome} deve ser número real, não bool')
    try: x=float(v)
    except (TypeError, ValueError, OverflowError): raise ValueError(f'{nome} deve ser número real finito') from None
    if not isfinite(x): raise ValueError(f'{nome} deve ser finito')
    return x


def _serie(v, nome='fluxos', permitir_negativos=True):
    try: xs=list(v)
    except (TypeError, ValueError): raise ValueError(f'{nome} deve ser série não vazia') from None
    if not xs: raise ValueError(f'{nome} deve ser não vazia')
    out=[_n(x, nome) for x in xs]
    if not permitir_negativos and any(x<0 for x in out):
        raise ValueError(f'{nome} não pode conter valores negativos')
    return out


def brl(x:float) -> str:
    x=_n(x)
    z=f'{x:,.2f}'.replace(',','X').replace('.',',').replace('X','.')
    return f'R$ {z}'


def auditar_gordon(d1, ke, g, preco_mercado=None):
    d1,ke,g=_n(d1,'D1'),_n(ke,'Ke'),_n(g,'g')
    valor=motor.gordon(d1,ke,g)
    out={'modelo':'GORDON_HIPOTETICO','dividendo_ano1':d1,
         'ke_aa_decimal':ke,'g_aa_decimal':g,'spread_ke_g_pp':100*(ke-g),
         'preco_estimado':valor,'dpreco_dke':-d1/(ke-g)**2,
         'dpreco_dg':d1/(ke-g)**2,'unidade':'moeda por acao',
         'hipoteses':'D1 no fim do ano; Ke>g>-1; taxas efetivas anuais'}
    if preco_mercado is not None:
        p=_n(preco_mercado,'preco_mercado')
        if p<=0:raise ValueError('Preço de referência positivo')
        out['preco_mercado_hipotetico']=p
        out['diferenca_valor_preco']=valor-p
        out['diferenca_relativa']=valor/p-1
        out['decisao_automatica']='NAO: discrepancia nao garante oportunidade'
    return out


def auditar_duas_fases(d0, crescimentos, ke, g_terminal):
    d0,ke,g_terminal=_n(d0,'D0'),_n(ke,'Ke'),_n(g_terminal,'g_terminal')
    gs=_serie(crescimentos,'crescimentos')
    a=motor.ddm_duas_fases(d0,gs,ke,g_terminal)
    etapas=[{'ano':t,'dividendo':d,'fator_desconto':(1+ke)**(-t),
             'vp_dividendo':d/(1+ke)**t} for t,d in enumerate(a['dividendos'],1)]
    residuo=sum(z['vp_dividendo'] for z in etapas)+a['vp_terminal']-a['preco']
    return {**a,'modelo':'DDM_DUAS_FASES_HIPOTETICO',
                'etapas':etapas,'residuo_reconciliacao':residuo,
                'dividendo_ano_terminal_mais_um':a['dividendos'][-1]*(1+g_terminal),
                'g_terminal_aa_decimal':g_terminal,'ke_aa_decimal':ke,
                'aviso_valor_terminal':a['participacao_terminal']>.7,
                'unidade':'moeda por acao'}


def auditar_fcff(ebit, imposto, da, capex, delta_ncg):
    p=[_n(x,k) for x,k in zip((ebit,imposto,da,capex,delta_ncg),
                 ('EBIT','T','DA','CAPEX','delta_NCG'))]
    valor=motor.fluxo_livre_firma(*p)
    return {'fcff':valor,'ebit':p[0],'impostos_operacionais_normalizados':p[0]*p[1],
            'nopat':p[0]*(1-p[1]),'da':p[2],'capex':p[3],
            'delta_ncg':p[4],'residuo':valor-(p[0]*(1-p[1])+p[2]-p[3]-p[4]),
            'observacao':'aumento de NCG consome caixa; imposto normalizado e hipotetico'}


def auditar_fcfe(lucro_liquido, da, capex, delta_ncg, captacao_liquida):
    p=[_n(x,k) for x,k in zip((lucro_liquido,da,capex,delta_ncg,captacao_liquida),
          ('lucro_liquido','DA','CAPEX','delta_NCG','captacao_liquida'))]
    valor=motor.fluxo_livre_acionista(*p)
    return {'fcfe':valor,'taxa_correspondente':'Ke','divida_ja_refletida':True,
            'nao_subtrair_divida_novamente':True}


def auditar_wacc(equity_mercado,divida_mercado,ke,kd,aliquota):
    p=[_n(x,k) for x,k in zip((equity_mercado,divida_mercado,ke,kd,aliquota),
                               ('equity','divida','Ke','Kd','T'))]
    w=motor.wacc(*p)
    e,d,ke,kd,t=p
    parte_equity=e/(e+d)*ke
    parte_divida=d/(e+d)*kd*(1-t)
    return {'wacc_aa_decimal':w,'peso_equity':e/(e+d),'peso_divida':d/(e+d),
            'contribuicao_equity':parte_equity,'contribuicao_divida':parte_divida,
            'residuo':parte_equity+parte_divida-w,
            'aviso':'pesos a valores de mercado; beneficio fiscal somente hipotetico'}


def auditar_empresa(fluxos, wacc, g_terminal, caixa=0., divida=0., acoes=1.,
                    outros_ajustes=0., unidade='milhoes de BRL e milhoes de acoes'):
    fs=_serie(fluxos,'FCFF')
    wacc,g,caixa,divida,acoes,ajustes=[_n(x,k) for x,k in zip(
         (wacc,g_terminal,caixa,divida,acoes,outros_ajustes),
         ('WACC','g_terminal','caixa','divida','acoes','outros_ajustes'))]
    if fs[-1]<=0:raise ValueError('FCFF final positivo exigido para terminal Gordon')
    if wacc<=-1 or g<=-1 or wacc<=g:raise ValueError('Exige WACC>g>-1')
    if caixa<0 or divida<0 or acoes<=0:raise ValueError('Ponte e ações inválidas')
    a=motor.avaliar_fcff(fs,wacc,g,caixa,divida,acoes,ajustes)
    etapas=[{'ano':t,'fcff':cf,'fator_desconto':(1+wacc)**(-t),
             'vp':cf/(1+wacc)**t} for t,cf in enumerate(fs,1)]
    rec=sum(z['vp'] for z in etapas)+a['vp_terminal']-a['valor_firma']
    ponte=a['valor_firma']+caixa-divida+ajustes-a['valor_patrimonio']
    return {**a,'modelo':'DCF_FCFF_HIPOTETICO','unidade':unidade,
        'wacc_aa_decimal':wacc,'g_terminal_aa_decimal':g,'fluxos_auditados':etapas,
        'fcff_ano_terminal_mais_um':fs[-1]*(1+g),
        'caixa_nao_operacional':caixa,'divida_financeira':divida,
        'outros_ajustes_liquidos':ajustes,'acoes':acoes,
        'residuo_valor_firma':rec,'residuo_ponte_equity':ponte,
        'aviso_terminal_dominante':a['participacao_terminal']>.7,
        'alerta_equity_negativo':a['valor_patrimonio']<0,
        'leitura':'Valor condicional, nao preco observado nem patrimonio contabil'}


def auditar_equity_fcfe(fluxos, ke, g_terminal, acoes=1.):
    fs=_serie(fluxos,'FCFE')
    ke,g,acoes=_n(ke,'Ke'),_n(g_terminal,'g_terminal'),_n(acoes,'acoes')
    if fs[-1]<=0:raise ValueError('FCFE final positivo exigido no terminal')
    v=motor.avaliar_fcfe(fs,ke,g,acoes)
    return {'valor_acao_fcfe':v,'valor_equity':v*acoes,
            'ja_incorpora_divida':True,'subtrair_divida_novamente':False,
            'taxa_correspondente':'Ke','modelo':'DCF_FCFE_HIPOTETICO'}


def matriz_sensibilidade(fluxos, waccs, crescimentos, caixa, divida, acoes):
    ws=_serie(waccs,'waccs');gs=_serie(crescimentos,'crescimentos')
    linhas=[]
    for w in ws:
        for g in gs:
            a=auditar_empresa(fluxos,w,g,caixa,divida,acoes)
            linhas.append({'wacc':w,'g':g,'valor_acao':a['valor_acao'],
                           'ev':a['valor_firma'],'vp_terminal':a['vp_terminal'],
                           'participacao_terminal':a['participacao_terminal'],
                           'observacao':'HIPOTETICO'})
    return linhas


def verificar_coerencia(fluxo_moeda, taxa_moeda, fluxo_natureza, taxa_natureza,
                         fluxo_periodo, taxa_periodo):
    dados=[str(x).strip() for x in (fluxo_moeda,taxa_moeda,fluxo_natureza,
                                     taxa_natureza,fluxo_periodo,taxa_periodo)]
    if any(not x for x in dados):raise ValueError('Metadados de moeda/base/período são obrigatórios')
    if dados[2] not in ('nominal','real') or dados[3] not in ('nominal','real'):
        raise ValueError('Natureza deve ser nominal ou real')
    ok=dados[0].upper()==dados[1].upper() and dados[2]==dados[3] and dados[4]==dados[5]
    return {'coerente':ok,'moeda':dados[0],'base_fluxos':dados[2],
            'periodo':dados[4],'alerta':None if ok else 'Não descontar: alinhar moeda, inflação e período'}


def exportar_csv(linhas, caminho):
    if not linhas:raise ValueError('Tabela vazia')
    keys=list(linhas[0]); dest=Path(caminho);dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('w',encoding='utf-8-sig',newline='') as fd:
        w=csv.DictWriter(fd,fieldnames=keys,delimiter=';');w.writeheader();w.writerows(linhas)
    return dest


def grafico_sensibilidade(linhas,caminho):
    if not linhas:raise ValueError('Cenários vazios')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ws=sorted(set(x['wacc'] for x in linhas))
    gs=sorted(set(x['g'] for x in linhas))
    lookup={(x['wacc'],x['g']):x['valor_acao'] for x in linhas}
    if len(lookup)!=len(ws)*len(gs):raise ValueError('Grade deve ser completa')
    fig,ax=plt.subplots(figsize=(7.0,4.4))
    for g in gs:
        ax.plot([100*w for w in ws],[lookup[w,g] for w in ws],marker='o',label=f'g = {100*g:.0f}%')
    ax.set(xlabel='WACC anual (%)',ylabel='Valor estimado por ação (R$)',
           title='Cenários hipotéticos de avaliação por FCFF')
    ax.grid(alpha=.28);ax.legend();fig.tight_layout()
    out=Path(caminho);out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=170);plt.close(fig)
    return out
