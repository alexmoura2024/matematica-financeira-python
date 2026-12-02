"""Conferência independente do Capítulo 5, incluindo integrações 1 e 4."""
import csv
import math
from datetime import date
import pytest
from plataforma_financeira.cap05 import (valor_atual,simular_antecipacao,
    comparar_propostas,valor_presente_carteira,taxa_anual_fluxos,receber_dias,
    exportar_comparacao_csv,grafico_propostas,formato_brl)
from plataforma_financeira.cap01 import valor_presente_liquido,FluxoCaixa

@pytest.mark.parametrize('metodo,resultado',[
    ('racional_simples',10000/1.072),
    ('comercial_simples',9280),
    ('racional_composto',10000/1.024**3),
    ('comercial_composto',10000*.976**3)])
def test_quatro_convenios(metodo,resultado):
    assert valor_atual(10000,.024,3,metodo)==pytest.approx(resultado)

A=dict(nominal=100000,taxa=.02,periodos=3,metodo='racional_composto',tarifa=900,dias=90,nome='A')
B=dict(nominal=100000,taxa=.018,periodos=3,metodo='comercial_simples',tarifa=300,dias=90,nome='B')

def test_caso_completo():
    rA=simular_antecipacao(**A);rB=simular_antecipacao(**B)
    assert rA['liquido']==pytest.approx(93332.2334547044)
    assert rB['liquido']==pytest.approx(94300)
    assert rA['taxa_anual_act365f']==pytest.approx(.32293428920967737)
    assert rB['taxa_anual_act365f']==pytest.approx(.2687301079117723)
    assert rB['liquido']-rA['liquido']==pytest.approx(967.7665453)
    assert 'sem CET' in rA['modelo']

@pytest.mark.parametrize('kwargs',[{'nominal':0},{'taxa':float('nan')},
    {'periodos':-1},{'tarifa':100000},{'tarifa':-1},{'tributos':-1},
    {'dias':0},{'dias':90.0},{'metodo':'inexistente'},{'taxa':True}])
def test_validacoes(kwargs):
    args=dict(A);args.update(kwargs)
    with pytest.raises((ValueError,TypeError)):simular_antecipacao(**args)

@pytest.mark.parametrize('taxa,n,metodo',[(1/3,3,'comercial_simples'),
    (.5,3,'comercial_simples'),(1,2,'comercial_composto')])
def test_desconto_positivo(taxa,n,metodo):
    with pytest.raises(ValueError):valor_atual(10000,taxa,n,metodo)

def test_comparador_sem_ranking_irregular():
    ordem=comparar_propostas([A,B]);assert [x['nome'] for x in ordem]==['B','A']
    erro=dict(B);erro['periodos']=2
    with pytest.raises(ValueError):comparar_propostas([A,erro])
    erro=dict(B);erro['dias']=60
    with pytest.raises(ValueError):comparar_propostas([A,erro])
    with pytest.raises(ValueError):comparar_propostas([A])

def test_carteira_cap01_e_renegociacao():
    f=[(1,12000),(2,18000)]
    vp=valor_presente_carteira(f,.02)
    assert vp==pytest.approx(valor_presente_liquido([FluxoCaixa(*x) for x in f],.02))
    assert vp==pytest.approx(29065.743944636677)
    assert vp*1.02**1.5==pytest.approx(29942.06169961463)

def test_equivalencias_de_taxa():
    i=.024;n=3
    d=i/(1+i*n)
    assert valor_atual(10000,i,n,'racional_simples')==pytest.approx(valor_atual(10000,d,n,'comercial_simples'))
    d=i/(1+i)
    assert valor_atual(10000,i,n,'racional_composto')==pytest.approx(valor_atual(10000,d,n,'comercial_composto'))

def test_multi_futuros_unicidade():
    r=taxa_anual_fluxos(960,[(30,480),(60,530)])
    assert r==pytest.approx(.5011694555878837,rel=1e-9)
    assert 480/(1+r)**(30/365)+530/(1+r)**(60/365)==pytest.approx(960,abs=1e-8)
    assert taxa_anual_fluxos(1000,[(365,1000)])==pytest.approx(0,abs=1e-9)
    assert taxa_anual_fluxos(1000,[(365,800)])==pytest.approx(-.2,rel=1e-9)

@pytest.mark.parametrize('pagamentos',[[],[(0,100)],[(2,0)],[(1,-4)],[(1,float('inf'))]])
def test_fluxos_invalidos(pagamentos):
    with pytest.raises(ValueError):taxa_anual_fluxos(100,pagamentos)

@pytest.mark.parametrize('n,expected',[(2,18000/(1+.017*4)),(6,24000/(1.011**18))])
def test_gabaritos_numericos(n,expected):
    if n==2:
        assert valor_atual(18000,.017,4,'racional_simples')==pytest.approx(expected)
    else:
        assert valor_atual(24000,.011,18,'racional_composto')==pytest.approx(expected)

def test_datas_com_cap04():
    assert receber_dias(date(2026,1,1),date(2026,4,1))==90
    with pytest.raises(ValueError):receber_dias(date(2026,4,1),date(2026,1,1))

def test_exportacao_e_figura(tmp_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ordens=comparar_propostas([A,B]);arq=exportar_comparacao_csv(ordens,tmp_path/'propostas.csv')
    with arq.open(encoding='utf-8-sig',newline='') as f:
        l=list(csv.DictReader(f,delimiter=';'))
    assert len(l)==2 and l[0]['nome']=='B'
    assert float(l[0]['liquido'])==pytest.approx(94300)
    fig,ax=grafico_propostas(ordens,tmp_path/'comparacao.png')
    assert len(ax.patches)==2 and (tmp_path/'comparacao.png').stat().st_size>1000
    plt.close(fig)
    assert formato_brl(94300)=='R$ 94.300,00'
    assert formato_brl(-1234.5)=='-R$ 1.234,50'
