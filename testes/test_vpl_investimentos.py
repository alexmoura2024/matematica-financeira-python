"""Testes para o Capítulo 9 — autor Alex Sander de Moura."""
import math
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codigo"))
from vpl_investimentos import (vpl, vpl_taxas_variaveis, fluxos_projeto,
                               diferenca_incremental, sensibilidade_tma,
                               valor_anual_equivalente, payback, vpl_cenarios,
                               fluxo_operacional_pos_imposto)


def test_vpl_fabrica():
    assert vpl(.12, [-195000,50000,55000,60000,65000,105000]) == pytest.approx(37083.83022373484)


def test_sem_desconto():
    assert vpl(0, [-100,50,60]) == pytest.approx(10)


def test_fluxos_iniciais():
    assert fluxos_projeto(180000, [50000,55000,60000,65000,70000],15000,20000) == (
        -195000,50000,55000,60000,65000,105000)


def test_fluxos_recuperacao_parcial():
    assert fluxos_projeto(100, [12,13],10,5,7) == (-110,12,25)


def test_diferenca_incremental():
    assert diferenca_incremental([-160,70,70],[-100,45,45]) == (-60,25,25)


def test_linearidade():
    x,y = [-100,45,45,45],[-160,70,70,70]
    assert vpl(.1,diferenca_incremental(y,x)) == pytest.approx(vpl(.1,y)-vpl(.1,x))


def test_tma_maior_reduz_vpl_fluxo_convencional():
    vals = [v for _,v in sensibilidade_tma([-100,40,40,40],[.05,.1,.2])]
    assert vals[0] > vals[1] > vals[2]


def test_taxas_variaveis_constantes():
    f=[-100,50,70]
    assert vpl_taxas_variaveis([.1,.1],f) == pytest.approx(vpl(.1,f))


def test_taxas_variaveis_algebrica():
    assert vpl_taxas_variaveis([.1,.2],[-100,60,72]) == pytest.approx(-100+60/1.1+72/(1.1*1.2))


def test_vae_reconstroi_vpl():
    v=11908.339594289988
    a=(1-(1.1)**-3)/.1
    assert valor_anual_equivalente(v,.1,3)*a == pytest.approx(v)


def test_vae_taxa_zero():
    assert valor_anual_equivalente(120,0,4) == 30


def test_payback():
    assert payback([-100,40,40,40]) == pytest.approx(2.5)


def test_payback_nao_alcancado():
    assert payback([-100,20,20]) is None


def test_payback_descontado_mais_longo():
    f=[-100,40,40,40,40]
    assert payback(f,.1) > payback(f)


def test_vpl_cenarios_expectativa():
    c=[(.3,[-100,120]),(.7,[-100,80])]
    assert vpl_cenarios(.1,c) == pytest.approx(vpl(.1,[-100,.3*120+.7*80]))


def test_fcff_sem_juros():
    assert fluxo_operacional_pos_imposto(100,.3,20,35,5) == pytest.approx(50)

@pytest.mark.parametrize("taxa", [-1,-1.1,float('inf'),float('nan')])
def test_tma_invalida(taxa):
    with pytest.raises(ValueError): vpl(taxa,[-100,150])


def test_cenario_probabilidade_invalida():
    with pytest.raises(ValueError): vpl_cenarios(.1,[(.4,[-1,2]),(.4,[-1,3])])


def test_fluxos_nao_finitos():
    with pytest.raises(ValueError): vpl(.1,[-100,float('nan')])


def test_capital_giro_invalido():
    with pytest.raises(ValueError): fluxos_projeto(100,[20,20],20,0,21)


def test_periodo_zero():
    with pytest.raises(ValueError): valor_anual_equivalente(10,.1,0)


def test_taxas_incompletas():
    with pytest.raises(ValueError): vpl_taxas_variaveis([.1],[-100,20,30])
