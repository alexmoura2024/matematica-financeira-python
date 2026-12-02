"""Verificações adversariais do módulo de VPL, sobre o núcleo original."""
from decimal import Decimal, getcontext
import csv
import math
import pytest
from plataforma_financeira.cap09 import (auditar_vpl,auditar_taxas_variaveis,comparar_projetos,
    analisar_sensibilidade,cenarios_ponderados,comparar_vae,exportar_csv,grafico_vpl,brl)
getcontext().prec=50
F=(-195000,50000,55000,60000,65000,105000)

def decimal_vpl(fluxos,k):
    i=Decimal(str(k))
    return sum(Decimal(str(v))/(1+i)**t for t,v in enumerate(fluxos))

@pytest.mark.parametrize('taxa',[0,.01,.08,.1,.12,.16,.2,.35,-.25,-.8])
def test_reconciliacao_e_decimal(taxa):
    z=auditar_vpl(F,taxa)
    assert z['verificacoes']['aprovado']
    assert z['vpl']==pytest.approx(float(decimal_vpl(F,taxa)),rel=1e-10,abs=1e-6)
    assert z['linhas'][0]['fator_desconto']==1
    assert z['linhas'][-1]['acumulado_vp']==pytest.approx(z['vpl'])

@pytest.mark.parametrize('f',[[-100,120],[-100,60,72],[150,0,-150],[-100,0,0,80],[0],[-100,300,-220]])
def test_fluxos_irregulares_sinalizacao(f):
    z=auditar_vpl(f,.1)
    assert z['vpl']==pytest.approx(float(decimal_vpl(f,.1)),abs=1e-8)

@pytest.mark.parametrize('taxa',[-1,-1.5,float('inf'),float('nan'),True,'erro'])
def test_taxa_invalida(taxa):
    with pytest.raises(ValueError):auditar_vpl(F,taxa)

@pytest.mark.parametrize('dados',[[],[-100,float('nan')],[1,float('inf')],['texto'],[True,20]])
def test_fluxos_invalidos(dados):
    with pytest.raises(ValueError):auditar_vpl(dados,.1)

def test_valores_basicos():
    assert auditar_vpl([-120000,50000,50000,50000],.10)['vpl']==pytest.approx(4342.59954921)
    assert auditar_vpl(F,.12)['vpl']==pytest.approx(37083.8302237349)

def test_curva_variavel():
    z=auditar_taxas_variaveis([-100,60,72],[.10,.20])
    assert z['vpl']==pytest.approx(9.090909090909)
    assert z['linhas'][2]['fator_desconto']==pytest.approx(1/1.32)

def test_curva_zero():
    assert auditar_taxas_variaveis([-100,50,60],[0,0])['vpl']==10

@pytest.mark.parametrize('taxas,fluxos',[([],[1,2]),([.1],[1,2,3]),([-.99,float('nan')],[1,2,3])])
def test_curva_invalida(taxas,fluxos):
    with pytest.raises(ValueError):auditar_taxas_variaveis(fluxos,taxas)

def test_incremental():
    a=[-100000,45000,45000,45000];b=[-160000,70000,70000,70000]
    z=comparar_projetos(a,b,.1)
    assert z['preferencia_condicional']=='B'
    assert z['vpl_incremental']==pytest.approx(2171.29977460556)

@pytest.mark.parametrize('base,outra',[([],[-1,2]),([-1,2],[-1,2,3])])
def test_projetos_alinhamento(base,outra):
    with pytest.raises(ValueError):comparar_projetos(base,outra,.1)

def test_sensibilidade():
    r=analisar_sensibilidade(F,[.08,.12,.16,.2]);vals=[z['vpl'] for z in r]
    assert vals==sorted(vals,reverse=True)
    assert vals[0]>0>vals[-1]

def test_sensibilidade_taxas_vazias():
    with pytest.raises(ValueError):analisar_sensibilidade(F,[])

def test_cenarios():
    c=[{'nome':'baixo','probabilidade':.25,'fluxos':[-100,80,80]},
       {'nome':'central','probabilidade':.5,'fluxos':[-100,110,110]},
       {'nome':'alto','probabilidade':.25,'fluxos':[-100,140,140]}]
    z=cenarios_ponderados(.12,c)
    assert z['vpl_medio']==pytest.approx(float(decimal_vpl([-100,110,110],.12)))

@pytest.mark.parametrize('c',[[],[{'nome':'a','probabilidade':.4,'fluxos':[1]}],
    [{'nome':'a','probabilidade':1.0,'fluxos':[1,2]},{'nome':'b','probabilidade':0,'fluxos':[1]}]])
def test_cenarios_invalidos(c):
    with pytest.raises(ValueError):cenarios_ponderados(.12,c)

def test_vae():
    x=comparar_vae([-100000,45000,45000,45000],[-160000,70000,70000,70000],.1)
    assert x['vae_b']>x['vae_a']

def test_csv_utf8(tmp_path):
    z=auditar_vpl(F,.12);p=exportar_csv(z['linhas'],tmp_path/'a.csv')
    with p.open(encoding='utf-8-sig') as fh:
        rows=list(csv.DictReader(fh,delimiter=';'))
    assert len(rows)==6 and 'valor_presente' in rows[0]

def test_csv_rejeita_inconsistencia(tmp_path):
    with pytest.raises(ValueError):exportar_csv([{'a':1},{'b':2}],tmp_path/'x.csv')

def test_png(tmp_path):
    import matplotlib.pyplot as plt
    f,a=grafico_vpl(F,.12,tmp_path/'vpl.png');plt.close(f)
    assert (tmp_path/'vpl.png').stat().st_size>2000

def test_moeda_brasileira():
    assert brl(-120000)=='-R$ 120.000,00'
