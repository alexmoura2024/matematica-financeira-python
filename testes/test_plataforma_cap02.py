import csv
import math
import pytest

from plataforma_financeira.cap01 import valor_futuro
from plataforma_financeira.cap02 import (tabela_capitalizacao, montante, comparar,
    taxa_implicita, taxa_efetiva_anual, exportar_tabela_csv, grafico_comparativo)

@pytest.mark.parametrize('n', [0,1,2,5,12,36])
def test_composto_reutiliza_cap01(n):
    assert montante(40000, .02, n, 'composto') == pytest.approx(valor_futuro(40000, .02, n))

@pytest.mark.parametrize('n', [0,1,2,5,12])
def test_simples_exato(n):
    assert montante(40000, .02, n, 'simples') == pytest.approx(40000*(1+.02*n))

@pytest.mark.parametrize('regime', ['simples','composto'])
def test_tabela_consistencia(regime):
    t = tabela_capitalizacao(40000, .02, 5, regime)
    assert len(t) == 6
    assert t[0].juros_periodo == 0
    assert t[0].saldo_final == 40000
    assert t[-1].saldo_final == pytest.approx(montante(40000,.02,5,regime))
    for x,y in zip(t[:-1],t[1:]):
        assert y.saldo_inicial == pytest.approx(x.saldo_final)
        assert y.saldo_final == pytest.approx(y.saldo_inicial+y.juros_periodo)

@pytest.mark.parametrize('regime', ['simples','composto'])
def test_taxa_inversa(regime):
    v=montante(25000,.015,8,regime)
    assert taxa_implicita(25000,v,8,regime)==pytest.approx(.015)

def test_diferenca_e_cenario_5_meses():
    d=comparar(40000,.02,5)
    assert d['simples']==pytest.approx(44000)
    assert d['composto']==pytest.approx(44163.232128)
    assert d['diferenca_composto_menos_simples']>0

def test_efe_anual():
    assert taxa_efetiva_anual(.12,12)==pytest.approx((1+.12/12)**12-1)

def test_diferenca_n0_n1():
    for n in [0,1]:
        assert comparar(1000,.01,n)['diferenca_composto_menos_simples']==pytest.approx(0,abs=1e-9)

@pytest.mark.parametrize('dados', [(-1,.02,4), (0,.02,4), (100,float('nan'),3), (100,-.01,4), (100,.02,-1),(100,.02,2.5)])
def test_entradas_invalidas(dados):
    with pytest.raises(ValueError): montante(*dados, 'composto')

def test_n0_taxa_inversa_nao_identificada():
    with pytest.raises(ValueError): taxa_implicita(100,100,0,'composto')

def test_exportacao(tmp_path):
    p=exportar_tabela_csv(tabela_capitalizacao(500,.01,2,'simples'),tmp_path/'t.csv')
    with p.open(encoding='utf-8-sig',newline='') as f: l=list(csv.DictReader(f,delimiter=';'))
    assert len(l)==3 and float(l[-1]['saldo_final'])==pytest.approx(510)

def test_grafico(tmp_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax=grafico_comparativo(1000,.02,6,tmp_path/'curva.png')
    assert (tmp_path/'curva.png').stat().st_size>1000
    assert len(ax.lines)==2
    plt.close(fig)


def test_importacao_da_interface_publica_cap02():
    from plataforma_financeira import montante_regime, comparar_regimes, valor_futuro
    assert montante_regime(1000, .02, 4, 'composto') == pytest.approx(valor_futuro(1000,.02,4))
    assert comparar_regimes(1000, .02, 4)['composto'] > 1000
