"""Auditoria Monte Carlo: propriedades, reprodutibilidade e benchmarks externos."""
import csv, math
import numpy as np
import pytest
from statistics import NormalDist
from plataforma_financeira import cap15 as mc
from codigo import monte_carlo as historico


def test_benchmark_decimais_livro():
    q=mc.relatorio_projeto(5000)
    assert q['media_analitica']==pytest.approx(19368.89556724268,abs=.02)
    assert q['desvio_analitico']==pytest.approx(21792.906108,abs=.02)
    assert q['p_perda_analitica']==pytest.approx(.1871,abs=.0001)
    assert q['residuo_benchmark']==pytest.approx(0,abs=1e-9)


def test_media_e_prob_na_amostra():
    q=mc.relatorio_projeto(20000,2026)
    assert abs(q['media_mc']-q['media_analitica'])<4*q['desvio_analitico']/math.sqrt(20000)
    assert abs(q['p_perda_mc']-q['p_perda_analitica'])<.015
    assert q['ic_media'][0]<q['media_mc']<q['ic_media'][1]
    assert q['ic_wilson'][0]<q['p_perda_mc']<q['ic_wilson'][1]


def test_semente_repetibilidade():
    x=mc.relatorio_projeto(3456,2026)
    y=mc.relatorio_projeto(3456,2026)
    assert x==y


def test_semente_diferente():
    assert mc.relatorio_projeto(1000,2026)['media_mc']!=mc.relatorio_projeto(1000,2027)['media_mc']


def test_premissas_nao_mutadas():
    opts={'rho':-.2,'anos':5,'taxa':.08}
    mc.relatorio_projeto(500,**opts)
    assert opts=={'rho':-.2,'anos':5,'taxa':.08}


def test_projeto_deterministico():
    x=mc.relatorio_projeto(100,sd_receita=0,sd_custo=0)
    assert x['media_mc']==pytest.approx(x['media_analitica'])
    assert x['desvio_mc']==pytest.approx(0,abs=1e-8)
    assert x['p_perda_mc']==0
    assert x['p_perda_analitica']==0


def test_projeto_certeza_perda():
    x=mc.relatorio_projeto(100,investimento=1_000_000,sd_receita=0,sd_custo=0)
    assert x['p_perda_mc']==1
    assert x['p_perda_analitica']==1
    assert x['ic_wilson'][0]>0.95 and x['ic_wilson'][1]==1


def test_zero_evento_wilson_tem_limite_superior():
    x=mc.relatorio_projeto(100,sd_receita=0,sd_custo=0)
    assert x['ic_wilson'][0]==0 and x['ic_wilson'][1]>0


def test_convergencia_prefixos():
    xs=mc.estudo_convergencia([50,200,500],semente=54)
    assert [r['n'] for r in xs]==[50,200,500]
    for r in xs:
        x=mc.relatorio_projeto(r['n'],semente=54)
        assert r['media_mc']==x['media_mc']
        assert r['p_perda_mc']==x['p_perda_mc']
    assert xs[0]['media_analitica']==xs[-1]['media_analitica']


def test_convergencia_n_consistencia_benchmark():
    rows=mc.estudo_convergencia([500,5000,50000])
    assert rows[-1]['ep_media']<rows[0]['ep_media']/5
    assert rows[-1]['erro_absoluto_media']<500


def test_sensibilidade_rho_preserva_media():
    xs=mc.sensibilidade_correlacao([-.5, .25,.75],n=1000)
    assert xs[0]['desvio_analitico']>xs[1]['desvio_analitico']>xs[2]['desvio_analitico']
    assert xs[0]['p_perda_analitica']>xs[1]['p_perda_analitica']>xs[2]['p_perda_analitica']


def test_rho_extremos():
    xs=mc.sensibilidade_correlacao([-1,1], n=200)
    assert xs[0]['desvio_analitico']>xs[1]['desvio_analitico']


def test_gbm_analitico_mediana():
    x=mc.relatorio_gbm(trajetorias=20000)
    assert x['media_teorica']==pytest.approx(100*math.exp(.08))
    assert x['mediana_teorica']==pytest.approx(100*math.exp(.06))
    assert abs(x['erro_media'])<4*x['ep_media']
    assert x['mediana_teorica']<x['media_teorica']


def test_gbm_deterministico():
    x=mc.relatorio_gbm(mu=.08,sigma=0,trajetorias=30)
    assert x['media_mc']==pytest.approx(x['media_teorica'])
    assert x['mediana_mc']==pytest.approx(x['mediana_teorica'])


def test_gbm_reprodutivel():
    assert mc.relatorio_gbm(trajetorias=2000,semente=42)==mc.relatorio_gbm(trajetorias=2000,semente=42)


def test_antitetico_teoria_e_custo_igual():
    x=mc.comparar_antiteticas(10000, .3)
    assert x['esperanca_exata']==pytest.approx(math.exp(.045))
    assert x['avaliacoes_por_metodo']==20000
    assert x['ep_antitetica']<x['ep_independente']
    assert abs(x['media_antitetica']-x['esperanca_exata'])<5*x['ep_antitetica']


def test_antitetico_zero_desvio():
    x=mc.comparar_antiteticas(20,0)
    assert x['media_antitetica']==x['media_independente']==1
    assert x['razao_ep_empirica'] is None


def test_antitetico_reprodutivel():
    assert mc.comparar_antiteticas(400, .3, 5)==mc.comparar_antiteticas(400,.3,5)


@pytest.mark.parametrize('n',[0,1,-1,True,2.1,'100',float('nan'),1_000_000])
def test_n_rejeitado(n):
    with pytest.raises(ValueError):mc.relatorio_projeto(n)


@pytest.mark.parametrize('seed',[-1,True,2.3,'x',float('inf')])
def test_semente_rejeitada(seed):
    with pytest.raises(ValueError):mc.relatorio_projeto(100,semente=seed)


@pytest.mark.parametrize('alpha',[0,1,-.1,1.1,float('nan'),True])
def test_confianca_rejeitada(alpha):
    with pytest.raises(ValueError):mc.relatorio_projeto(100,confianca=alpha)


@pytest.mark.parametrize('kw',[{'rho':-1.1},{'rho':1.1},{'taxa':-1.0},{'taxa':float('nan')},
  {'sd_receita':-10},{'sd_custo':-10},{'investimento':-10},{'anos':0},{'anos':2.5},
  {'anos':True},{'receita_media':float('inf')},{'rho':True}])
def test_premissas_invalidas(kw):
    with pytest.raises(ValueError):mc.relatorio_projeto(100,**kw)


@pytest.mark.parametrize('ts',[[],[1,5],[200,100],[100,100],[100,2.5],[True,2],[1_000_000]])
def test_tamanhos_invalidos(ts):
    with pytest.raises(ValueError):mc.estudo_convergencia(ts)


@pytest.mark.parametrize('kw',[{'trajetorias':1},{'trajetorias':True},{'passos':0},
 {'s0':0},{'s0':-2},{'sigma':-1},{'mu':float('nan')},
 {'anos':0},{'sigma':20},{'mu':400}])
def test_gbm_invalidos(kw):
    with pytest.raises(ValueError):mc.relatorio_gbm(**kw)


@pytest.mark.parametrize('kw',[{'n_pares':1},{'n_pares':True},{'desvio':-1},
 {'desvio':6},{'desvio':float('nan')},{'semente':-1}])
def test_antitetica_invalida(kw):
    with pytest.raises(ValueError):mc.comparar_antiteticas(**kw)


def test_exportar_ler_csv(tmp_path):
    rows=mc.estudo_convergencia([100,400])
    p=mc.exportar_csv(rows,tmp_path/'r'/'resultados.csv')
    with p.open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.DictReader(f,delimiter=';'))
    assert len(data)==2 and data[1]['n']=='400'


@pytest.mark.parametrize('rows',[[],[{} ,{'a':1}],[{'a':1},{'b':2}]])
def test_csv_invalido(rows,tmp_path):
    with pytest.raises(ValueError):mc.exportar_csv(rows,tmp_path/'dados.csv')


def test_grafico_numerico_criado(tmp_path):
    p=mc.grafico_convergencia(mc.estudo_convergencia([100,500,1000]),tmp_path/'fig.png')
    assert p.stat().st_size>12000


def test_grafico_sem_linhas(tmp_path):
    with pytest.raises(ValueError):mc.grafico_convergencia([],tmp_path/'fig.png')


def test_reutilizacao_motor_integridade():
    q=historico.projeto_produtivo(5000,semente=2026)
    r=mc.relatorio_projeto(5000,semente=2026)
    assert r['media_mc']==pytest.approx(np.mean(q['vpl']))
    assert r['p_perda_mc']==pytest.approx(np.mean(q['vpl']<0))


def test_integracao_exports():
    from plataforma_financeira import relatorio_mc_projeto,estudo_mc_convergencia
    assert relatorio_mc_projeto(100)['n']==100
    assert estudo_mc_convergencia([100,200])[-1]['n']==200
