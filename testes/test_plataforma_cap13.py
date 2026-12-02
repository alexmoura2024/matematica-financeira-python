"""Auditoria adversarial do Cap.13: operações e unidades hipotéticas."""
from decimal import Decimal, getcontext
import math
import csv
import pytest
from codigo import avaliacao_empresas as motor
from plataforma_financeira import cap13
getcontext().prec=60
D=Decimal

@pytest.mark.parametrize('ke,g,d1',[(.12,.04,5),(.15,.04,5),(.13,.05,4.2),(.2,0,10),(.1,-.03,8),(.05,.02,0)])
def test_gordon_reconciliacao(ke,g,d1):
    got=cap13.auditar_gordon(d1,ke,g)
    assert got['preco_estimado']==pytest.approx(motor.gordon(d1,ke,g))
    assert got['preco_estimado']==pytest.approx(d1/(ke-g))
    assert got['dpreco_dg']==pytest.approx(-got['dpreco_dke'])

@pytest.mark.parametrize('d1,ke,g',[(5,.08,.09),(5,.08,.08),(5,.12,-1),(5,-.5,-.4),(-1,.12,.04),
   (float('nan'),.12,.04),(5,float('inf'),.04),(True,.12,.04),(5,True,.04),(5,.12,True),
   ('inválido',.12,.04)])
def test_gordon_rejeita(d1,ke,g):
    with pytest.raises(ValueError):cap13.auditar_gordon(d1,ke,g)

def test_gordon_preco_hipotetico():
    x=cap13.auditar_gordon(5,.12,.04,preco_mercado=50)
    assert x['preco_estimado']==pytest.approx(62.5)
    assert x['diferenca_valor_preco']==pytest.approx(12.5)
    assert x['decisao_automatica'].startswith('NAO')

@pytest.mark.parametrize('p',[0,-1,float('inf'),True])
def test_preco_mercado_invalido(p):
    with pytest.raises(ValueError):cap13.auditar_gordon(5,.12,.04,preco_mercado=p)

@pytest.mark.parametrize('ke,g',[(.15,.04),(.2,.03),(.12,.05)])
def test_ddm_reconciliacao_decimal(ke,g):
    x=cap13.auditar_duas_fases(4,[.1,.1,.1],ke,g)
    d=[D('4')*D('1.1')**t for t in [1,2,3]]
    v=sum(cf/(1+D(str(ke)))**t for t,cf in enumerate(d,1))
    v+=d[-1]*(1+D(str(g)))/(D(str(ke))-D(str(g)))/(1+D(str(ke)))**3
    assert x['preco']==pytest.approx(float(v),rel=1e-13)
    assert abs(x['residuo_reconciliacao'])<1e-10
    assert sum(z['vp_dividendo'] for z in x['etapas'])==pytest.approx(x['vp_dividendos'])

def test_ddm_historico():
    x=cap13.auditar_duas_fases(4,[.1]*3,.15,.04)
    assert x['dividendos']==pytest.approx([4.4,4.84,5.324])
    assert x['preco']==pytest.approx(44.08317580340265)
    assert x['aviso_valor_terminal'] is True

@pytest.mark.parametrize('crescimentos,ke,g', [([], .15,.04),([.1],.05,.08),([-1],.15,.04),([float('nan')],.15,.04)])
def test_ddm_invalido(crescimentos,ke,g):
    with pytest.raises(ValueError):cap13.auditar_duas_fases(4,crescimentos,ke,g)

@pytest.mark.parametrize('delta,esperado',[(-8,63),(0,55),(8,47),(20,35)])
def test_ncg_consume_caixa(delta,esperado):
    x=cap13.auditar_fcff(100,.3,10,25,delta)
    assert x['fcff']==pytest.approx(esperado)
    assert x['residuo']==pytest.approx(0)

def test_fcfe_e_custo_proprio():
    x=cap13.auditar_fcfe(45,10,20,8,5)
    assert x['fcfe']==32 and x['taxa_correspondente']=='Ke'
    assert x['nao_subtrair_divida_novamente']

@pytest.mark.parametrize('e,d,k1,k2,t',[(60,40,.15,.10,.3),(60,40,.15,.10,0),(1,0,.10,.08,0),(0,1,.10,.08,0)])
def test_wacc_motor(e,d,k1,k2,t):
    x=cap13.auditar_wacc(e,d,k1,k2,t)
    assert x['wacc_aa_decimal']==pytest.approx(motor.wacc(e,d,k1,k2,t))
    assert abs(x['residuo'])<1e-12

def test_wacc_livro():
    assert cap13.auditar_wacc(60,40,.15,.10,.3)['wacc_aa_decimal']==pytest.approx(.118)

@pytest.mark.parametrize('equity,divida,ke,kd,aliquota',[(0,0,.1,.1,.2),(-1,10,.1,.1,.2),(10,10,.1,.1,1.1),(10,10,.1,.1,-.1),(10,10,.1,float('nan'),.2)])
def test_wacc_invalido(equity,divida,ke,kd,aliquota):
    with pytest.raises(ValueError):cap13.auditar_wacc(equity,divida,ke,kd,aliquota)

def test_empresa_decimal_e_reconciliacao():
    x=cap13.auditar_empresa([80,90,100],.12,.03,50,200,100)
    z= D('1.12')
    v=sum(D(c)/z**i for i,c in enumerate([80,90,100],1))
    term=D(100)*D('1.03')/D('.09')/z**3
    assert x['valor_firma']==pytest.approx(float(v+term),rel=1e-13)
    assert x['valor_acao']==pytest.approx(float((v+term-D(150))/100),rel=1e-13)
    assert abs(x['residuo_ponte_equity'])<1e-9
    assert abs(x['residuo_valor_firma'])<1e-9
    assert x['aviso_terminal_dominante']

@pytest.mark.parametrize('w,g,esperado',[(.1,.02,10.30),(.1,.04,13.75),(.12,.02,7.90),(.12,.04,9.90),(.14,.02,6.31),(.14,.04,7.59)])
def test_tabela_sensibilidade_historica(w,g,esperado):
    x=cap13.auditar_empresa([80,90,100],w,g,50,200,100)
    assert round(x['valor_acao'],2)==pytest.approx(esperado)

@pytest.mark.parametrize('fs,w,g,c,d,a',[
 ([],.12,.03,50,200,100),([80,0],.12,.03,50,200,100),([80,-1],.12,.03,50,200,100),
 ([80,90,100],.03,.03,50,200,100),([80,90,100],.12,.13,50,200,100),
 ([80,90,100],.12,.03,-1,200,100),([80,90,100],.12,.03,50,-1,100),
 ([80,90,100],.12,.03,50,200,0),([80,90,100],True,.03,50,200,100)])
def test_empresa_rejeita(fs,w,g,c,d,a):
    with pytest.raises(ValueError):cap13.auditar_empresa(fs,w,g,c,d,a)

def test_equity_negativo_sinalizado():
    x=cap13.auditar_empresa([1,1],.2,.02,0,100,10)
    assert x['alerta_equity_negativo'] and x['valor_patrimonio']<0

@pytest.mark.parametrize('ke,g',[(.12,.03),(.15,.05)])
def test_fcfe_nao_dupla_contagem(ke,g):
    x=cap13.auditar_equity_fcfe([10,11,12],ke,g,100)
    assert x['valor_acao_fcfe']==pytest.approx(motor.avaliar_fcfe([10,11,12],ke,g,100))
    assert x['ja_incorpora_divida'] and not x['subtrair_divida_novamente']

def test_matriz_ordenada():
    xs=cap13.matriz_sensibilidade([80,90,100],[.10,.12,.14],[.02,.04],50,200,100)
    assert len(xs)==6
    assert [(x['wacc'],x['g']) for x in xs]==[(w,g) for w in [.10,.12,.14] for g in [.02,.04]]
    assert all(x['observacao']=='HIPOTETICO' for x in xs)

@pytest.mark.parametrize('moeda,base,periodo',[('USD','nominal','ano'),('BRL','real','ano'),('BRL','nominal','mes')])
def test_coerencia_incorreta(moeda,base,periodo):
    a=cap13.verificar_coerencia('BRL',moeda,'nominal',base,'ano',periodo)
    assert not a['coerente'] and a['alerta']

def test_coerencia_correta():
    assert cap13.verificar_coerencia('brl','BRL','real','real','ano','ano')['coerente']

@pytest.mark.parametrize('args',[('BRL','BRL','falso','real','ano','ano'),('BRL','','nominal','nominal','ano','ano')])
def test_metadados_invalidos(args):
    with pytest.raises(ValueError):cap13.verificar_coerencia(*args)

def test_exportacao_csv_png(tmp_path):
    linhas=cap13.matriz_sensibilidade([80,90,100],[.10,.12,.14],[.02,.04],50,200,100)
    csv_file=cap13.exportar_csv(linhas,tmp_path/'cenarios.csv')
    with csv_file.open(encoding='utf-8-sig') as f:
        assert len(list(csv.DictReader(f,delimiter=';')))==6
    png=cap13.grafico_sensibilidade(linhas,tmp_path/'cenarios.png')
    assert png.stat().st_size>2000

def test_grafico_grade_incompleta(tmp_path):
    with pytest.raises(ValueError):cap13.grafico_sensibilidade([{'wacc':.1,'g':.02,'valor_acao':5},{'wacc':.12,'g':.03,'valor_acao':6}],tmp_path/'incompleto.png')

def test_csv_vazio_rejeitado(tmp_path):
    with pytest.raises(ValueError):cap13.exportar_csv([],tmp_path/'nada.csv')

def test_brl():
    assert cap13.brl(1028.94699)=='R$ 1.028,95'

@pytest.mark.parametrize('x',[float('nan'),float('inf'),True,'a'])
def test_brl_invalido(x):
    with pytest.raises(ValueError):cap13.brl(x)
