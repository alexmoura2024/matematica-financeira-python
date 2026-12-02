"""Testes do Capítulo 15: identidades e invariantes; estatística não determinística
avaliada com tolerância fundamentada, sem assert de valor exato de amostra aleatória.
"""
from math import exp, sqrt
from statistics import NormalDist
import numpy as np
import pytest
from codigo import monte_carlo as mc


def test_semente_reproduz_mesma_amostra():
    assert np.array_equal(mc.novo_gerador(12).normal(size=100),mc.novo_gerador(12).normal(size=100))

def test_semente_negativa_recusa():
    with pytest.raises(ValueError):mc.novo_gerador(-1)

def test_resumo_regras_exatas():
    r=mc.resumo_mc([0,2]); assert r['media']==1 and r['desvio']==pytest.approx(sqrt(2))
    assert r['erro_padrao']==pytest.approx(1)
    assert r['ic'][0]==pytest.approx(1-1.959963984540054)

def test_resumo_constante():
    r=mc.resumo_mc([8,8,8]);assert r['ic']==(8.,8.)

def test_resumo_invalido():
    with pytest.raises(ValueError):mc.resumo_mc([1])

def test_resumo_confianca_invalida():
    with pytest.raises(ValueError):mc.resumo_mc([1,2],confianca=1)

def test_wilson_50_porcento():
    r=mc.resumo_probabilidade(np.array([True,False]*50))
    assert r['probabilidade']==.5 and r['ic_wilson'][0]<.5<r['ic_wilson'][1]

def test_wilson_extremos():
    assert mc.resumo_probabilidade(np.zeros(10,dtype=bool))['ic_wilson'][0]==0
    assert mc.resumo_probabilidade(np.ones(10,dtype=bool))['ic_wilson'][1]==1

def test_wilson_formato():
    with pytest.raises(ValueError):mc.resumo_probabilidade(np.array([0,1,1]))

def test_cov_psd_com_singularidade():
    x=mc.validar_covariancia([[1,-1],[-1,1]])
    assert np.linalg.eigvalsh(x).min()==0

def test_cov_indefinida():
    with pytest.raises(ValueError):mc.validar_covariancia([[1,2],[2,1]])

def test_cov_assimetrica():
    with pytest.raises(ValueError):mc.validar_covariancia([[1,0.2],[.1,1]])

def test_cov_nan():
    with pytest.raises(ValueError):mc.validar_covariancia([[1,np.nan],[np.nan,1]])

def test_normais_correlacionados_formato():
    x=mc.correlacionar_normais([2,3],[[1,.25],[.25,4]],1000,7)
    assert x.shape==(1000,2)
    assert np.allclose(x.mean(axis=0),[2,3],atol=.17)

def test_normais_correlacionados_determinismo():
    a=mc.correlacionar_normais([1,2],[[1,0],[0,1]],8,123)
    b=mc.correlacionar_normais([1,2],[[1,0],[0,1]],8,123)
    assert np.array_equal(a,b)

def test_vpl_formato_matriz():
    a=mc.vpl_cenarios([[-100,60,60],[-100,20,20]],.1)
    assert a==pytest.approx([-100+60/1.1+60/1.1**2,-100+20/1.1+20/1.1**2])

def test_vpl_rejeita_taxa():
    with pytest.raises(ValueError):mc.vpl_cenarios([[-100,10]],-1)

def test_projeto_dimensoes():
    x=mc.projeto_produtivo(77,anos=4)
    assert x['vpl'].shape==(77,) and x['fluxos'].shape==(77,4)

def test_projeto_reproduzivel():
    assert np.array_equal(mc.projeto_produtivo(30, semente=2)['vpl'],mc.projeto_produtivo(30, semente=2)['vpl'])

def test_projeto_analitico_sem_incerteza():
    x=mc.projeto_produtivo(4,investimento=100,receita_media=60,custo_medio=10,
                           sd_receita=0,sd_custo=0,anos=2,taxa=.1)
    r=-100+50/1.1+50/1.1**2
    assert np.allclose(x['vpl'],r)
    assert mc.momentos_analiticos_projeto(investimento=100,receita_media=60,custo_medio=10,
             sd_receita=0,sd_custo=0,anos=2,taxa=.1)['media']==pytest.approx(r)

def test_projeto_rejeita_correlacao():
    with pytest.raises(ValueError):mc.projeto_produtivo(10,rho=1.5)

def test_projeto_rejeita_anos():
    with pytest.raises(ValueError):mc.projeto_produtivo(10,anos=0)

def test_analitico_vs_monte_carlo_media_var_prob():
    a=mc.momentos_analiticos_projeto()
    x=mc.projeto_produtivo(40000, semente=111)['vpl']
    assert abs(x.mean()-a['media']) < 400
    assert abs(x.std(ddof=1)-a['desvio']) < 500
    assert abs(np.mean(x<0)-a['p_vpl_negativo'])<.012

def test_correlacao_positiva_reduz_risco_margem():
    a=mc.momentos_analiticos_projeto(rho=.8)
    b=mc.momentos_analiticos_projeto(rho=-.8)
    assert a['desvio'] < b['desvio']

def test_gbm_preco_inicial():
    p=mc.precos_gbm(100,.08,.2,1,12,5)
    assert p.shape==(5,13) and np.all(p[:,0]==100) and np.all(p>0)

def test_gbm_sem_volatilidade_analitico():
    p=mc.precos_gbm(100,.08,0,2,4,5)
    assert np.allclose(p[:,-1],100*exp(.16))

def test_gbm_reprodutivel():
    p=mc.precos_gbm(100,.08,.2,1,12,5,99)
    q=mc.precos_gbm(100,.08,.2,1,12,5,99)
    assert np.array_equal(p,q)

def test_gbm_rejeita_preco_negativo():
    with pytest.raises(ValueError):mc.precos_gbm(0,.08,.2,1,12,5)

def test_risco_completo_n20():
    r=mc.risco_simulado(np.arange(1,21),.9)
    assert r['var']==18 and r['es']==19.5

def test_risco_cauda_fracionaria():
    r=mc.risco_simulado(np.arange(1,11),.85)
    assert r['var']==9 and r['es']==pytest.approx((10+.5*9)/1.5)

def test_risco_var_es_desigualdade():
    x=mc.novo_gerador(33).standard_normal(200)
    for a in (.5,.9,.95,.99):
        r=mc.risco_simulado(x,a);assert r['es']>=r['var']-1e-12

def test_risco_rejeita_alpha_limite():
    with pytest.raises(ValueError):mc.risco_simulado([1,2],1)

def test_antitetica_convexa():
    x=mc.media_antitetica_log_normal(100)
    assert np.all(x>=1)

def test_antitetica_valor_teorico():
    x=mc.media_antitetica_log_normal(40000,desvio=.3, semente=7)
    assert abs(x.mean()-exp(.3**2/2))<.002

def test_antitetica_parametros():
    with pytest.raises(ValueError):mc.media_antitetica_log_normal(0)


# R41: mesma convenção empírica do capítulo 14 e confiança extrema.
def test_r41_quantile_grade():
    assert mc.risco_simulado(range(1,51),.14)['var']==7
    assert mc.risco_simulado(range(1,11),.8)['var']==8

@pytest.mark.parametrize('perdas', [[1.,2.,3.],[-3.,-2.,-1.],[7.,7.,7.]])
def test_r41_es_cauda_minima(perdas):
    assert mc.risco_simulado(perdas,np.nextafter(1.,0.))['es']==pytest.approx(max(perdas))

def test_r41_confianca_extrema():
    c=np.nextafter(1.,0.)
    assert np.all(np.isfinite(mc.resumo_mc([1,2],c)['ic']))
    assert np.all(np.isfinite(mc.resumo_probabilidade([True,False],c)['ic_wilson']))
