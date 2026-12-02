"""Testes adversariais do módulo TIR/TIRM, inclusive zeros duplos e raiz fora de [0,1]."""
import csv
from datetime import date,timedelta
from decimal import Decimal, getcontext
import math
from pathlib import Path
import pytest

from plataforma_financeira.cap10 import (
    auditar_tir,bissecao_verificada,comparar_projetos_tir,auditar_tirm,
    auditar_tir_datas,curva_vpl,exportar_csv,grafico_tir
)

getcontext().prec=60


def decimal_vpl(f,k):
    taxa=Decimal(str(k))
    return sum(Decimal(str(v))/(1+taxa)**t for t,v in enumerate(f))

@pytest.mark.parametrize('fs,r',[
 ([-120000,50000,55000,60000],.17187073771127825),
 ([-100000,45000,45000,45000],.1664874172648223),
 ([-100,0,81],-.1),
 ([-100,1000],9),
 ([1000,-1100],.1),
 ([-100,140],.4),
 ([-1000,1250],.25),
 ([-100,0,170],math.sqrt(1.7)-1),
])
def test_raizes_unicas(fs,r):
    z=auditar_tir(fs,.1)
    assert z['quantidade']==1
    raiz=z['raizes'][0]
    assert raiz['taxa']==pytest.approx(r,rel=2e-9,abs=1e-8)
    assert raiz['residuo_relativo']<1e-10
    assert abs(decimal_vpl(fs,raiz['taxa']))<Decimal('0.00001')

@pytest.mark.parametrize('tma',[0,.01,.05,.1,.15,.18,.2,.25,.5])
def test_reconciliacao_decimal_tma(tma):
    fs=[-120000,50000,55000,60000]
    z=auditar_tir(fs,tma)
    assert z['vpl_tma']==pytest.approx(float(decimal_vpl(fs,tma)),abs=1e-6)

@pytest.mark.parametrize('fs,esperado',[
 ([-100,230,-132],[.1,.2]),
])
def test_numeros_multiplicidade(fs,esperado):
    z=auditar_tir(fs)
    assert z['quantidade']==2
    assert [x['taxa'] for x in z['raizes']]==pytest.approx(esperado,abs=1e-9)

@pytest.mark.parametrize('fs',[[-100,100,-100],[-100,0,0],[-100,-200], [100,200]])
def test_sem_raiz(fs):
    z=auditar_tir(fs)
    assert z['estado']=='sem_raiz_candidata'
    assert z['raizes']==[]

def test_nulo_nao_e_sem_raizes():
    z=auditar_tir([0,0,0],.1)
    assert z['estado']=='nao_identificavel'
    assert z['vpl_tma']==0

def test_raiz_tangente_sem_troca_de_sinal():
    z=auditar_tir([-100,200,-100],.1)
    assert z['quantidade']==1
    assert z['raizes'][0]['taxa']==pytest.approx(0,abs=1e-8)
    assert z['raizes'][0]['possivel_raiz_multipla']
    with pytest.raises(ValueError):
        bissecao_verificada([-100,200,-100],-.2,.2)

def test_bissecao_e_residuo():
    z=bissecao_verificada([-120000,50000,55000,60000],.17,.18)
    assert z['taxa']==pytest.approx(.17187073771127825,abs=1e-10)
    assert abs(z['residuo'])<.00001
    assert z['vpl_extremos'][0]>0>z['vpl_extremos'][1]

@pytest.mark.parametrize('a,b',[(-1,.1),(-2,.1),(.18,.17),(.0,.1)])
def test_bissecao_invalida_ou_sem_troca(a,b):
    with pytest.raises(ValueError):bissecao_verificada([-120000,50000,55000,60000],a,b)

def test_ausencia_troca_em_extremos_nao_prova_inexistencia():
    fs=[-100,230,-132]
    assert auditar_tir(fs)['quantidade']==2
    with pytest.raises(ValueError):bissecao_verificada(fs,0,.3)

def test_projetos_menor_tir_maior_vpl():
    z=comparar_projetos_tir([-100,140],[-1000,1250],.1)
    assert z['preferencia']=='B'
    assert z['vpl_incremental']==pytest.approx(109.0909090909)
    assert z['tir_a'][0]['taxa']==pytest.approx(.4)
    assert z['tir_b'][0]['taxa']==pytest.approx(.25)

def test_crossover_incremental_calendarios():
    z=comparar_projetos_tir([-100,140,0],[-100,0,170],.1)
    assert z['preferencia']=='B'
    assert z['tir_incremental'][0]['taxa']==pytest.approx(170/140-1)

@pytest.mark.parametrize('f,j',[ (.1,.08),(.0,.0),(.12,.15),(.06,.04),(-.2,.10)])
def test_tirm_fidelidade(f,j):
    fs=[-100000,45000,50000,55000]
    z=auditar_tirm(fs,f,j)
    vp=-sum(Decimal(str(v))/(1+Decimal(str(f)))**t for t,v in enumerate(fs) if v<0)
    vf=sum(Decimal(str(v))*(1+Decimal(str(j)))**(len(fs)-1-t) for t,v in enumerate(fs) if v>0)
    taxa=float((vf/vp)**(Decimal(1)/Decimal(len(fs)-1))-1)
    assert z['tirm']==pytest.approx(taxa,abs=1e-11)


def test_tirm_nao_convencional():
    z=auditar_tirm([-100,230,-132],.08,.12)
    assert z['tirm']==pytest.approx(.09928723836512932)

@pytest.mark.parametrize('fs',[ [100,200],[-100,-200],[0,0],[-100,0]])
def test_tirm_exige_sinais(fs):
    with pytest.raises(ValueError):auditar_tirm(fs,.1,.1)

@pytest.mark.parametrize('f,j', [(-1,.1),(.1,-1),(float('nan'),.1),(.1,float('inf'))])
def test_tirm_taxas_invalidas(f,j):
    with pytest.raises(ValueError):auditar_tirm([-100,40,80],f,j)

@pytest.mark.parametrize('dias,esperado',[(365,.1),(180,1.1**(365/180)-1), (730,math.sqrt(1.1)-1)])
def test_xirr_act365f(dias,esperado):
    ds=[date(2025,1,1),date(2025,1,1)+timedelta(days=dias)]
    z=auditar_tir_datas([-1000,1100],ds)
    assert z['taxa_anual']==pytest.approx(esperado,abs=1e-11)
    assert z['dias']==dias
    assert abs(z['residuo'])<1e-6

@pytest.mark.parametrize('datas',[[],[date(2025,1,1),date(2025,1,1)],
   [date(2025,2,1),date(2025,1,1)],[date(2025,1,1),'2026-01-01']])
def test_xirr_datas_invalidas(datas):
    with pytest.raises(ValueError):auditar_tir_datas([-1000,1100],datas)

@pytest.mark.parametrize('k',[-1,-1.1,float('inf'),float('nan'),True,'nao-numero'])
def test_tmas_invalidas(k):
    with pytest.raises(ValueError):auditar_tir([-100,120],k)

@pytest.mark.parametrize('fs',[[],[-100],[True,120],[-100,'x'],[-100,float('nan')],[-100,float('inf')]])
def test_fluxos_invalidos(fs):
    with pytest.raises(ValueError):auditar_tir(fs)


def test_curva_sinal_e_csv(tmp_path):
    fs=[-100,230,-132]
    z=curva_vpl(fs,[0,.10,.15,.20,.30])
    assert z[0]['vpl']<0
    assert z[2]['vpl']>0
    assert z[-1]['vpl']<0
    path=exportar_csv(z,tmp_path/'taxas.csv')
    with path.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter=';'))
    assert len(rows)==5
    assert rows[0]['taxa_percentual']=='0.0'


def test_csv_inconsistente(tmp_path):
    with pytest.raises(ValueError):exportar_csv([{'a':1},{'b':2}],tmp_path/'bad.csv')


def test_plot(tmp_path):
    import matplotlib.pyplot as plt
    path=tmp_path/'roots.png'
    fig,ax=grafico_tir([-100,230,-132],0,.30,path)
    plt.close(fig)
    assert path.stat().st_size>1000


def test_extremos_validacoes():
    with pytest.raises(ValueError):grafico_tir([-100,230,-132],.2,.1)
    with pytest.raises(ValueError):curva_vpl([-100,230,-132],[])
