"""Testes independentes das saídas e propriedades do módulo do Capítulo 14."""
import csv, math
import numpy as np
import pytest
from plataforma_financeira import cap14 as a
from codigo import risco_cenarios as historico


def test_retorno_acumulado_telesco():
    q=a.auditar_retornos([100,110,99])
    assert q['retornos']==pytest.approx([.1,-.1]);assert q['retorno_acumulado']==pytest.approx(-.01)
    assert abs(q['residuo_acumulado'])<1e-12

def test_vol_amostral_nao_populacional():
    q=a.auditar_retornos([100,101,98.98,101.9494,101.9494])
    assert q['n_retornos']==4
    assert q['volatilidade_amostral']==pytest.approx(np.std(q['retornos'],ddof=1))

def test_retornos_positivos_obrigatorios():
    with pytest.raises(ValueError):a.auditar_retornos([100,0,99])

@pytest.mark.parametrize('p',[[],[99],[99,100], [100,102,float('nan')],[100,102,float('inf')]])
def test_retornos_amostra_invalida(p):
    with pytest.raises(ValueError):a.auditar_retornos(p)

def test_retorno_nao_muda_fonte():
    x=[100,110,99];a.auditar_retornos(x);assert x==[100,110,99]

def test_risco_carteira_livro():
    q=a.auditar_carteira([.6,.4],[[.04,.012],[.012,.09]], [.10,.20])
    assert q['variancia']==pytest.approx(.03456)
    assert q['volatilidade']==pytest.approx(math.sqrt(.03456))
    assert q['retorno_esperado']==pytest.approx(.14)
    assert sum(q['contribuicoes_variancia'])==pytest.approx(q['variancia'])

def test_contribuicoes_assimetria_peso_zero():
    q=a.auditar_carteira([1,0],[[.04,.01],[.01,.09]])
    assert q['contribuicoes_variancia'][1]==0

def test_carteira_multiplos_ativos():
    s=np.diag([.01,.04,.09]);q=a.auditar_carteira([.2,.3,.5],s)
    assert q['variancia']==pytest.approx(.2**2*.01+.3**2*.04+.5**2*.09)

@pytest.mark.parametrize('cov',[[[1,2],[2,1]],[[1,2],[3,1]],[[.01]],[[float('nan'),0],[0,1]]])
def test_carteira_matrizes_invalidas(cov):
    with pytest.raises(ValueError):a.auditar_carteira([.5,.5],cov)

@pytest.mark.parametrize('p',[[0.4,0.4],[1],['a',0],[1,float('inf')]])
def test_carteira_pesos_invalidos(p):
    with pytest.raises(ValueError):a.auditar_carteira(p,[[.04,0],[0,.09]])

def test_correlacoes_extremos():
    rows=a.estresse_correlacao(.6,.2,.3,[-1,0,.2,1])
    assert rows[0]['volatilidade']==pytest.approx(0,abs=2e-9)
    assert rows[1]['volatilidade']==pytest.approx(math.sqrt(.0288))
    assert rows[2]['volatilidade']==pytest.approx(math.sqrt(.03456))
    assert rows[3]['volatilidade']==pytest.approx(.24)

@pytest.mark.parametrize('p,s1,s2,r',[(1.1,.2,.3,[0]),(-.1,.2,.3,[0]),(.5,-.1,.3,[0]),(.5,.2,.3,[1.01]),(.5,.2,.3,[-1.1])])
def test_correlacao_invalida(p,s1,s2,r):
    with pytest.raises(ValueError):a.estresse_correlacao(p,s1,s2,r)

@pytest.mark.parametrize('level,expected_var,expected_es',[(.9,18,19.5),(.85,17,19.0)])
def test_historico_integral(level,expected_var,expected_es):
    # Para alpha=.85, cauda de 3 observações: 18,19,20 => ES=19.
    q=a.auditar_cauda_historica(range(1,21),level)
    assert q['var']==expected_var;assert q['es']==pytest.approx(expected_es)
    assert q['residuo_es']==pytest.approx(0)

def test_historico_fracionario():
    q=a.auditar_cauda_historica(range(1,11),.85)
    assert q['var']==9;assert q['massa_cauda']==pytest.approx(1.5)
    assert q['es']==pytest.approx((10+.5*9)/1.5)
    assert q['pesos_cauda'][:3]==pytest.approx([1,.5,0])

def test_empates_no_quantile():
    q=a.auditar_cauda_historica([0,0,0,0,100],.8)
    assert q['var']==0;assert q['es']==pytest.approx(100)

def test_perdas_negativas_preservadas():
    q=a.auditar_cauda_historica([-5,-4,-3,-2,-1],.9)
    assert q['var']==-1 and q['es']==-1

@pytest.mark.parametrize('a_',[-1,0,1,2,float('nan'),True])
def test_confianca_invalida(a_):
    with pytest.raises(ValueError):a.auditar_cauda_historica([1,2,3],a_)

@pytest.mark.parametrize('alpha,expected_var,expected_es',[(0.95,16198.536269514716,20377.128075074288),(.99,23013.47874040841,26402.14220345806)])
def test_normal_exercicio_14_20(alpha,expected_var,expected_es):
    q=a.auditar_risco_normal(.0005,.02,500000,[alpha])[0]
    assert q['var']==pytest.approx(expected_var,abs=1e-7)
    assert q['es']==pytest.approx(expected_es,abs=1e-7)
    assert q['gap_es_var']>=0

@pytest.mark.parametrize('mu,s,p',[(float('nan'),.02,1000),(.01,-.02,1000),(.01,.02,0),(.01,.02,-1),(True,.02,1000)])
def test_parametros_normais_invalidos(mu,s,p):
    with pytest.raises(ValueError):a.auditar_risco_normal(mu,s,p)

def test_sigma_zero_perda_negativa():
    q=a.auditar_risco_normal(.01,0,100,[.95])[0]
    assert q['var']==q['es']==pytest.approx(-1)

def test_comparar_metodos_mesmo_horizonte():
    q=a.comparar_metodos([1,2,3,4,5],.01,.02,1000,.8,horizonte='1 mês')
    assert q['historico']['horizonte']==q['normal']['horizonte']=='1 mês'
    assert q['historico']['var']==4


def test_backtest_estrito():
    q=a.auditar_backtest([3,5,7,2],[4,4,7,1],.95)
    assert q['excecoes']==2 and q['indicadores_excecao']==[0,1,0,1]
    assert q['taxa']==.5 and q['excecoes_esperadas']==pytest.approx(.2)


def test_backtest_extremo_zero():
    q=a.auditar_backtest([0,0,0,0],1,.95)
    assert q['excecoes']==0 and q['p_cauda_binomial_independente']==pytest.approx(1)


def test_backtest_extremo_todos():
    q=a.auditar_backtest([2,3,4,5],1,.9)
    assert q['excecoes']==4
    assert q['p_cauda_binomial_independente']==pytest.approx(.1**4)

@pytest.mark.parametrize('limits',[[1,2],[1,float('inf'),3],[1,2,3,4,5],True])
def test_backtest_limiar_invalido(limits):
    with pytest.raises(ValueError):a.auditar_backtest([3,5,7,2],limits)


def test_cenarios_livro():
    q=a.auditar_cenarios([-30,10,50],[.2,.5,.3])
    assert q['vpl_esperado']==pytest.approx(14)
    assert q['desvio_populacional']==pytest.approx(28)
    assert q['probabilidade_vpl_negativo']==pytest.approx(.2)

@pytest.mark.parametrize('values,probs',[([1,2],[1,1]),([1,2],[-.1,1.1]),([1,2],[.5]),([1],[float('nan')])])
def test_cenarios_prob_invalidas(values,probs):
    with pytest.raises(ValueError):a.auditar_cenarios(values,probs)


def test_projeto_tres_receitas():
    q=a.sensibilidade_projeto(100,[60,60],[10,10],.1,[.8,1,7/6])
    assert q[0]['vpl']==pytest.approx(-100+38/1.1+38/1.1**2)
    assert q[1]['vpl']==pytest.approx(-100+50/1.1+50/1.1**2)
    assert q[2]['vpl']==pytest.approx(-100+60/1.1+60/1.1**2)

@pytest.mark.parametrize('r,c,m',[([2],[1,1],[1]),([2],[1],[-1]),([2],[1],[float('inf')])])
def test_projeto_invalido(r,c,m):
    with pytest.raises(ValueError):a.sensibilidade_projeto(5,r,c,.1,m)


def test_exportar_csv_utf8(tmp_path):
    p=tmp_path/'dados.csv';a.exportar_csv(a.auditar_risco_normal(.0005,.02,500000),p)
    with p.open(encoding='utf-8-sig') as f:
        z=list(csv.DictReader(f,delimiter=';'))
    assert len(z)==2 and z[0]['confianca']=='0.95'


def test_grafico_criacao(tmp_path):
    p=tmp_path/'grafico.png';a.grafico_risco(a.auditar_risco_normal(.0005,.02,500000),p)
    assert p.is_file() and p.stat().st_size>10000


def test_integridade_motor_original():
    assert historico.var_historico(range(1,21),.9)==18
    assert historico.es_historico(range(1,21),.9)==pytest.approx(19.5)
    assert a.auditar_cauda_historica(range(1,21),.9)['var']==18


def test_sem_mutacao_entrada():
    losses=[1,2,3,4]; probs=[.25,.25,.25,.25]
    a.auditar_cauda_historica(losses,.8);a.auditar_cenarios(losses,probs)
    assert losses==[1,2,3,4] and probs==[.25]*4
