"""Capítulo 14 — Auditor didático de risco, carteiras, VaR, ES e projetos.

Somente dados sintéticos ou fornecidos. Frações por período para taxas/retornos;
perdas em moeda com sinal L = -patrimônio*retorno. Horizonte e unidade
constam da saída. Não constitui avaliação prudencial ou decisão automática.
Reutiliza codigo.risco_cenarios como motor primário.
"""
from __future__ import annotations
import csv
from math import isfinite, sqrt, comb
from pathlib import Path
import numpy as np
from codigo import risco_cenarios as motor


def _num(x, nome):
    if isinstance(x, (bool, np.bool_)):
        raise ValueError(f'{nome}: booleano não é número')
    try:
        y = float(x)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f'{nome}: informe número real finito') from None
    if not isfinite(y):
        raise ValueError(f'{nome}: informe número real finito')
    return y


def _serie(xs, nome, minimo=1):
    try: v=list(xs)
    except (TypeError, ValueError): raise ValueError(f'{nome}: série necessária') from None
    if len(v)<minimo: raise ValueError(f'{nome}: mínimo {minimo} observações')
    return [_num(q, nome) for q in v]


def _alpha(a):
    a=_num(a,'confiança')
    if not 0<a<1: raise ValueError('confiança estritamente entre zero e um')
    return a


def auditar_retornos(precos, unidade_tempo='mês'):
    p=_serie(precos,'preços',3)
    r=motor.retorno_simples(p)
    media=float(np.mean(r)); sigma=motor.volatilidade_amostral(r)
    acumulado=float(np.prod(1+r)-1)
    return {'precos':p,'retornos':[float(x) for x in r],
      'retorno_acumulado':acumulado, 'retorno_direto':p[-1]/p[0]-1,
      'residuo_acumulado':acumulado-(p[-1]/p[0]-1),
      'media_amostral':media,'volatilidade_amostral':sigma,
      'n_retornos':len(r),'unidade_tempo':str(unidade_tempo),
      'aviso':'volatilidade por período; anualização requer hipóteses de dependência'}


def auditar_carteira(pesos, covariancia, retornos_medios=None, unidade='ano'):
    w=np.asarray(_serie(pesos,'pesos',2),float)
    s=np.asarray(covariancia,dtype=float)
    sigma=motor.risco_carteira(w,s)
    variancia=float(w@s@w)
    partes=[float(w[i]*w[j]*s[i,j]) for i in range(len(w)) for j in range(len(w))]
    atribuicao=list(map(float, w*(s@w)))
    saida={'pesos':w.tolist(),'variancia':variancia,'volatilidade':sigma,
           'contribuicoes_variancia':atribuicao,'residuo_soma_contribuicoes':variancia-sum(atribuicao),
           'unidade_tempo':str(unidade), 'risco_diversificavel_nao_garantido':True,
           'soma_parcelas_matriz':sum(partes)}
    if retornos_medios is not None:
        mu=_serie(retornos_medios,'retornos_medios',len(w))
        if len(mu)!=len(w):raise ValueError('uma média por ativo')
        saida['retorno_esperado']=float(w@mu)
    return saida


def estresse_correlacao(w_a, sigma_a, sigma_b, correlacoes=(-1.,0.,.2,1.)):
    w_a=_num(w_a,'peso A'); s1=_num(sigma_a,'vol A'); s2=_num(sigma_b,'vol B')
    if not 0<=w_a<=1 or s1<0 or s2<0:raise ValueError('pesos long-only e volatilidades não negativas')
    out=[]
    for r in _serie(correlacoes,'correlações'):
        if not -1<=r<=1:raise ValueError('correlação fora de [-1,1]')
        cov=[[s1*s1,r*s1*s2],[r*s1*s2,s2*s2]]
        out.append({'correlacao':r,'volatilidade':motor.risco_carteira([w_a,1-w_a],cov),
                    'media_vol_ponderada':w_a*s1+(1-w_a)*s2})
    return out


def auditar_cauda_historica(perdas, confianca=.95, unidade='R$', horizonte='1 dia'):
    x=_serie(perdas,'perdas',2); a=_alpha(confianca)
    v=motor.var_historico(x,a); es=motor.es_historico(x,a)
    ordenadas=sorted(x,reverse=True); massa=len(x)*(1-a)
    pesos=[max(0.,min(1.,massa-i)) for i in range(len(x))]
    media=sum(q*(w/massa) for q,w in zip(ordenadas,pesos))
    return {'metodo':'HISTORICO_EMPIRICO_QUANTIL_INVERSO', 'confianca':a,
        'var':v,'es':es,'observacoes':len(x),'massa_cauda':massa,
        'perdas_decrescentes':ordenadas,'pesos_cauda':pesos,
        'residuo_es':es-media, 'unidade':str(unidade),
        'horizonte':str(horizonte),'aviso':'ES pondera massa parcial; VaR não é perda máxima'}


def auditar_risco_normal(media_retorno, desvio_retorno, patrimonio, confiancas=(.95,.99), horizonte='1 dia'):
    mu=_num(media_retorno,'media'); s=_num(desvio_retorno,'desvio')
    p=_num(patrimonio,'patrimonio')
    if s<0 or p<=0:raise ValueError('desvio não negativo e patrimônio positivo')
    rows=[]
    for a in _serie(confiancas,'confiancas'):
        a=_alpha(a)
        var=motor.var_normal(mu,s,a,p)
        es=motor.es_normal(mu,s,a,p)
        rows.append({'confianca':a,'var':var,'es':es,'gap_es_var':es-var,
                     'patrimonio':p,'media_retorno':mu,'desvio_retorno':s,
                     'horizonte':str(horizonte),'modelo':'NORMAL_HIPOTETICO'})
    return rows


def comparar_metodos(perdas_monetarias, media_retorno, desvio_retorno, patrimonio,
                      confianca=.95, horizonte='1 dia'):
    h=auditar_cauda_historica(perdas_monetarias,confianca,horizonte=horizonte)
    n=auditar_risco_normal(media_retorno,desvio_retorno,patrimonio,(confianca,),horizonte)[0]
    return {'historico':h,'normal':n,'diferenca_var_normal_menos_historico':n['var']-h['var'],
            'diferenca_es_normal_menos_historico':n['es']-h['es'],
            'aviso':'Amostra e hipótese normal podem gerar resultados distintos; comparação requer mesmo horizonte'}


def auditar_backtest(perdas_realizadas, limites_previstos, confianca=.95):
    a=_alpha(confianca)
    x=_serie(perdas_realizadas,'perdas',2)
    if isinstance(limites_previstos,(int,float)) and not isinstance(limites_previstos,bool):
        lim=[_num(limites_previstos,'limites')]*len(x)
    else:lim=_serie(limites_previstos,'limites',2)
    if len(x)!=len(lim):raise ValueError('perdas e limites com mesmo horizonte e tamanho')
    r=motor.excecoes_var(x,lim)
    flags=[int(u>v) for u,v in zip(x,lim)]
    n=len(x); k=r['excecoes']; q=1-a
    # Frequência esperada binomial sob independência e cobertura correta;
    # p-valor descritivo exato unilateral para excesso de exceções.
    p_excesso=sum(comb(n,j)*q**j*(1-q)**(n-j) for j in range(k,n+1))
    return {**r,'limites':lim,'perdas':x,'indicadores_excecao':flags,
            'confianca':a,'excecoes_esperadas':n*q,
            'p_cauda_binomial_independente':p_excesso,
            'aviso':'p binomial somente se exceções independentes e cobertura ex ante válida; não é homologação'}


def auditar_cenarios(valores_vpl, probabilidades, unidade='mil R$'):
    v=_serie(valores_vpl,'VPLs'); probs=_serie(probabilidades,'probabilidades')
    if len(v)!=len(probs):raise ValueError('comprimentos de cenários incompatíveis')
    mean,sd=motor.cenarios_discretos(v,probs)
    return {'valores':v,'probabilidades':probs,'vpl_esperado':mean,
            'desvio_populacional':sd,'probabilidade_vpl_negativo':sum(q for p,q in zip(v,probs) if p<0),
            'unidade':str(unidade),'modelo':'CENARIOS_HIPOTETICOS_EXAUSTIVOS',
            'aviso':'probabilidades de cenário foram informadas e não calibradas a partir de dados'}


def sensibilidade_projeto(investimento, receitas_anuais, custos_anuais, taxa,
                           multiplicadores_receita=(.8,1.,1.2)):
    rec=_serie(receitas_anuais,'receitas'); cust=_serie(custos_anuais,'custos')
    if len(rec)!=len(cust):raise ValueError('receitas/custos devem ter mesmo horizonte')
    result=[]
    for fator in _serie(multiplicadores_receita,'multiplicadores'):
        if fator<0:raise ValueError('multiplicador não negativo')
        vpl=motor.vpl_cenario(investimento,[fator*r for r in rec],cust,taxa)
        result.append({'multiplicador_receita':fator,'vpl':vpl,
                       'aceita_se_tma_e_premissas':vpl>0})
    return result


def exportar_csv(registros, caminho):
    rows=list(registros)
    if not rows or not all(isinstance(r,dict) for r in rows):raise ValueError('lista não vazia de dicts')
    chaves=list(dict.fromkeys(k for r in rows for k in r))
    p=Path(caminho);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='') as arq:
        w=csv.DictWriter(arq,fieldnames=chaves,extrasaction='ignore',delimiter=';')
        w.writeheader();w.writerows(rows)
    return str(p)


def grafico_risco(tabela_normal, caminho):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows=list(tabela_normal)
    if not rows:raise ValueError('cenários vazios')
    alphas=[_num(r['confianca'],'confiança') for r in rows]
    vars_=[_num(r['var'],'var') for r in rows]
    ess=[_num(r['es'],'es') for r in rows]
    fig,ax=plt.subplots(figsize=(7.2,4.3))
    pos=np.arange(len(rows));width=.36
    ax.bar(pos-width/2,vars_,width,label='VaR normal')
    ax.bar(pos+width/2,ess,width,label='ES normal')
    ax.set_xticks(pos,[f'{int(100*a)}%' for a in alphas]);ax.set_xlabel('Confiança')
    ax.set_ylabel('Perda com sinal (R$)');ax.set_title('Risco normal hipotético — mesmo horizonte')
    ax.grid(axis='y',alpha=.2);ax.legend();fig.tight_layout()
    p=Path(caminho);p.parent.mkdir(parents=True,exist_ok=True);fig.savefig(p,dpi=170)
    plt.close(fig);return str(p)
