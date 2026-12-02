"""Auditoria metamórfica transversal R19: identidades financeiras e unidades.

Não homologa os 264 exercícios; testa somente equivalências explicitadas.
Fonte: V2.3-R18 do projeto, critérios matemáticos independentes.
"""
import math
from decimal import Decimal, getcontext
import pytest
from plataforma_financeira import cap01,cap02,cap03,cap05,cap06,cap07,cap08,cap09,cap10,cap11,cap12,cap13,cap14,cap16
getcontext().prec=55

def d(s):return Decimal(str(s))

@pytest.mark.parametrize('capital,taxa,periodos',[(1000,.004,1),(12500,.015,12),(34000,.0075,24),(12000,.10,0),(8000,.000001,360)])
def test_cap01_cap02_valor_futuro(capital,taxa,periodos):
    puro=float(d(capital)*(1+d(taxa))**periodos)
    assert cap01.valor_futuro(capital,taxa,periodos)==pytest.approx(puro,rel=2e-12)
    assert cap02.montante(capital,taxa,periodos,'composto')==pytest.approx(puro,rel=2e-12)
    assert cap01.valor_presente(puro,taxa,periodos)==pytest.approx(capital,rel=2e-12)

@pytest.mark.parametrize('annual',[-.10,0,.04,.12,.5])
def test_cap03_equivalencia(annual):
    i=cap03.equivalente(annual,12,1)
    assert (1+i)**12-1==pytest.approx(annual,abs=4e-12)

@pytest.mark.parametrize('j,m',[(0,12),(.12,12),(.15,4),(.005,365)])
def test_nominal_efetiva_motores(j,m):
    assert cap03.nominal_anual_para_efetiva(j,m)==pytest.approx(cap02.taxa_efetiva_anual(j,m),abs=1e-13)

@pytest.mark.parametrize('n,i',[(1,.012),(3,.01),(24,.009),(36,.0001)])
def test_desconto_racional_vs_capitalizacao(n,i):
    vp=cap05.valor_atual(30000,i,n,'racional_simples')
    assert vp==pytest.approx(30000/(1+i*n),abs=1e-8)

@pytest.mark.parametrize('i,pi',[(.12,.04),(.06,.065),(0,0),(.009,-.02)])
def test_fisher_exata(i,pi):
    r=cap06.retorno_real(i,pi)
    assert r==pytest.approx(float((1+d(i))/(1+d(pi))-1),abs=3e-14)
    assert (1+r)*(1+pi)==pytest.approx(1+i,abs=2e-13)

@pytest.mark.parametrize('n,i,modalidade,c',[(12,.01,'postecipada',0),(12,.01,'antecipada',0),(18,.014,'postecipada',3),(8,0,'antecipada',1)])
def test_anuidade_vs_soma_e_cap01(n,i,modalidade,c):
    eventos=cap07.calendario_uniforme(500,n,modalidade=modalidade,carencia=c)
    esperado=sum(500/(1+i)**z.periodo for z in eventos)
    assert cap07.vp_uniforme(500,i,n,modalidade=modalidade,carencia=c)==pytest.approx(esperado,rel=3e-13,abs=1e-8)
    assert cap01.valor_presente_liquido(eventos,i)==pytest.approx(esperado,rel=3e-13,abs=1e-8)

@pytest.mark.parametrize('L,i,n',[(10000,.01,12),(120000,.015,12),(2000,0,8)])
def test_price_vs_anuidade(L,i,n):
    r=cap08.simular(L,i,n,sistema='PRICE')
    p=cap07.prestacao(L,i,n)
    assert r['linhas'][0]['prestacao']==pytest.approx(p,rel=1e-10,abs=1e-6)
    assert r['auditoria']['vp_pagamentos']==pytest.approx(L,abs=1e-5)
    assert r['auditoria']['amortizacoes']+r['auditoria']['extras']==pytest.approx(L,abs=1e-6)

@pytest.mark.parametrize('i',[-.1,0,.01,.12])
def test_vpl_vs_desconto_independente(i):
    F=[-170000,55000,65000,125000]
    z=cap09.auditar_vpl(F,i)
    esperado=float(sum(d(x)/(1+d(i))**t for t,x in enumerate(F)))
    assert z['vpl']==pytest.approx(esperado,rel=2e-13,abs=1e-6)
    assert cap01.valor_presente_liquido([cap01.FluxoCaixa(t,x) for t,x in enumerate(F)],i)==pytest.approx(esperado,rel=2e-13,abs=1e-6)

@pytest.mark.parametrize('fluxos,raizes',[
    ([-100,110],[.1]),
    ([-100,230,-132],[.1,.2]),
    ([-100,100,-100],[])
])
def test_tir_raizes_e_residuos(fluxos,raizes):
    r=cap10.auditar_tir(fluxos,.12)
    rr=sorted(v['taxa'] for v in r['raizes'])
    assert rr==pytest.approx(raizes,abs=1e-6)
    for x in rr:
        assert abs(cap09.auditar_vpl(fluxos,x)['vpl'])<1e-6

@pytest.mark.parametrize('annual,du',[(0,252),(.12,126),(.15,252),(.08,21)])
def test_prefixado_base_252(annual,du):
    r=cap11.prefixado(capital=10000,taxa_aa=annual,prazo_du=du)
    assert r['valor_face']==pytest.approx(10000*(1+annual)**(du/252),rel=1e-12,abs=1e-7)

@pytest.mark.parametrize('face,t,spot',[(1000,2,.12),(1000,4,.15),(800,1,0)])
def test_zero_cupom_cap12_cap01(face,t,spot):
    z=cap12.auditar_preco([face],[t],spots=[spot])
    assert z['preco_unitario']==pytest.approx(float(d(face)/(1+d(spot))**t),rel=3e-13)
    assert z['preco_unitario']==pytest.approx(cap01.valor_presente(face,spot,t),rel=3e-13)

@pytest.mark.parametrize('d1,ke,g',[(5,.12,.04),(3,.2,.03),(1,.1,0)])
def test_gordon_perpetuidade_crescente(d1,ke,g):
    z=cap13.auditar_gordon(d1,ke,g)
    assert z['preco_estimado']==pytest.approx(d1/(ke-g),rel=1e-12)
    assert z['preco_estimado']==pytest.approx(cap07.vp_perpetuidade(d1,ke,crescimento=g),rel=1e-12)

@pytest.mark.parametrize('w',[(.5,.5),(.75,.25),(1,0)])
def test_variancia_carteira_matriz_quadratica(w):
    C=[[.04,.01],[.01,.09]]
    z=cap14.auditar_carteira(w,C,retornos_medios=(.08,.12))
    var=float(sum(d(w[i])*d(w[j])*d(C[i][j]) for i in range(2) for j in range(2)))
    assert z['variancia']==pytest.approx(var,abs=3e-13)
    assert z['retorno_esperado']==pytest.approx(.08*w[0]+.12*w[1],abs=1e-13)

@pytest.mark.parametrize('i',[(.12),(.14),(.10)])
def test_projeto_integrador_vs_vpl_cap09(i):
    z=cap16.auditar_investimento(tma=i)
    assert z['vpl']==pytest.approx(cap09.auditar_vpl([-170000,55000,65000,125000],i)['vpl'],abs=1e-6)
