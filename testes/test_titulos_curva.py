from math import isclose
import numpy as np
import pytest
from codigo.titulos_curva import (fator_desconto,preco_plano,preco_spot,
    taxa_forward,spot_por_bootstrap_2anos,duration_convexidade,dv01,
    variacao_aproximada,pu_zero_252)

@pytest.mark.parametrize('rate', [.0,.05,.12,.22])
def test_flat_vs_spot(rate):
    c=[75,75,1075];t=[1,2,3]
    assert preco_spot(c,t,[rate]*3)==pytest.approx(preco_plano(c,t,rate))

@pytest.mark.parametrize('i',[.0,.05,.13])
def test_zero_252(i):
    assert pu_zero_252(1000,i,504)==pytest.approx(1000/(1+i)**2)
    assert pu_zero_252(1000,i,0)==pytest.approx(1000)

@pytest.mark.parametrize('s1,s2',[(.10,.12),(.03,.06),(.10,.08)])
def test_forward_discounting(s1,s2):
    f=taxa_forward(s1,s2,1,2)
    assert (1+s1)*(1+f)==pytest.approx((1+s2)**2)

@pytest.mark.parametrize('s1,s2',[(.07,.10),(.12,.16),(.06,.03)])
def test_bootstrap(s1,s2):
    p=70/(1+s1)+1070/(1+s2)**2
    assert spot_por_bootstrap_2anos(p,70,1000,s1)==pytest.approx(s2)

def test_ytm_is_not_spot_curve():
    c=[70,1070];t=[1,2]
    assert abs(preco_spot(c,t,[.08,.13])-preco_plano(c,t,.13))>1

def test_duration_analytic_vs_finite():
    c=[70,70,1070];t=[1,2,3];y=.11; h=1e-5
    p=preco_plano(c,t,y)
    dmac,dmod,conv=duration_convexidade(c,t,y)
    dp=(preco_plano(c,t,y+h)-preco_plano(c,t,y-h))/(2*h)
    ddp=(preco_plano(c,t,y+h)-2*p+preco_plano(c,t,y-h))/h**2
    assert dmod==pytest.approx(-dp/p,rel=1e-9)
    assert conv==pytest.approx(ddp/p,rel=2e-5)
    assert 0<dmac<3

def test_duration_zero():
    a,b,c=duration_convexidade([1000],[4],.10)
    assert a==pytest.approx(4)
    assert b==pytest.approx(4/1.1)
    assert c==pytest.approx(4*5/1.1**2)

def test_positive_dv01():
    assert dv01([75,75,1075],[1,2,3],.12)>0

def test_convexity_improves_approximation():
    c=[70,70,1070];t=[1,2,3];y=.10; delta=.02
    exact=preco_plano(c,t,y+delta)/preco_plano(c,t,y)-1
    first=variacao_aproximada(c,t,y,delta,1)
    second=variacao_aproximada(c,t,y,delta,2)
    assert abs(second-exact)<abs(first-exact)

def test_maturity_duration_risk():
    assert duration_convexidade([1000],[5],.10)[1] > duration_convexidade([1000],[1],.10)[1]

def test_monotone_price_yield():
    assert preco_plano([50,50,1050],[1,2,3],.08) > preco_plano([50,50,1050],[1,2,3],.13)

@pytest.mark.parametrize('fn,args',[
    (fator_desconto,(-1,1)), (fator_desconto,(.12,-1)),
    (preco_plano,([100,200],[1],.1)), (preco_plano,([-100],[1],.1)),
    (preco_plano,([100,200],[2,1],.1)), (preco_plano,([0,0],[1,2],.1)),
    (preco_spot,([100,200],[1,2],[.1])), (taxa_forward,(.1,.1,2,1)),
    (spot_por_bootstrap_2anos,(1,100,1000,.1)),
    (pu_zero_252,(1000,.1,-1)),(variacao_aproximada,([100],[1],.1,.01,3)),
])
def test_invalid(fn,args):
    with pytest.raises(ValueError):fn(*args)
