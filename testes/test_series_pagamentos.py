import math
import pytest
from codigo.series_pagamentos import (
    fator_valor_presente, fator_valor_futuro, vp_uniforme,
    vf_uniforme, prestacao, vp_crescente, vp_fluxos,
    taxa_implicita_uniforme,
)


def test_limite_taxa_zero():
    assert fator_valor_presente(0, 15) == 15
    assert fator_valor_futuro(0, 15) == 15
    assert vp_uniforme(900, 0, 18) == 16200
    assert prestacao(18000, 0, 12) == 1500


def test_valores_de_exemplos():
    assert vp_uniforme(1500, .01, 12) == pytest.approx(16882.61621023)
    assert vp_uniforme(1500, .01, 12, antecipada=True) == pytest.approx(17051.44237233)
    assert vf_uniforme(500, .008, 24) == pytest.approx(13171.57755556)
    assert prestacao(25000, .013, 24) == pytest.approx(1219.30505560)
    assert vp_uniforme(800, .012, 6, carencia=3) == pytest.approx(4442.81287213)
    assert vp_crescente(1000, .01, .004, 12) == pytest.approx(11500.57617908)
    assert vp_fluxos([(1,2000),(2,2500),(3,3000)], .01) == pytest.approx(7342.70858710)


def test_antecipada_consistencia():
    for i in [0, .005, .1]:
        assert vp_uniforme(1000, i, 15, antecipada=True) == pytest.approx(vp_uniforme(1000, i, 15) * (1+i))
        assert vf_uniforme(1000, i, 15, antecipada=True) == pytest.approx(vf_uniforme(1000, i, 15) * (1+i))


def test_identidade_temporal():
    for i in [0, .001, .1, -.02]:
        for n in [1, 10, 60]:
            assert fator_valor_presente(i, n) * (1+i)**n == pytest.approx(fator_valor_futuro(i,n))


def test_taxa_pequena_estabilidade():
    i=1e-13
    n=300
    assert fator_valor_presente(i,n) == pytest.approx(sum((1+i)**(-t) for t in range(1,n+1)), rel=1e-10)


def test_g_igual_i():
    assert vp_crescente(1000, .012, .012, 12) == pytest.approx(12000/1.012)
    assert vp_crescente(1000, .012, .012+1e-14, 12) == pytest.approx(12000/1.012)


def test_prazo_zero():
    assert vp_uniforme(999, .03, 0) == 0
    assert vf_uniforme(999, .03, 0) == 0
    assert vp_crescente(999, .03, .02, 0) == 0


def test_taxa_implicita():
    i=taxa_implicita_uniforme(12000, 1150, 12)
    assert i == pytest.approx(.0221854665021213, abs=1e-10)
    assert vp_uniforme(1150,i,12) == pytest.approx(12000,abs=1e-6)


def test_taxa_sem_raiz_no_intervalo():
    with pytest.raises(ValueError):
        taxa_implicita_uniforme(12000, 1150, 12, taxa_minima=.1,taxa_maxima=.5)


def test_validacao_e_fluxo_entrada():
    for i in [-1.0, -2.0, math.nan, math.inf]:
        with pytest.raises(ValueError): fator_valor_presente(i,12)
    with pytest.raises(ValueError): fator_valor_presente(.01,2.5)
    with pytest.raises(ValueError): prestacao(100,.01,0)
    with pytest.raises(ValueError): vp_fluxos([(-1,500)],.01)
    assert vp_fluxos([(0,-100),(1,105)], .05) == pytest.approx(0)
