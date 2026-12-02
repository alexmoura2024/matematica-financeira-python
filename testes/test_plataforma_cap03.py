import csv
import math
import pytest
from plataforma_financeira.cap03 import (equivalente, proporcional,
    nominal_anual_para_efetiva, efetiva_para_nominal_anual, continua_para_efetiva,
    efetiva_anual_para_continua, prazo_fracionario, custo_pagamento_unico,
    comparar_investimentos, grafico_frequencia, exportar_comparacao_csv)
from plataforma_financeira.cap01 import valor_futuro

@pytest.mark.parametrize('i,orig,dest',[(.15,12,1),(.011,1,12),(.02,1,6),(.18,12,3),(-.02,12,1),(0,1,12)])
def test_ida_e_volta(i,orig,dest):
    j=equivalente(i,orig,dest)
    assert equivalente(j,dest,orig)==pytest.approx(i,abs=1e-12)

@pytest.mark.parametrize('j,m',[(.12,1),(.12,2),(.12,4),(.18,12),(.11,252),(-.04,12),(0,12)])
def test_nominal_inversa(j,m):
    ia=nominal_anual_para_efetiva(j,m)
    assert efetiva_para_nominal_anual(ia,m)==pytest.approx(j,abs=1e-12)

@pytest.mark.parametrize('delta',[-.06,0,.09,.12])
def test_forca_inversa(delta):
    i=continua_para_efetiva(delta)
    assert efetiva_anual_para_continua(i)==pytest.approx(delta,abs=1e-12)

def test_proporcional_nao_equivalente():
    assert proporcional(.02,1,12)==pytest.approx(.24)
    assert equivalente(.02,1,12)==pytest.approx((1.02)**12-1)
    assert equivalente(.02,1,12)>proporcional(.02,1,12)

def test_exemplos_3_1_3_6():
    assert equivalente(.15,12,1)==pytest.approx(.01171491691985)
    r=comparar_investimentos(50000,.011,1,.135,12,12)
    assert r['montante_a']==pytest.approx(57014.30982499267)
    assert r['montante_b']==pytest.approx(56750.0)
    assert r['diferenca_a_menos_b']==pytest.approx(264.30982499267)
    assert nominal_anual_para_efetiva(.18,12)==pytest.approx((1.015)**12-1)
    assert prazo_fracionario(20000,.02,5.5,'exponencial')==pytest.approx(22301.33904853834)
    assert prazo_fracionario(20000,.02,5.5,'linear_final')==pytest.approx(22302.43222464)
    assert custo_pagamento_unico(50000,900,56000)==pytest.approx(56000/49100-1)

def test_exercicios_cap03():
    assert 100*equivalente(.16,12,1)==pytest.approx(1.2445,abs=.0001)
    assert 100*equivalente(.014,1,12)==pytest.approx(18.1559,abs=.0001)
    assert 100*nominal_anual_para_efetiva(.18,4)==pytest.approx(19.2519,abs=.0001)
    assert 100*efetiva_para_nominal_anual(.20,12)==pytest.approx(18.3714,abs=.0001)
    r=comparar_investimentos(25000,.01,1,.25,24,24)
    assert r['montante_a']==pytest.approx(31743.366216,rel=1e-5)
    assert r['montante_b']==pytest.approx(31250.00)
    assert 100*continua_para_efetiva(.09)==pytest.approx(9.4174,abs=.0001)
    e=prazo_fracionario(20000,.05,5.5,'exponencial')
    l=prazo_fracionario(20000,.05,5.5,'linear_final')
    assert l-e==pytest.approx(7.78,abs=.02)
    assert 100*custo_pagamento_unico(50000,1500,56000)==pytest.approx(15.4639,abs=.0001)

@pytest.mark.parametrize('args',[(.15,0,1),(-1,12,1),(.15,12,0),(float('nan'),12,1),(True,12,1),(0,1,float('inf'))])
def test_equivalencia_invalida(args):
    with pytest.raises(ValueError): equivalente(*args)

@pytest.mark.parametrize('j,m',[(.12,0),(.12,2.5),(.12,True),(-13,12),(float('inf'),12)])
def test_nominal_invalida(j,m):
    with pytest.raises(ValueError): nominal_anual_para_efetiva(j,m)

@pytest.mark.parametrize('valores',[(0,.02,5.5,'linear_final'),(1000,-1,2,'exponencial'),(1000,.02,-1,'linear_final'),(1000,.02,2,'inexistente')])
def test_prazo_invalido(valores):
    with pytest.raises(ValueError): prazo_fracionario(*valores)

@pytest.mark.parametrize('args',[(50000,50000,56000),(0,100,56000),(50000,-100,56000),(50000,900,0),(50000,900,56000,0)])
def test_custo_invalido(args):
    with pytest.raises(ValueError): custo_pagamento_unico(*args)

def test_integracao_cap01_02():
    from plataforma_financeira.cap02 import montante
    rate=equivalente(.15,12,1)
    assert montante(10000,rate,12,'composto') == pytest.approx(valor_futuro(10000,.15,1))

def test_csv_e_grafico(tmp_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    d=comparar_investimentos(50000,.011,1,.135,12,12)
    arquivo=exportar_comparacao_csv(d,tmp_path/'t.csv')
    with arquivo.open(encoding='utf-8-sig',newline='') as f:
        linhas=list(csv.reader(f,delimiter=';'))
    assert len(linhas)==len(d)+1
    fig,ax=grafico_frequencia(.12,tmp_path/'freq.png')
    assert (tmp_path/'freq.png').stat().st_size>4000
    assert len(ax.lines)==2
    plt.close(fig)


def test_interface_publica_cap03():
    from plataforma_financeira import taxa_equivalente, comparar_investimentos
    assert taxa_equivalente(.15,12,1)==pytest.approx((1.15)**(1/12)-1)
    assert comparar_investimentos(50000,.011,1,.135,12,12)['maior_montante']=='A'
