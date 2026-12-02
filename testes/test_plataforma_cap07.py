import csv
import math
import pytest
from plataforma_financeira.cap01 import FluxoCaixa
from plataforma_financeira.cap07 import (
    brl,fator_vp,fator_vf,calendario_uniforme,avaliar_fluxos,
    vp_uniforme,prestacao,vp_crescente,vp_perpetuidade,
    taxa_implicita_uniforme,resumo_uniforme,exportar_csv,grafico_cronograma)


def test_factores_zero():
    assert fator_vp(0,.01)==0
    assert fator_vp(12,0)==12
    assert fator_vf(12,0)==12

@pytest.mark.parametrize('n,i',[(1,.01),(12,.01),(24,.008),(60,.03),(100,1e-10),(4,-.01)])
def test_factores_somas(n,i):
    assert fator_vp(n,i)==pytest.approx(sum((1+i)**(-t) for t in range(1,n+1)),rel=1e-8)
    assert fator_vf(n,i)==pytest.approx(sum((1+i)**t for t in range(n)),rel=1e-8)
    assert fator_vf(n,i)==pytest.approx(fator_vp(n,i)*(1+i)**n,rel=1e-8)

@pytest.mark.parametrize('modalidade,first,last',[
    ('postecipada',1,12),('antecipada',0,11)])
def test_datas(modalidade,first,last):
    f=calendario_uniforme(1500,12,modalidade=modalidade)
    assert f[0].periodo==first
    assert f[-1].periodo==last

@pytest.mark.parametrize('modalidade,first,last',[
    ('postecipada',4,9),('antecipada',3,8)])
def test_datas_diferidas(modalidade,first,last):
    f=calendario_uniforme(800,6,modalidade=modalidade,carencia=3)
    assert f[0].periodo==first
    assert f[-1].periodo==last

@pytest.mark.parametrize('p,n,i,tipo,c,vp',[
    (1500,12,.01,'postecipada',0,16882.61621023),
    (1500,12,.01,'antecipada',0,17051.44237233),
    (800,6,.012,'postecipada',3,4442.81287213),
    (900,18,0,'postecipada',0,16200.)])
def test_vp_exemplos(p,n,i,tipo,c,vp):
    assert resumo_uniforme(p,n,i,modalidade=tipo,carencia=c)['vp']==pytest.approx(vp,abs=0.005)
    assert vp_uniforme(p,i,n,modalidade=tipo,carencia=c)==pytest.approx(vp,abs=.005)

def test_prestacao_e_reconstrucao():
    p=prestacao(25000,.013,24)
    assert p==pytest.approx(1219.3050556,abs=.0001)
    assert vp_uniforme(p,.013,24)==pytest.approx(25000)

def test_vf_reserva():
    x=resumo_uniforme(500,24,.008)
    assert x['valor_data_focal']==pytest.approx(13171.57755556)
    assert x['soma_nominal']==12000

def test_crescimento():
    assert vp_crescente(1000,.01,.004,12)==pytest.approx(11500.57617908)
    assert vp_crescente(1000,.01,.01,12)==pytest.approx(12000/1.01)
    assert vp_crescente(1000,.01,.01+1e-13,12)==pytest.approx(12000/1.01,rel=1e-7)

def test_perpetuidade():
    assert vp_perpetuidade(1200,.08,crescimento=.025)==pytest.approx(21818.18181818)
    assert vp_perpetuidade(1200,.08)==15000

def test_taxa_implicita():
    i=taxa_implicita_uniforme(12000,1150,12)
    assert i==pytest.approx(.022185466502,abs=1e-9)
    assert vp_uniforme(1150,i,12)==pytest.approx(12000,abs=1e-5)

def test_taxa_negativa():
    i=taxa_implicita_uniforme(2500,1000,2)
    assert i<0
    assert vp_uniforme(1000,i,2)==pytest.approx(2500)

def test_taxa_prazo_entrada_sem_identificacao():
    with pytest.raises(ValueError):taxa_implicita_uniforme(1000,1000,1,modalidade='antecipada')

def test_taxa_sem_raiz_intervalo():
    with pytest.raises(ValueError):taxa_implicita_uniforme(12000,1150,12,limite_inferior=.5,limite_superior=1)

def test_fluxos_sinais_e_data_focal():
    f=[FluxoCaixa(0,-1000),FluxoCaixa(1,1100)]
    x=avaliar_fluxos(f,.1,data_focal=1)
    assert x['vp']==pytest.approx(0)
    assert x['valor_data_focal']==pytest.approx(0)

@pytest.mark.parametrize('rate',[-1.,-2.,float('nan'),float('inf'),True])
def test_taxa_invalida(rate):
    with pytest.raises(ValueError):fator_vp(12,rate)

@pytest.mark.parametrize('n',[True,2.5,-1,'12'])
def test_n_invalido(n):
    with pytest.raises(ValueError):fator_vp(n,.01)

@pytest.mark.parametrize('mod',['',None,'post','antecipadas'])
def test_modalidade_invalida(mod):
    with pytest.raises(ValueError):calendario_uniforme(1500,12,modalidade=mod)

@pytest.mark.parametrize('v',[float('nan'),float('inf'),True])
def test_fluxo_invalido(v):
    with pytest.raises(ValueError):calendario_uniforme(v,12)

@pytest.mark.parametrize('x',[(-.01,-.01),(.01,.02)])
def test_perpetuidade_divergente(x):
    with pytest.raises(ValueError):vp_perpetuidade(100,.01,crescimento=x[1] if x[1]>.01 else .01)

def test_csv(tmp_path):
    a=resumo_uniforme(900,6,.01)
    p=exportar_csv(a['linhas'],tmp_path/'sub'/'parcelas.csv')
    with p.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f,delimiter=';'))
    assert len(rows)==6
    assert rows[0]['periodo']=='1'

def test_grafico(tmp_path):
    import matplotlib.pyplot as plt
    a=resumo_uniforme(900,6,.01)
    fig,_=grafico_cronograma(a['linhas'],tmp_path/'serie.png')
    assert (tmp_path/'serie.png').stat().st_size>5000
    plt.close(fig)

def test_brl():
    assert brl(12500.20)=='R$ 12.500,20'
    assert brl(-123)=='-R$ 123,00'

def test_independencia_legado():
    from codigo.series_pagamentos import vp_uniforme as vp_legacy, prestacao as p_legacy
    for rate in [0,.01,.05]:
        assert vp_uniforme(1500,rate,12)==pytest.approx(vp_legacy(1500,rate,12))
        assert prestacao(25000,rate,24)==pytest.approx(p_legacy(25000,rate,24))
