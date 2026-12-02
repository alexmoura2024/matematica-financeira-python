import numpy as np
import pytest
from codigo import risco_cenarios as r


def test_retorno_simples():
    assert np.allclose(r.retorno_simples([100, 110, 99]), [0.1, -0.1])


def test_retorno_invalido():
    with pytest.raises(ValueError): r.retorno_simples([100, 0])


def test_volatilidade_amostral():
    assert np.isclose(r.volatilidade_amostral([0.01, -0.01]), np.sqrt(0.0002))


def test_cov_amostral():
    x = [[0.01,0.02],[-0.01,-0.02],[0.02,0.04]]
    assert np.allclose(r.matriz_covariancia(x), np.cov(np.asarray(x), rowvar=False, ddof=1))


def test_diversificacao_perfeita():
    cov = np.array([[.04, -.04],[-.04, .04]])
    assert abs(r.risco_carteira([.5,.5],cov)) < 1e-12


def test_sem_correlacao():
    assert np.isclose(r.risco_carteira([.5,.5],np.diag([.04,.09])), np.sqrt(.0325))


def test_pesos_invalidos():
    with pytest.raises(ValueError): r.risco_carteira([.4,.4],np.eye(2))


def test_cov_indefinida():
    with pytest.raises(ValueError): r.risco_carteira([.5,.5],[[1,2],[2,1]])


def test_ganhos_carteira():
    assert np.allclose(r.ganhos_carteira([[.05,-.01],[-.02,.03]],[.6,.4],1000), [26,0])


def test_var_es_historico_inteiro():
    x = list(range(1, 21))
    assert r.var_historico(x, .9) == 18
    assert r.es_historico(x,.9) == pytest.approx(19.5)


def test_es_historico_frac():
    x = list(range(1, 11))
    assert r.var_historico(x, .85) == 9
    assert r.es_historico(x,.85) == pytest.approx((10 + .5*9)/1.5)


def test_es_pelo_menos_var():
    rng=np.random.default_rng(32)
    x=rng.normal(size=250)
    for a in (.9,.95,.975,.99):
        assert r.es_historico(x,a) >= r.var_historico(x,a)


def test_normal_95():
    assert r.var_normal(0,1,.95) == pytest.approx(1.6448536269514722)
    assert r.es_normal(0,1,.95) == pytest.approx(2.062712807507425)


def test_normal_mu_shift():
    assert r.var_normal(.01,.02,.95,100000) == pytest.approx(2289.707253902945,abs=.01)


def test_normal_ordering():
    for a in (.9,.95,.99):
        assert r.es_normal(.01,.02,a) >= r.var_normal(.01,.02,a)


def test_var_invalid_alpha():
    for a in (0,1,-.1,1.1):
        with pytest.raises(ValueError): r.var_historico([1,2,3],a)


def test_es_invalid_alpha():
    with pytest.raises(ValueError): r.es_normal(.1,.2,1)


def test_excecoes():
    assert r.excecoes_var([3,5,7,2],[4,4,7,1])["excecoes"]==2


def test_excecoes_taxa():
    assert r.excecoes_var([3,5,7,2],4)["taxa"]==.5


def test_vpl():
    assert r.vpl_cenario(100,[60,60],[10,10],.1) == pytest.approx(-100+50/1.1+50/1.1**2)


def test_vpl_taxa_errada():
    with pytest.raises(ValueError): r.vpl_cenario(100,[100],[20],-1)


def test_cenarios_medios():
    mean,std=r.cenarios_discretos([100,0,-100],[.2,.6,.2])
    assert mean == pytest.approx(0)
    assert std == pytest.approx(np.sqrt(4000))


def test_cenarios_prob_invalida():
    with pytest.raises(ValueError): r.cenarios_discretos([10,20],[.5,.6])


def test_positive_losses_policy():
    # Amostra sempre positiva pode gerar VaR < 0; não truncar nem esconder.
    assert r.var_historico([-5,-4,-3,-2,-1],.95) == -1
    assert r.es_historico([-5,-4,-3,-2,-1],.95) == pytest.approx(-1)


def test_no_data_mutation():
    a=np.array([-1.,0,1,2,3])
    _=r.es_historico(a,.9)
    assert np.array_equal(a,[-1.,0,1,2,3])


def test_nas_exceptions():
    with pytest.raises(ValueError): r.excecoes_var([1,2,3],[1,2])


def test_normal_zero_sigma():
    assert r.var_normal(.01,0,.95,100) == pytest.approx(-1)
    assert r.es_normal(.01,0,.95,100) == pytest.approx(-1)


def test_risk_scale():
    cov=np.array([[.04,.012],[.012,.09]])
    val=r.risco_carteira([.6,.4],cov)
    assert val == pytest.approx(np.sqrt(.6**2*.04+.4**2*.09+2*.6*.4*.012))


def test_es_tail_extreme():
    x=np.r_[np.zeros(99), 1000]
    assert r.var_historico(x,.95)==0
    assert r.es_historico(x,.95)==pytest.approx(200)


def test_scenario_mean_not_a_guarantee():
    mean,std=r.cenarios_discretos([100,-100],[.9,.1])
    assert mean==pytest.approx(80)
    assert std==pytest.approx(60)


# R40: limites do quantil inverso e cauda empírica fracionária.
def test_var_ponto_grade_arredondado():
    x = list(range(1, 51))
    assert r.var_historico(x, .14) == 7
    assert r.var_historico(x, np.nextafter(.14, 1.)) == 8


@pytest.mark.parametrize('perdas', [[1., 2., 3.], [-3., -2., -1.], [7., 7., 7.]])
def test_es_cauda_minima(perdas):
    alpha = np.nextafter(1., 0.)
    assert r.es_historico(perdas, alpha) == pytest.approx(max(perdas))


def test_es_cauda_empate_fracionario():
    assert r.es_historico([1., 4., 4., 10.], .625) == pytest.approx(8.)
