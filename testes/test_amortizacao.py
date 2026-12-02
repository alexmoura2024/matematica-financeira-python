import math
import pytest
from codigo.amortizacao import cronograma, resumo, prestacao_price, taxa_implicita_periodica

@pytest.mark.parametrize('sistema', ['SAC', 'PRICE'])
@pytest.mark.parametrize('taxa', [0.0, 0.01, 0.022])
@pytest.mark.parametrize('n', [1, 12, 24])
def test_invariantes(sistema,taxa,n):
    linhas=cronograma(120000,taxa,n,sistema=sistema)
    r=resumo(linhas)
    assert r['numero_prestacoes'] == n
    assert abs(r['saldo_final'])<1e-8
    assert r['juros']>=0
    assert math.isclose(r['desembolso_total'], 120000+r['juros'],abs_tol=1e-6)
    for row in linhas:
        assert math.isclose(row['saldo_inicial']+row['juros']-row['desembolso'],row['saldo_final'],abs_tol=1e-6)

@pytest.mark.parametrize('sistema', ['SAC', 'PRICE'])
def test_juros_sac_menor_que_price(sistema):
    sac=resumo(cronograma(120000,.01,24,sistema='SAC'))['juros']
    price=resumo(cronograma(120000,.01,24,sistema='PRICE'))['juros']
    assert sac < price

@pytest.mark.parametrize('sistema', ['SAC', 'PRICE'])
@pytest.mark.parametrize('estrategia', ['reduzir_prazo', 'reduzir_prestacao'])
def test_extra_reduz_juros(sistema,estrategia):
    base=resumo(cronograma(120000,.01,24,sistema=sistema))
    alt=resumo(cronograma(120000,.01,24,sistema=sistema,
                         extras={6:15000},estrategia=estrategia))
    assert alt['juros'] < base['juros']
    assert alt['numero_prestacoes'] <= 24
    assert alt['extraordinario'] == pytest.approx(15000)
    if estrategia=='reduzir_prazo':
        assert alt['numero_prestacoes']<24
    else:
        assert alt['numero_prestacoes']==24

def test_price_prestacoes_constantes():
    rows=cronograma(120000,.01,12,sistema='PRICE')
    assert max(r['prestacao'] for r in rows)-min(r['prestacao'] for r in rows)<1e-7

def test_sac_amortizacao_constante():
    rows=cronograma(120000,.01,12,sistema='SAC')
    assert all(r['amortizacao']==pytest.approx(10000) for r in rows)
    assert rows[0]['prestacao']==pytest.approx(11200)
    assert rows[-1]['prestacao']==pytest.approx(10100)

def test_price_vp_igual_principal():
    p=prestacao_price(120000,.01,12)
    assert sum(p/(1.01)**t for t in range(1,13))==pytest.approx(120000)

def test_taxa_fluxos_sem_tarifa():
    p=prestacao_price(20000,.015,12)
    assert taxa_implicita_periodica(20000,[p]*12)==pytest.approx(.015,abs=1e-10)

def test_taxa_fluxos_com_tarifa_seguro():
    p=prestacao_price(20000,.015,12)
    rate=taxa_implicita_periodica(19600,[p+35]*12)
    assert rate > .015
    assert (1+rate)**12-1 > (1+.015)**12-1

@pytest.mark.parametrize('bad', [0,-100,float('nan')])
def test_principal_invalido(bad):
    with pytest.raises(ValueError): cronograma(bad,.01,12)

@pytest.mark.parametrize('bad', [0,-1,1.5,True])
def test_periodos_invalidos(bad):
    with pytest.raises(ValueError): cronograma(1000,.01,bad)

def test_extra_impossivel_trunca_sem_juros_futuros():
    a=cronograma(1000,.01,12,extras={1:1e6})
    assert len(a)==1
    assert a[0]['saldo_final']==0

def test_juros_zero_estrategias():
    for s in ['SAC','PRICE']:
        for e in ['reduzir_prazo','reduzir_prestacao']:
            a=cronograma(12000,0,12,sistema=s,extras={3:3000},estrategia=e)
            assert resumo(a)['juros']==0
