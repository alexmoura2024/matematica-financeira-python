"""Capítulo 6 — motor novo, casos adversariais e integrações independentes."""
from __future__ import annotations
import csv
from decimal import Decimal, getcontext
from math import isclose, prod
import pytest
from plataforma_financeira.cap06 import (
    indice_acumulado,inflacao_acumulada,deflacionar_serie,
    retorno_real,nominal_de_real,comparativo_poder_compra,
    vp_nominal_real,exportar_csv,grafico_poder_compra,formato_brl)
from plataforma_financeira.cap01 import valor_presente_liquido,FluxoCaixa

getcontext().prec=35

def test_inflacao_livro_6_1():
    taxas=[.004,.008,-.003,.006]
    saida=indice_acumulado(taxas)
    assert len(saida)==5
    assert isclose(saida[0]['indice'],100)
    assert isclose(saida[-1]['indice'],101.5049879424)
    exato=(Decimal('1.004')*Decimal('1.008')*Decimal('.997')*Decimal('1.006'))-1
    assert isclose(inflacao_acumulada(taxas),float(exato),abs_tol=2e-15)
    assert inflacao_acumulada(taxas) != sum(taxas)

def test_12_meses():
    assert isclose(inflacao_acumulada([.01]*12),1.01**12-1)

def test_deflacao():
    x=deflacionar_serie([100000,108000,116000],[100,105,112])
    assert isclose(x[-1]['valor_real'],116000/1.12)
    y=deflacionar_serie([100000,108000,116000],[200,210,224])
    assert [z['valor_real'] for z in y]==[z['valor_real'] for z in x]

def test_deflacao_base_intermediaria():
    x=deflacionar_serie([100,110,125],[100,110,120],base=1)
    assert isclose(x[1]['valor_real'],110)
    assert isclose(x[0]['valor_real'],110)

def test_fisher_ida_volta():
    for nominal, pi in [(.12,.06),(-.02,.03),(.08,-.01),(0,0),(-.4,-.3)]:
        r=retorno_real(nominal,pi)
        assert isclose(nominal_de_real(r,pi),nominal,abs_tol=1e-12)

def test_salario_poder_de_compra():
    s=comparativo_poder_compra(capital=5000,nominal=.04,inflacao=.06)
    assert isclose(s['montante_nominal'],5200)
    assert isclose(s['montante_real'],5200/1.06)
    assert s['taxa_real']<0

def test_necessidade_mesmo_periodo():
    assert isclose(retorno_real(.15,.07),1.15/1.07-1)

def test_vp_nominal_real_constante():
    fr=[-10000,5000,7000]
    idx=[100,105,110.25]
    a=vp_nominal_real(fr,idx,taxa_real=.07)
    b=valor_presente_liquido([FluxoCaixa(t,f) for t,f in enumerate(fr)],.07)
    assert isclose(a['vp_real'],b)
    assert isclose(a['vp_nominal'],b)
    assert isclose(a['linhas'][2]['fluxo_nominal'],7000*1.1025)

def test_vp_nominal_real_inflacao_variavel():
    a=vp_nominal_real([-2000,800,900,1100],[100,102,109,107],taxa_real=.03)
    assert isclose(a['vp_nominal'],a['vp_real'],abs_tol=1e-9)

def test_vp_fluxos_negativos():
    a=vp_nominal_real([-1000,-200,1700],[100,90,99],taxa_real=-.04)
    assert isclose(a['vp_nominal'],a['vp_real'])

def test_exportacao_csv(tmp_path):
    rows=deflacionar_serie([100,110],[100,104])
    p=exportar_csv(rows,tmp_path/'subdir'/'serie.csv')
    with p.open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.DictReader(f,delimiter=';'))
    assert len(data)==2
    assert data[0]['valor_nominal']=='100.0'

def test_grafico_png(tmp_path):
    import matplotlib.pyplot as plt
    a=deflacionar_serie([100,110],[100,105])
    fig,_=grafico_poder_compra(a,tmp_path/'grafico.png')
    assert (tmp_path/'grafico.png').stat().st_size>1000
    plt.close(fig)

def test_brl():
    assert formato_brl(9345.79)=='R$ 9.345,79'
    assert formato_brl(-8000)=='-R$ 8.000,00'

@pytest.mark.parametrize('taxas',[[.05,-1],[float('nan')],[float('inf')],[True],[],[-2]])
def test_inflacoes_invalidas(taxas):
    with pytest.raises(ValueError):indice_acumulado(taxas)

@pytest.mark.parametrize('serie,indice,base',[
    ([100],[100,101],0),([],[],0),([100],[0],0),([100,200],[100,float('nan')],0),
    ([True],[100],0),([10],[100],True),([10],[100],3)])
def test_series_invalidas(serie,indice,base):
    with pytest.raises(ValueError):deflacionar_serie(serie,indice,base=base)

@pytest.mark.parametrize('n,p',[(-1,.01),(.1,-1),(float('nan'),.02),(.03,True)])
def test_fisher_invalidos(n,p):
    with pytest.raises(ValueError):retorno_real(n,p)

@pytest.mark.parametrize('fluxo,idx,tx',[
    ([1,2],[100],.01),([1],[100],-1),([1],[0],.01),([1],[100],float('inf'))])
def test_vp_invalidos(fluxo,idx,tx):
    with pytest.raises(ValueError):vp_nominal_real(fluxo,idx,taxa_real=tx)

def test_csv_sem_linhas(tmp_path):
    with pytest.raises(ValueError):exportar_csv([],tmp_path/'vazio.csv')

def test_conferencia_cap01_com_flutuacao():
    # força de Fisher permanece exata sob convenções comuns de taxa e preços
    a=vp_nominal_real([1000,-200,500],[100,102,106],taxa_real=.11)
    assert abs(a['diferenca'])<1e-8
