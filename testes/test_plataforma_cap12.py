"""Auditoria adversarial do módulo 12 (sem web; taxas e fluxos hipotéticos)."""
import math
from decimal import Decimal, getcontext
from pathlib import Path
import pytest
from codigo import titulos_curva as motor
from plataforma_financeira import cap12
getcontext().prec=58
CF=[70.,70.,1070.];T=[1.,2.,3.]; Y=.11

@pytest.mark.parametrize('taxa',[0,.01,.05,.11,.2,-.25])
def test_preco_yield_confere_motor(taxa):
    x=cap12.auditar_preco(CF,T,ytm=taxa)
    assert x['preco_unitario']==pytest.approx(motor.preco_plano(CF,T,taxa))
    assert sum(z['participacao_vp'] for z in x['fluxos_auditados'])==pytest.approx(1)
    assert x['modo']=='YTM_PLANA'

@pytest.mark.parametrize('taxa',[.03,.08,.12,.15])
def test_spot_plana_ytm(taxa):
    assert cap12.auditar_preco(CF,T,spots=[taxa]*3)['preco_unitario']==pytest.approx(cap12.auditar_preco(CF,T,ytm=taxa)['preco_unitario'])

@pytest.mark.parametrize('face,taxa,anos',[(1000,.12,2),(1000,.14,2),(5000,.1,3),(450,-.05,.5)])
def test_zero_coupon(face,taxa,anos):
    assert cap12.auditar_preco([face],[anos],ytm=taxa)['preco_unitario']==pytest.approx(face/(1+taxa)**anos)

@pytest.mark.parametrize('s1,s2',[(.1,.12),(.03,.07),(.1,.08),(-.03,-.02)])
def test_forward_reconstroi(s1,s2):
    x=cap12.auditar_forward(s1,s2,1,2)
    assert x['residuo']==pytest.approx(0,abs=1e-12)
    assert 1/(1+s2)**2==pytest.approx(1/(1+s1)/(1+x['forward_aa_decimal']))

def test_bootstrap_generico_tres_anos():
    s1,s2,s3=.09,.10,.11
    inst=[{'tempo':1,'preco':1000/(1+s1),'fluxos':[(1,1000)]},
        {'tempo':2,'preco':80/(1+s1)+1080/(1+s2)**2,'fluxos':[(1,80),(2,1080)]},
        {'tempo':3,'preco':70/(1+s1)+70/(1+s2)**2+1070/(1+s3)**3,'fluxos':[(1,70),(2,70),(3,1070)]}]
    x=cap12.bootstrap_instrumentos(inst)
    assert [z['spot_aa_decimal'] for z in x['instrumentos']]==pytest.approx([s1,s2,s3])
    assert all(abs(z['residuo'])<1e-11 for z in x['instrumentos'])

def test_bootstrap_texto():
    x=cap12.bootstrap_instrumentos([{'tempo':1,'preco':1000/1.1,'fluxos':[(1,1000)]},{'tempo':2,'preco':985,'fluxos':[(1,80),(2,1080)]}])
    assert x['instrumentos'][-1]['spot_aa_decimal']==pytest.approx(.08805170016968988)

@pytest.mark.parametrize('rate',[0,.05,.11,.21])
def test_ytm_reconstrucao(rate):
    target=motor.preco_plano(CF,T,rate)
    out=cap12.resolver_ytm(CF,T,target)
    assert out['ytm_aa_decimal']==pytest.approx(rate,abs=1e-9)
    assert out['residuo']==pytest.approx(0,abs=1e-7)

def test_duration_decimal_independente():
    d=Decimal
    base=sum(d(str(v))/(d('1.11')**k) for v,k in zip(CF,[1,2,3]))
    weighted=sum(d(k)*d(str(v))/(d('1.11')**k) for k,v in zip([1,2,3],CF))
    dm=weighted/base/d('1.11')
    x=cap12.auditar_risco(CF,T,.11)
    assert x['duration_modificada_anos']==pytest.approx(float(dm),rel=1e-12)

@pytest.mark.parametrize('bp',[-200,-100,-1,0,1,100,200])
def test_risco_exato_e_aproximacao(bp):
    x=cap12.auditar_risco(CF,T,Y,choque_bp=bp,quantidade=500)
    expect=motor.preco_plano(CF,T,Y+bp/10000)
    assert x['preco_reavaliado']==pytest.approx(expect)
    assert x['dv01_posicao_reais_bp']==pytest.approx(500*x['dv01_unitario_reais_bp'])
    if 0<abs(bp)<=200:
        assert x['erro_quadratico_abs']<x['erro_linear_abs']

def test_key_rate_nao_paralelo():
    x=cap12.choque_spot_por_vertice(CF,T,[.09,.10,.11],vertice=2,choque_bp=200)
    assert x['impacto_monetario_por_unidade']==pytest.approx(70*((1.12)**-2-(1.10)**-2))
    assert x['impacto_monetario_por_unidade']<0

def test_preco_comparacao_spot():
    x=cap12.auditar_preco(CF,T,spots=[.09,.10,.11]); y=cap12.auditar_preco(CF,T,ytm=.11)
    assert x['preco_unitario']>y['preco_unitario']
    assert x['preco_unitario']==pytest.approx(904.4462011476767)

def test_exportar_and_plot(tmp_path):
    data=cap12.tabela_cenarios(CF,T,Y)
    assert len(data)==5
    csv=cap12.exportar_csv(data,tmp_path/'audit.csv');png=cap12.grafico_cenarios(data,tmp_path/'riscos.png')
    assert csv.stat().st_size>500
    assert png.stat().st_size>1000
    assert 'HIPOTETICO' in csv.read_text(encoding='utf-8-sig')

@pytest.mark.parametrize('func,args,kw',[
    (cap12.auditar_preco,([100],[1]),{}),
    (cap12.auditar_preco,([100],[1]),{'ytm':.1,'spots':[.1]}),
    (cap12.auditar_preco,([100],[1]),{'spots':[]}),
    (cap12.auditar_preco,([0],[1]),{'ytm':.1}),
    (cap12.auditar_preco,([-1],[1]),{'ytm':.1}),
    (cap12.auditar_preco,([100,50],[1,1]),{'ytm':.1}),
    (cap12.auditar_preco,([100],[1]),{'ytm':True}),
    (cap12.auditar_preco,([100],[1]),{'ytm':float('nan')}),
    (cap12.auditar_preco,([100],[1]),{'ytm':-1}),
    (cap12.auditar_preco,([100],[1]),{'ytm':.1,'quantidade':0}),
    (cap12.auditar_forward,(.1,.12,2,1),{}),
    (cap12.auditar_forward,(-1,.12,1,2),{}),
    (cap12.resolver_ytm,([100],[1],0),{}),
    (cap12.resolver_ytm,([100],[1],20),{'tol':-1}),
    (cap12.auditar_risco,([100],[1],.1),{'choque_bp':-12000}),
    (cap12.choque_spot_por_vertice,([100],[1],[.1]),{'vertice':2,'choque_bp':100}),
    (cap12.choque_spot_por_vertice,([100],[1],[.1]),{'vertice':1,'choque_bp':-12000}),
])
def test_dominios_invalidos(func,args,kw):
    with pytest.raises(ValueError):func(*args,**kw)

@pytest.mark.parametrize('inst',[
    [],
    [{'tempo':2,'preco':100,'fluxos':[(1,1),(2,100)]}],
    [{'tempo':1,'preco':100,'fluxos':[(1,100)]},{'tempo':1,'preco':100,'fluxos':[(1,100)]}],
    [{'tempo':1,'preco':0,'fluxos':[(1,100)]}],
    [{'tempo':1,'preco':10,'fluxos':[(1,0)]}],
    [{'tempo':1,'preco':10,'fluxos':[(2,20)]}],
])
def test_bootstrap_invalido(inst):
    with pytest.raises(ValueError):cap12.bootstrap_instrumentos(inst)

def test_exercicio_programacao_1220():
    base=cap12.auditar_preco(CF,T,ytm=.11)['preco_unitario']
    bumped=cap12.auditar_preco(CF,T,ytm=.11001)['preco_unitario']
    dmod=cap12.auditar_risco(CF,T,.11)['duration_modificada_anos']
    assert bumped<base
    assert (base-bumped)/(.00001*base)==pytest.approx(dmod,rel=4e-5)
    x=cap12.auditar_risco(CF,T,.11,choque_bp=200)
    assert x['erro_quadratico_abs']<x['erro_linear_abs']
