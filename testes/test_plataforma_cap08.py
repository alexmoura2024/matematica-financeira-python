"""Módulo 8: condições de fronteira, reconciliação e integração cumulativa."""
import copy
import csv
import math
import pytest
from codigo.amortizacao import cronograma, prestacao_price
from plataforma_financeira.cap08 import (simular,auditar_cronograma,brl,
                       comparar_cenarios,exportar_csv,grafico_comparativo)
from plataforma_financeira.cap07 import vp_uniforme

@pytest.mark.parametrize('sistema',['PRICE','SAC'])
@pytest.mark.parametrize('taxa',[0,.000000001,.01,.15])
@pytest.mark.parametrize('periodos',[1,3,12,24])
def test_reconciliacao_fronteiras(sistema,taxa,periodos):
    z=simular(10000,taxa,periodos,sistema=sistema)
    assert z['auditoria']['aprovado']
    assert z['numero_prestacoes']==periodos
    assert z['auditoria']['saldo_final']==pytest.approx(0,abs=1e-5)
    assert z['auditoria']['vp_pagamentos']==pytest.approx(10000,rel=1e-10)
    assert z['taxa_implicita']==pytest.approx(taxa,abs=1e-10)

@pytest.mark.parametrize('sistema',['PRICE','SAC'])
@pytest.mark.parametrize('estrategia',['reduzir_prazo','reduzir_prestacao'])
def test_extra_reconcilia(sistema,estrategia):
    z=simular(120000,.01,24,sistema=sistema,extras={6:15000},estrategia=estrategia)
    assert z['auditoria']['extras']==pytest.approx(15000)
    assert z['auditoria']['amortizacoes']+z['auditoria']['extras']==pytest.approx(120000)
    assert z['numero_prestacoes']<=24
    assert z['auditoria']['vp_pagamentos']==pytest.approx(120000)

@pytest.mark.parametrize('sistema',['PRICE','SAC'])
def test_extra_quita_total(sistema):
    z=simular(10000,.01,12,sistema=sistema,extras={1:100000})
    assert z['numero_prestacoes']==1
    assert z['auditoria']['saldo_final']==0

@pytest.mark.parametrize('valor',[0,-100,float('nan'),float('inf'),True,'texto'])
def test_principal_invalido(valor):
    with pytest.raises(ValueError):simular(valor,.01,12)

@pytest.mark.parametrize('valor',[-.1,float('nan'),float('inf'),True,'xx'])
def test_taxa_invalida(valor):
    with pytest.raises(ValueError):simular(10000,valor,12)

@pytest.mark.parametrize('valor',[10000,10001,-10,float('nan'),True])
def test_tarifa_invalida(valor):
    with pytest.raises(ValueError):simular(10000,.01,12,tarifa_inicial=valor)

@pytest.mark.parametrize('valor',[-5,float('nan'),True])
def test_seguro_invalido(valor):
    with pytest.raises(ValueError):simular(10000,.01,12,seguro_periodico=valor)

@pytest.mark.parametrize('sistema',['PRICE','SAC'])
def test_tabela_juros_12(sistema):
    z=simular(120000,.01,12,sistema=sistema)
    esperado=7942.255696812 if sistema=='PRICE' else 7800.0
    assert z['juros']==pytest.approx(esperado,abs=1e-5)

@pytest.mark.parametrize('sistema',['PRICE','SAC'])
def test_escala_vp_cap07(sistema):
    z=simular(100000,.012,12,sistema=sistema)
    if sistema=='PRICE':
        assert vp_uniforme(z['linhas'][0]['prestacao'],.012,12)==pytest.approx(100000)
    else:
        vp=sum(row['desembolso']/1.012**row['periodo'] for row in z['linhas'])
        assert vp==pytest.approx(100000)

def test_custo_com_tarifa_seguro():
    z=simular(20000,.015,12,tarifa_inicial=400,seguro_periodico=35)
    assert z['caixa_liquido']==19600
    assert z['taxa_implicita']==pytest.approx(.0213352570895,abs=1e-10)
    assert z['taxa_anual_implicita']==pytest.approx(.2883085564,abs=1e-9)
    assert z['taxa_implicita']>.015

def test_custo_zero_taxa_e_seguro():
    z=simular(1200,0,12)
    assert z['taxa_implicita']==pytest.approx(0)
    assert z['juros']==pytest.approx(0)

def test_comparar_cenarios():
    a=comparar_cenarios(120000,.01,24,extras={6:15000})
    assert len(a)==6
    assert [x['cenario'] for x in a[:3]]==['sem_extra','reduzir_prazo','reduzir_prestacao']
    assert [x['sistema'] for x in a]==['SAC']*3+['PRICE']*3
    assert all(abs(x['vp']-120000)<1e-6 for x in a)

def test_sem_antecipacao_zerada():
    a=comparar_cenarios(120000,.01,24)
    for s in ('SAC','PRICE'):
        g=[x for x in a if x['sistema']==s]
        assert g[0]['juros']==pytest.approx(g[1]['juros'])
        assert g[1]['juros']==pytest.approx(g[2]['juros'])

def test_cenarios_juros_reduzem():
    a=comparar_cenarios(120000,.01,24,extras={6:15000})
    for s in ('SAC','PRICE'):
        t={x['cenario']:x['juros'] for x in a if x['sistema']==s}
        assert t['reduzir_prazo']<t['reduzir_prestacao']<t['sem_extra']

def test_detecta_saldo_adulterado():
    a=cronograma(20000,.01,12)
    a[1]['saldo_final']+=1
    with pytest.raises(ArithmeticError,match='saldo final'):
        auditar_cronograma(a,20000,.01)

def test_detecta_juros_adulterados():
    a=cronograma(20000,.01,12)
    a[2]['juros']+=.01
    with pytest.raises(ArithmeticError,match='juros'):
        auditar_cronograma(a,20000,.01)

def test_detecta_periodos_adulterados():
    a=cronograma(20000,.01,12)
    a[0]['periodo']=2
    with pytest.raises(ArithmeticError,match='período'):
        auditar_cronograma(a,20000,.01)

def test_detecta_tabela_vazia():
    with pytest.raises(ValueError):auditar_cronograma([],100,.01)

def test_csv_utf8(tmp_path):
    z=simular(12000,.01,12)
    arquivo=exportar_csv(z['linhas'],tmp_path/'dados'/'tabela.csv')
    with arquivo.open('r',encoding='utf-8-sig',newline='') as f:
        linhas=list(csv.DictReader(f,delimiter=';'))
    assert len(linhas)==12 and 'saldo_final' in linhas[0]

def test_csv_colunas_inconsistentes(tmp_path):
    with pytest.raises(ValueError): exportar_csv([{'a':1},{'b':2}],tmp_path/'x.csv')

def test_grafico_exporta(tmp_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    a=comparar_cenarios(10000,.01,12,extras={4:2000})
    fig,ax=grafico_comparativo(a,tmp_path/'comparacao.png')
    assert (tmp_path/'comparacao.png').stat().st_size>1000
    plt.close(fig)

def test_brl_brasileiro():
    assert brl(1234.56)=='R$ 1.234,56'
    assert brl(-1234.56)=='-R$ 1.234,56'
