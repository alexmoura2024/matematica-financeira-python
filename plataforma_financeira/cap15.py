"""Capítulo 15 — Auditor de simulações financeiras Monte Carlo.

Reusa o motor histórico codigo.monte_carlo. Entradas são hipóteses didáticas,
sem dados de mercado reais. A semente controla somente o experimento;
EP e IC quantificam erro Monte Carlo condicional às premissas, nunca
incerteza de parâmetros, de regimes econômicos ou de especificação.
"""
from __future__ import annotations
import csv
from math import exp, isfinite, sqrt
from pathlib import Path
import numpy as np
from codigo import monte_carlo as motor


def _inteiro(value, nome, minimo=1, maximo=500_000):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or not minimo<=int(value)<=maximo:
        raise ValueError(f'{nome} deve ser inteiro entre {minimo} e {maximo}')
    return int(value)


def _real(value, nome):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f'{nome} não admite valor lógico')
    try: v=float(value)
    except (TypeError, ValueError, OverflowError): raise ValueError(f'{nome} deve ser real finito') from None
    if not isfinite(v): raise ValueError(f'{nome} deve ser real finito')
    return v


def _modelo(investimento=100_000, receita_media=90_000, custo_medio=42_000,
            sd_receita=15_000, sd_custo=8_000, rho=.25, anos=3, taxa=.10):
    anos=_inteiro(anos,'anos',1,100)
    p={k:_real(v,k) for k,v in dict(investimento=investimento,receita_media=receita_media,
       custo_medio=custo_medio,sd_receita=sd_receita,sd_custo=sd_custo,rho=rho,taxa=taxa).items()}
    if p['investimento']<0 or p['sd_receita']<0 or p['sd_custo']<0 or not -1<=p['rho']<=1 or p['taxa']<=-1:
        raise ValueError('investimento e desvios não negativos; |rho|<=1 e taxa>-100%')
    return dict(p,anos=anos)


def relatorio_projeto(n=50_000, semente=2026, confianca=.95, **premissas):
    """Uma réplica = trajetória completa de anos; IC da média e IC Wilson de P(VPL<0)."""
    n=_inteiro(n,'n',2)
    semente=_inteiro(semente,'semente',0,2**63-1)
    confianca=_real(confianca,'confianca')
    if not 0<confianca<1: raise ValueError('confianca deve estar em (0,1)')
    m=_modelo(**premissas)
    sim=motor.projeto_produtivo(n=n, semente=semente, **m)
    bench=motor.momentos_analiticos_projeto(**m)
    media=motor.resumo_mc(sim['vpl'],confianca)
    prob=motor.resumo_probabilidade(sim['vpl']<0,confianca)
    # Triangular verificação de fórmulas: valor presente dos fluxos médios,
    # sem chamar os métodos de estimação de Monte Carlo.
    desconto=np.power(1+m['taxa'], -np.arange(1,m['anos']+1))
    vp_esperado=-m['investimento']+(m['receita_media']-m['custo_medio'])*sum(desconto)
    residuo=bench['media']-vp_esperado
    return {'n':n,'semente':semente,'confianca':confianca,'premissas':m,
      'media_mc':media['media'],'desvio_mc':media['desvio'],
      'ep_media':media['erro_padrao'],'ic_media':media['ic'],
      'p_perda_mc':prob['probabilidade'],'ic_wilson':prob['ic_wilson'],
      'media_analitica':bench['media'],'desvio_analitico':bench['desvio'],
      'p_perda_analitica':bench['p_vpl_negativo'],
      'residuo_benchmark':float(residuo),'erro_media_mc':media['media']-bench['media'],
      'erro_p_mc':prob['probabilidade']-bench['p_vpl_negativo'],
      'aviso':'Todos os ICs condicionam às premissas e às réplicas independentes; não medem erro do modelo.'}


def estudo_convergencia(tamanhos=(500,5000,50000),semente=2026,confianca=.95,**premissas):
    """Mesma sequência de trajetórias, com amostras de tamanhos crescentes (prefixos)."""
    try: ts=list(tamanhos)
    except (TypeError, ValueError): raise ValueError('tamanhos deve ser sequência') from None
    if not ts or len(ts)>20: raise ValueError('de 1 a 20 tamanhos')
    ns=[_inteiro(x,'N',2) for x in ts]
    if sorted(set(ns))!=ns: raise ValueError('N deve ser crescente e sem repetição')
    semente=_inteiro(semente,'semente',0,2**63-1)
    confianca=_real(confianca,'confianca')
    if not 0<confianca<1: raise ValueError('confianca em (0,1)')
    m=_modelo(**premissas)
    todas=motor.projeto_produtivo(ns[-1],semente=semente,**m)['vpl']
    bench=motor.momentos_analiticos_projeto(**m)
    rows=[]
    for n in ns:
        x=todas[:n]
        rm=motor.resumo_mc(x,confianca)
        rp=motor.resumo_probabilidade(x<0,confianca)
        rows.append({'n':n,'media_mc':rm['media'],'ep_media':rm['erro_padrao'],
          'ic_inf':rm['ic'][0],'ic_sup':rm['ic'][1],
          'p_perda_mc':rp['probabilidade'],'wilson_inf':rp['ic_wilson'][0],
          'wilson_sup':rp['ic_wilson'][1],'media_analitica':bench['media'],
          'p_perda_analitica':bench['p_vpl_negativo'],
          'erro_absoluto_media':abs(rm['media']-bench['media']),
          'semente':semente,'amostra':'prefixos da mesma simulação'})
    return rows


def sensibilidade_correlacao(rhos=(-.5,.25,.75), n=5_000, semente=2026, **premissas):
    n=_inteiro(n,'n',2)
    if 'rho' in premissas: raise ValueError('use apenas rhos para a análise de correlação')
    try: valores=list(rhos)
    except (TypeError, ValueError): raise ValueError('rhos deve ser uma sequência') from None
    if not valores or len(valores)>30: raise ValueError('1 a 30 correlações')
    rows=[]
    for rho in valores:
        rho=_real(rho,'rho')
        out=relatorio_projeto(n=n,semente=semente,rho=rho,**premissas)
        rows.append({'rho':rho,'n':n,'desvio_analitico':out['desvio_analitico'],
          'p_perda_analitica':out['p_perda_analitica'],
          'media_mc':out['media_mc'],'p_perda_mc':out['p_perda_mc']})
    return rows


def relatorio_gbm(s0=100, mu=.08, sigma=.2, anos=1, passos=12, trajetorias=20_000, semente=2026):
    s0=_real(s0,'s0');mu=_real(mu,'mu');sigma=_real(sigma,'sigma');anos=_real(anos,'anos')
    passos=_inteiro(passos,'passos',1,1000); trajetorias=_inteiro(trajetorias,'trajetorias',2,200_000)
    semente=_inteiro(semente,'semente',0,2**63-1)
    if s0<=0 or sigma<0 or anos<=0 or abs(mu*anos)>30 or sigma*sqrt(anos)>5:
        raise ValueError('preço, volatilidade, horizonte ou escala inadequados para o laboratório')
    terminal=motor.precos_gbm(s0,mu,sigma,anos,passos,trajetorias,semente)[:,-1]
    media=motor.resumo_mc(terminal)
    media_teorica=s0*exp(mu*anos)
    mediana_teorica=s0*exp((mu-.5*sigma**2)*anos)
    return {'n':trajetorias,'semente':semente,'media_mc':media['media'],
       'ep_media':media['erro_padrao'],'ic_media':media['ic'],
       'mediana_mc':float(np.median(terminal)),
       'media_teorica':media_teorica,'mediana_teorica':mediana_teorica,
       'erro_media':media['media']-media_teorica,
       'aviso':'MBG hipotético; não é previsão de cotação nem recomendação.'}


def comparar_antiteticas(n_pares=10_000,desvio=.30,semente=2026):
    """Mesmo custo: 2*n_pares avaliações de exp(sigma*Z) em cada método.

    EP é estimado pela variação de médias de pares independentes; dois valores
    no mesmo par antitético NÃO são observações independentes.
    """
    n=_inteiro(n_pares,'n_pares',2)
    desvio=_real(desvio,'desvio')
    if desvio<0 or desvio>5: raise ValueError('desvio entre 0 e 5')
    semente=_inteiro(semente,'semente',0,2**63-1)
    rng=motor.novo_gerador(semente)
    z=rng.standard_normal((n,2))
    comum=np.mean(np.exp(desvio*z),axis=1)
    anti=motor.media_antitetica_log_normal(n,desvio,semente)
    ep_comum=float(np.std(comum,ddof=1)/sqrt(n))
    ep_anti=float(np.std(anti,ddof=1)/sqrt(n))
    esperado=exp(desvio**2/2)
    return {'n_pares':n,'avaliacoes_por_metodo':2*n,'esperanca_exata':esperado,
      'media_independente':float(np.mean(comum)),
      'media_antitetica':float(np.mean(anti)),
      'ep_independente':ep_comum,'ep_antitetica':ep_anti,
      'razao_ep_empirica':ep_anti/ep_comum if ep_comum>0 else None,
      'aviso':'Comparação de eficiência para exp(sigma Z); redução não é universal.'}


def exportar_csv(linhas,arquivo):
    try: rows=list(linhas)
    except (TypeError, ValueError): raise ValueError('linhas devem ser sequência') from None
    if not rows or not all(isinstance(r,dict) for r in rows): raise ValueError('linhas devem ser dicionários não vazios')
    cols=list(rows[0])
    if not all(set(r)==set(cols) for r in rows): raise ValueError('colunas inconsistentes')
    p=Path(arquivo);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=cols,delimiter=';')
        writer.writeheader();writer.writerows(rows)
    return p


def grafico_convergencia(linhas,arquivo):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    try: rows=list(linhas)
    except (TypeError, ValueError): raise ValueError('linhas inválidas') from None
    if not rows: raise ValueError('sem resultados')
    n=np.array([int(r['n']) for r in rows]); medias=np.array([float(r['media_mc']) for r in rows])
    ep=np.array([float(r['ep_media']) for r in rows])
    alvo=float(rows[0]['media_analitica'])
    fig,ax=plt.subplots(figsize=(8.1,4.4))
    ax.plot(n,medias,'o-',label='Média MC')
    ax.fill_between(n,medias-1.96*ep,medias+1.96*ep,alpha=.16,label='±1,96 EP (aproximado)')
    ax.axhline(alvo,linestyle='--',label='Valor esperado analítico')
    ax.set_xscale('log');ax.set_xlabel('Número de cenários (escala log)')
    ax.set_ylabel('VPL médio (R$)');ax.grid(alpha=.25);ax.legend(fontsize=8)
    fig.tight_layout();p=Path(arquivo);p.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(p,dpi=160);plt.close(fig)
    return p
