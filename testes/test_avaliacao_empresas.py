import math
import pytest
from codigo.avaliacao_empresas import (
  gordon, ddm_duas_fases, capm, wacc, fluxo_livre_firma,
  fluxo_livre_acionista, avaliar_fcff, avaliar_fcfe, crescimento_implicito_gordon,
  participacao_valor_terminal)


def test_gordon_1(): assert gordon(5,.12,.04)==pytest.approx(62.5)
def test_gordon_zero(): assert gordon(0,.12,.04)==0
@pytest.mark.parametrize('ke,g',[(.04,.04),(.02,.05),(-2,-3)])
def test_gordon_invalido(ke,g):
    with pytest.raises(ValueError):gordon(5,ke,g)
def test_gordon_negativo():
    with pytest.raises(ValueError):gordon(-1,.12,.04)
def test_gordon_limite(): assert gordon(5,.12001,.12)>100000
def test_gordon_sensibilidade_ke(): assert gordon(5,.15,.04)<gordon(5,.12,.04)
def test_gordon_sensibilidade_g(): assert gordon(5,.12,.05)>gordon(5,.12,.04)
def test_dois_estagios_limite_constante():
    r=ddm_duas_fases(5,[.04]*3,.12,.04)
    assert r['preco']==pytest.approx(5*1.04/(.12-.04))
def test_dois_estagios_fluxos():
    r=ddm_duas_fases(4,[.10,.10,.10],.15,.04)
    assert r['dividendos']==pytest.approx([4.4,4.84,5.324])
    assert 0<r['participacao_terminal']<1
@pytest.mark.parametrize('gs', [[],[-1],[-1.01]])
def test_dois_estagios_invalido(gs):
    with pytest.raises(ValueError):ddm_duas_fases(4,gs,.15,.04)
def test_capm(): assert capm(.06,1.2,.05)==pytest.approx(.12)
def test_wacc():assert wacc(60,40,.15,.10,.30)==pytest.approx(.118)
def test_wacc_sem_divida():assert wacc(80,0,.14,.10,.25)==pytest.approx(.14)
def test_wacc_imposto_impacto():assert wacc(60,40,.15,.10,.34)<wacc(60,40,.15,.10,0)
@pytest.mark.parametrize('e,d,t',[(0,0,.2),(-1,3,.2),(3,2,1.1)])
def test_wacc_invalido(e,d,t):
    with pytest.raises(ValueError): wacc(e,d,.12,.08,t)
def test_fcff():assert fluxo_livre_firma(100,.30,10,25,8)==pytest.approx(47)
def test_fcff_delta_ncg_negativa():assert fluxo_livre_firma(100,.30,10,25,-8)==pytest.approx(63)
def test_fcfe(): assert fluxo_livre_acionista(45,10,20,8,5)==pytest.approx(32)
def test_fcff_ev_ponte():
    r=avaliar_fcff([80,90,100],.12,.03,caixa_nao_operacional=50,divida_financeira=200,acoes=100)
    assert r['valor_patrimonio']==pytest.approx(r['valor_firma']-150)
    assert r['valor_acao']==pytest.approx(r['valor_patrimonio']/100)
def test_fcff_ponte_ajustes():
    r=avaliar_fcff([100],.12,.03,caixa_nao_operacional=40,divida_financeira=20,outros_ajustes_liquidos=-10)
    assert r['valor_patrimonio']==pytest.approx(r['valor_firma']+10)
def test_fcff_igual_perpetuidade():
    r=avaliar_fcff([100],.12,.04)
    assert r['valor_firma']==pytest.approx(100/(.12-.04))
def test_fcff_efeito_wacc():
    assert avaliar_fcff([100,110],.13,.03)['valor_firma']<avaliar_fcff([100,110],.12,.03)['valor_firma']
def test_fcff_efeito_g():
    assert avaliar_fcff([100,110],.12,.04)['valor_firma']>avaliar_fcff([100,110],.12,.03)['valor_firma']
def test_fcff_horizonte_terminal():
    assert 0<participacao_valor_terminal([80,90,100],.12,.03)<1
@pytest.mark.parametrize('f,w,g,a', [([],.12,.03,10),([1],.03,.03,10),([1],.02,.03,10),([1],.12,.03,0)])
def test_fcff_invalido(f,w,g,a):
    with pytest.raises(ValueError): avaliar_fcff(f,w,g,acoes=a)
def test_fcfe_igual_gordon():
    assert avaliar_fcfe([100],.12,.04)==pytest.approx(100/(.12-.04))
def test_fcfe_ponte_sem_divida():
    assert avaliar_fcfe([100,110],.12,.03)==pytest.approx(avaliar_fcff([100,110],.12,.03)['valor_firma'])
def test_crescimento_implicito():
    g=crescimento_implicito_gordon(5,62.5,.12)
    assert g==pytest.approx(.04)
    assert gordon(5,.12,g)==pytest.approx(62.5)
def test_nan_bloqueado():
    with pytest.raises(ValueError):gordon(float('nan'),.12,.04)
def test_g_terminal_menor_taxa():
    with pytest.raises(ValueError):avaliar_fcfe([100],.04,.08)
