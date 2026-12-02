"""Monte Carlo educacional para finanças: implementações originais, sem rede.

Todas as taxas são frações, por período; capital e VPL na mesma unidade
monetária. Uma simulação NÃO é previsão. Os intervalos clássicos adotados
pressupõem réplicas independentes, segundo momentos finitos e aproximação
normal apropriada. Informe sempre hipóteses e riscos de modelo.
"""
from __future__ import annotations
import math
from statistics import NormalDist
import numpy as np


def novo_gerador(semente=2026):
    """Gerador isolado (não afeta o estado aleatório global)."""
    if not isinstance(semente, (int, np.integer)) or semente < 0:
        raise ValueError('Semente deve ser inteiro não negativo.')
    return np.random.default_rng(int(semente))


def resumo_mc(amostras, confianca=0.95):
    """Média, desvio amostral, EP e intervalo normal aproximado."""
    x = np.asarray(amostras, dtype=float)
    if x.ndim != 1 or x.size < 2 or not np.all(np.isfinite(x)):
        raise ValueError('Amostra unidimensional finita com n>=2.')
    if not 0 < confianca < 1:
        raise ValueError('Confiança deve estar entre 0 e 1.')
    media = float(np.mean(x))
    sd = float(np.std(x, ddof=1))
    ep = sd / math.sqrt(x.size)
    z = NormalDist().inv_cdf((1 + confianca) / 2)
    return dict(n=int(x.size), media=media, desvio=sd,
                erro_padrao=ep, ic=(media-z*ep, media+z*ep))


def resumo_probabilidade(eventos, confianca=0.95):
    """Estimativa binomial e IC de Wilson; eventos booleanos independentes."""
    e = np.asarray(eventos)
    if e.ndim != 1 or e.size < 1 or e.dtype != np.dtype('bool'):
        raise ValueError('Esperado vetor booleano com n>=1.')
    if not 0 < confianca < 1:
        raise ValueError('Confiança inválida.')
    n=e.size; p=float(e.mean()); z=NormalDist().inv_cdf((1+confianca)/2)
    den=1+z*z/n
    centro=(p+z*z/(2*n))/den
    raio=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return dict(n=int(n), probabilidade=p, ic_wilson=(0.0 if p==0 else max(0.,centro-raio), 1.0 if p==1 else min(1.,centro+raio)))


def validar_covariancia(cov, tolerancia=1e-10):
    cov=np.asarray(cov,dtype=float)
    if cov.ndim!=2 or cov.shape[0]!=cov.shape[1] or cov.shape[0]<2 or not np.all(np.isfinite(cov)):
        raise ValueError('Covariância quadrada >= 2x2, finita.')
    if not np.allclose(cov,cov.T,rtol=0,atol=tolerancia):
        raise ValueError('Matriz de covariância não simétrica.')
    if np.linalg.eigvalsh(cov).min() < -tolerancia:
        raise ValueError('Matriz de covariância não semidefinida positiva.')
    return cov


def correlacionar_normais(media, cov, n, semente=2026):
    media=np.asarray(media,dtype=float)
    cov=validar_covariancia(cov)
    if media.ndim!=1 or len(media)!=len(cov) or not np.all(np.isfinite(media)):
        raise ValueError('Média de dimensão incompatível.')
    if not isinstance(n,(int,np.integer)) or n<1:
        raise ValueError('n positivo inteiro.')
    return novo_gerador(semente).multivariate_normal(media, cov, size=int(n),check_valid='raise')


def vpl_cenarios(fluxos, taxa):
    """Fluxos (linhas = cenários, colunas = t=0,...,T)."""
    f=np.asarray(fluxos,dtype=float)
    if f.ndim!=2 or f.shape[1]<2 or not np.all(np.isfinite(f)):
        raise ValueError('Fluxos devem ser matriz 2D finita.')
    if not np.isfinite(taxa) or taxa<=-1:
        raise ValueError('Taxa deve superar -100%.')
    desconto=(1+taxa)**np.arange(f.shape[1],dtype=float)
    return f @ (1/desconto)


def projeto_produtivo(n, investimento=100_000, receita_media=90_000,
                      custo_medio=42_000, sd_receita=15_000, sd_custo=8_000,
                      rho=0.25, anos=3, taxa=0.10, semente=2026):
    """Simula receitas e custos gaussianos anuais correlacionados no mesmo ano.

    Pares de anos distintos são independentes nesta hipótese didática. A
    normal permite valores negativos; não use o modelo sem reavaliá-lo em
    contextos que exigem restrições econômicas de sinal.
    """
    if not isinstance(n,(int,np.integer)) or n<1 or not isinstance(anos,int) or anos<1:
        raise ValueError('n e anos positivos inteiros.')
    vals=[investimento,receita_media,custo_medio,sd_receita,sd_custo,rho,taxa]
    if not all(np.isfinite(v) for v in vals) or investimento<0 or sd_receita<0 or sd_custo<0 or abs(rho)>1 or taxa<=-1:
        raise ValueError('Parâmetros inválidos.')
    cov=np.array([[sd_receita**2,rho*sd_receita*sd_custo],[rho*sd_receita*sd_custo,sd_custo**2]])
    validar_covariancia(cov)
    rng=novo_gerador(semente)
    pares=rng.multivariate_normal([receita_media,custo_medio],cov,size=(int(n),anos),check_valid='raise')
    caixa=pares[...,0]-pares[...,1]
    desc=1/(1+taxa)**np.arange(1,anos+1)
    vpl=-investimento + caixa @ desc
    return dict(vpl=vpl, fluxos=caixa, receita=pares[...,0], custo=pares[...,1])


def momentos_analiticos_projeto(investimento=100_000, receita_media=90_000,
                                 custo_medio=42_000, sd_receita=15_000,
                                 sd_custo=8_000, rho=0.25, anos=3, taxa=.10):
    """Benchmark EXATO sob normalidade e independência entre anos."""
    if anos<1 or taxa<=-1 or sd_receita<0 or sd_custo<0 or not -1<=rho<=1:
        raise ValueError('Premissas inválidas.')
    d=(1+taxa)**(-np.arange(1,anos+1))
    media=-investimento+(receita_media-custo_medio)*float(d.sum())
    var_caixa=sd_receita**2+sd_custo**2-2*rho*sd_receita*sd_custo
    desv=math.sqrt(float(var_caixa*np.sum(d**2)))
    p=NormalDist(mu=media,sigma=desv).cdf(0) if desv>0 else float(media<0)
    return dict(media=media,desvio=desv,p_vpl_negativo=p)


def precos_gbm(s0, retorno_continuo, vol_anual, anos, passos, trajetorias, semente=2026):
    """GBM com drift de dS/S igual a retorno_continuo e choque gaussiano.
    Não constitui previsão de preços nem validação do movimento browniano.
    """
    if s0<=0 or vol_anual<0 or anos<=0 or not all(np.isfinite(z) for z in [s0,retorno_continuo,vol_anual,anos]):
        raise ValueError('Parâmetros financeiros inválidos.')
    if not all(isinstance(v,(int,np.integer)) and v>=1 for v in (passos,trajetorias)):
        raise ValueError('Passos/trajetórias devem ser inteiros positivos.')
    dt=anos/passos
    z=novo_gerador(semente).standard_normal((trajetorias,passos))
    r=(retorno_continuo-.5*vol_anual**2)*dt+vol_anual*math.sqrt(dt)*z
    return s0*np.exp(np.concatenate([np.zeros((trajetorias,1)),np.cumsum(r,axis=1)],axis=1))


def risco_simulado(perdas, alfa=0.95):
    """VaR=quantil empírico ('higher'), ES=média integrada da cauda.
    ES inclui massa fracionária no quantil. Requer amostra de perdas (não retornos).
    """
    x=np.asarray(perdas,dtype=float)
    if x.ndim!=1 or x.size<2 or not np.all(np.isfinite(x)) or not 0<alfa<1:
        raise ValueError('Perdas finitas e alfa em (0,1).')
    xs=np.sort(x)
    n=len(xs); k=int(math.ceil(n*alfa))
    var=float(xs[k-1]); cauda=n*(1-alfa)
    completos=int(math.floor(cauda)); fracao=cauda-completos
    soma=float(xs[-completos:].sum()) if completos>0 else 0.0
    if fracao>1e-12:
        soma+=fracao*float(xs[-completos-1])
    return dict(var=var,es=soma/cauda)


def media_antitetica_log_normal(n_pares, desvio=.3, semente=2026):
    """Estima E[exp(sigma Z)] com pares (Z,-Z); devolve valores por par."""
    if not isinstance(n_pares,(int,np.integer)) or n_pares<1 or not np.isfinite(desvio) or desvio<0:
        raise ValueError('n_pares>0, desvio>=0.')
    z=novo_gerador(semente).standard_normal(int(n_pares))
    return .5*(np.exp(desvio*z)+np.exp(-desvio*z))
