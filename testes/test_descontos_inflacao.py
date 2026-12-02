from datetime import date, timedelta
from math import isclose, prod
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'codigo'))
from descontos_fluxos import (
    vp_racional_simples, vp_comercial_simples, vp_racional_composto,
    vp_comercial_composto, taxa_equivalente_desconto_composto,
    custo_periodo, anualizar_periodo, valor_presente_fluxos,
    pagamento_equivalente, custo_anual_fluxos)
from inflacao_poder_compra import (
    fator_precos,inflacao_acumulada,valor_corrigido,valor_em_reais_base,
    retorno_real,retorno_nominal_de_real,serie_poder_compra)


def test_quatro_metodos_desconto():
    assert isclose(vp_racional_simples(10000,.024,3), 10000/1.072)
    assert isclose(vp_comercial_simples(10000,.024,3), 9280)
    assert isclose(vp_racional_composto(10000,.024,3), 10000/1.024**3)
    assert isclose(vp_comercial_composto(10000,.024,3),10000*.976**3)


def test_taxa_desconto_equivalente_por_periodo():
    taxa = .024
    d=taxa_equivalente_desconto_composto(taxa)
    for n in (0, .5, 1, 3, 14):
        assert isclose(vp_comercial_composto(10000,d,n), vp_racional_composto(10000,taxa,n))


def test_racional_comercial_simples_mesma_taxa():
    n=3
    assert vp_comercial_simples(10000,.024,n) < vp_racional_simples(10000,.024,n)
    assert isclose(.024/(1-.024*n), (10000/9280-1)/n)


def test_fluxos_equivalencia():
    fs=[(1,12000),(2,18000)]
    vp = valor_presente_fluxos(fs,.02)
    assert isclose(vp,12000/1.02+18000/1.02**2)
    assert isclose(pagamento_equivalente(fs,.02,1.5),vp*1.02**1.5)


def test_tarifas_e_custo():
    liquido_a=vp_racional_composto(100000,.02,3)-900
    liquido_b=vp_comercial_simples(100000,.018,3)-300
    assert liquido_b>liquido_a
    assert custo_periodo(liquido_a,100000)>custo_periodo(liquido_b,100000)
    assert isclose(anualizar_periodo(custo_periodo(liquido_a,100000),90), (100000/liquido_a)**(365/90)-1)


def test_custo_fluxos_pagamento_unico():
    d=date(2026,1,1)
    p=d+timedelta(days=365)
    assert isclose(custo_anual_fluxos(900,d,[(p,990)]),.1,abs_tol=1e-12)


def test_custo_fluxos_duas_parcelas():
    d=date(2026,1,1)
    p=[(d+timedelta(days=30),480),(d+timedelta(days=60),530)]
    r=custo_anual_fluxos(960,d,p)
    assert isclose(960,sum(v/(1+r)**((t-d).days/365) for t,v in p),rel_tol=1e-12)
    assert r>0


def test_custo_fluxos_taxa_negativa_valida():
    d=date(2026,1,1)
    r=custo_anual_fluxos(1100,d,[(d+timedelta(days=365),1000)])
    assert isclose(r,1000/1100-1)


def test_valida_inconsistencias_desconto():
    with pytest.raises(ValueError): vp_comercial_simples(100,.12,9)
    with pytest.raises(ValueError): vp_racional_simples(100,-.5,3)
    with pytest.raises(ValueError): vp_racional_composto(100,-1,3)
    with pytest.raises(ValueError): custo_periodo(0,100)
    with pytest.raises(ValueError): anualizar_periodo(.1,0)
    with pytest.raises(ValueError): custo_anual_fluxos(100,date(2026,1,1),[(date(2026,1,1),110)])


def test_inflacao_nao_somar_percentuais():
    variacoes=[.004,.008,-.003,.006]
    assert isclose(fator_precos(variacoes),prod(1+x for x in variacoes))
    assert isclose(inflacao_acumulada(variacoes),.015049879424,rel_tol=1e-12)
    assert not isclose(inflacao_acumulada(variacoes),sum(variacoes))


def test_poder_compra():
    assert isclose(valor_corrigido(1000,[.05]),1050)
    assert isclose(valor_em_reais_base(1050,[.05]),1000)
    assert isclose(serie_poder_compra([5000,5200,5400],[100,104,110])[-1],5400/1.1)


def test_fisher_exact():
    real=retorno_real(.12,.06)
    assert isclose(real,1.12/1.06-1)
    assert isclose(retorno_nominal_de_real(real,.06),.12)
    assert not isclose(real,.12-.06)


def test_deflacao_e_retorno_real():
    assert isclose(retorno_real(.10,-.02),1.10/.98-1)
    assert inflacao_acumulada([-.01,-.02])<0


def test_dados_invalidos_inflacao():
    with pytest.raises(ValueError): fator_precos([-.999, -1])
    with pytest.raises(ValueError): retorno_real(.1,-1)
    with pytest.raises(ValueError): serie_poder_compra([100,110],[100])
    with pytest.raises(ValueError): serie_poder_compra([100],[0])
