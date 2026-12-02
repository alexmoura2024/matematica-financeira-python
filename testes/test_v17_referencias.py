"""Referências INDEPENDENTES para a revisão V1.7 (não importam funções do livro).

São cenários determinísticos escolhidos para confrontar os critérios dos 57 itens
pendentes da V1.6. Testes não substituem execução de projetos abertos.
"""
from datetime import date
import math
import csv
from pathlib import Path
import tempfile
import pytest


def vp(vf, i, n):
    if i <= -1 or n < 0: raise ValueError('domínio')
    return vf/(1+i)**n


def equiv(i, from_days, to_days):
    if i<=-1 or min(from_days,to_days)<=0: raise ValueError('domínio')
    return math.expm1(math.log1p(i)*to_days/from_days)


def di_percentual(taxas, p=1):
    if p < 0: raise ValueError('fator negativo')
    z=1.0
    for ia in taxas:
        if ia <= -1: raise ValueError('taxa inválida')
        z*=1+p*math.expm1(math.log1p(ia)/252)
    return z


def vpl(k, fluxos):
    if k<=-1: raise ValueError('taxa inválida')
    return sum(cf/(1+k)**t for t,cf in enumerate(fluxos))


def validar_csv_mensal(registros):
    from datetime import datetime
    datas=[]
    for r in registros:
        if not {'mes','taxa_decimal','unidade'} <= set(r): raise ValueError('campos')
        dt=datetime.strptime(r['mes'],'%Y-%m')
        t=float(r['taxa_decimal'])
        if not math.isfinite(t) or t<=-1: raise ValueError('taxa inválida')
        if r['unidade'] != 'decimal_ao_mes': raise ValueError('unidade')
        datas.append(dt)
    if datas!=sorted(set(datas)): raise ValueError('data duplicada ou fora de ordem')
    return True


def test_1_7_vp_sensibilidade():
    xs=[vp(1000,i,3) for i in (0.01,0.05,0.1)]
    assert xs[0]>xs[1]>xs[2]
    with pytest.raises(ValueError): vp(1000,-1,3)


def test_2_8_capital_explicito_e_quatro_cenarios():
    C=1000
    for i in (0.01,0.02):
        simples=[C*(1+i*n) for n in range(37)]
        compostos=[C*(1+i)**n for n in range(37)]
        assert simples[0]==compostos[0]==C
        assert compostos[36]>simples[36]


def test_2_9_invariantes_compostos():
    M=lambda c,i,n: c*(1+i)**n
    assert M(4320,0,9)==4320
    assert M(4320,.018,0)==4320
    assert math.isclose(M(4300,.011,3+5),M(M(4300,.011,3),.011,5),rel_tol=1e-13)


def test_3_6_identidade_periodos():
    i=.14
    im=(1+i)**(1/12)-1
    assert math.isclose((1+i)**2,(1+im)**24,rel_tol=1e-13)


def test_3_10_taxas_ida_volta_e_dominio():
    ia=equiv(.13,365,30)
    assert math.isclose(equiv(ia,30,365),.13,rel_tol=1e-12)
    for args in [(-1,365,30),(.1,0,30),(.1,365,0)]:
        with pytest.raises(ValueError): equiv(*args)


def test_4_9_feriados_sem_dupla_contagem():
    import numpy as np
    a=np.busday_count('2026-01-01','2026-01-12')
    b=np.busday_count('2026-01-01','2026-01-12',holidays=['2026-01-01'])
    assert a-b==1


def test_4_10_100_e_105_percent_di():
    dias=[.11,.12,.09]
    expected=math.prod((1+i)**(1/252) for i in dias)
    assert math.isclose(di_percentual(dias,1),expected,rel_tol=1e-14)
    assert di_percentual(dias,1.05)>expected


def test_5_12_descontos_simples_admissibilidade():
    N=5000;i=.024;n=12
    quatro=[N/(1+i*n),N*(1-i*n),N/(1+i)**n,N*(1-i)**n]
    assert all(x>0 for x in quatro)
    assert n*i < 1
    assert 42*i >=1


def test_6_12_deflacionamento_independente_base():
    y=[100,120,145]; p=[100,110,125]
    yreal=[yy*p[0]/pp for yy,pp in zip(y,p)]
    yesc=[yy*(3*p[0])/(3*pp) for yy,pp in zip(y,p)]
    assert yreal==yesc


def test_8_17_invariantes_sac():
    L=120000.;i=.01;n=12;saldo=L;pagamentos=[];juros=[];amort=[]
    for _ in range(n):
        J=i*saldo; A=L/n; P=J+A; saldo-=A
        assert math.isclose(P,J+A)
        juros.append(J); amort.append(A); pagamentos.append(P)
    assert math.isclose(saldo,0,abs_tol=1e-8)
    assert math.isclose(sum(amort),L,abs_tol=1e-8)
    assert math.isclose(sum(pagamentos),L+sum(juros),abs_tol=1e-8)


def test_9_16_vpl_taxa_zero_e_primeiro_fluxo_positivo():
    assert vpl(0,[400,-100,50])==350
    assert math.isclose(vpl(.1,[-100,60,72]),-100+60/1.1+72/1.1**2)


def test_9_17_tabela_vpl_5_periodos():
    cf=[-195000,50000,55000,60000,65000,105000]
    valores=[f/(1.12)**t for t,f in enumerate(cf)]
    assert math.isclose(sum(valores),37083.83,abs_tol=.005)


def test_10_1_definicao_irr_convencional():
    assert math.isclose(vpl(.2,[-100,120]),0,abs_tol=1e-12)


def test_10_19_duas_irr():
    cf=[-100,230,-132]
    assert math.isclose(vpl(.1,cf),0,abs_tol=1e-12)
    assert math.isclose(vpl(.2,cf),0,abs_tol=1e-12)
    assert vpl(.15,cf)>0


def test_10_20_nao_mudanca_sinal_nao_prova_inexistencia():
    cf=[-100,230,-132]
    assert vpl(0,cf)<0 and vpl(.3,cf)<0
    assert math.isclose(vpl(.1,cf),0,abs_tol=1e-12)


def test_13_5_gordon_divergencia():
    ke=.08;g=.09; d1=5
    partial=[sum(d1*(1+g)**(t-1)/(1+ke)**t for t in range(1,n+1)) for n in (10,50,100)]
    assert partial[0]<partial[1]<partial[2]
    assert d1/(ke-g)<0  # valor formal negativo NÃO representa valor de mercado


def test_15_14_variancia_choque_persistente():
    d=[1/1.1**t for t in (1,2,3)]
    sig=1200
    independent=sig**2*sum(x*x for x in d)
    persistent=sig**2*sum(d)**2
    assert persistent>independent


def test_15_20_erro_padrao_teorico_montecarlo():
    sigma=21792.91
    se=[sigma/math.sqrt(n) for n in (500,5000,50000)]
    assert math.isclose(se[0]/se[1],math.sqrt(10),rel_tol=1e-12)
    assert se[0]>se[1]>se[2]


def test_16_19_csv_dados_e_unidades():
    ok=[{'mes':'2026-01','taxa_decimal':'0.01','unidade':'decimal_ao_mes'},
        {'mes':'2026-02','taxa_decimal':'0.02','unidade':'decimal_ao_mes'}]
    assert validar_csv_mensal(ok)
    for bad in [ok+[ok[0]],list(reversed(ok)),[dict(ok[0],taxa_decimal='-1.01')],[dict(ok[0],unidade='percentual_ao_ano')]]:
        with pytest.raises(ValueError): validar_csv_mensal(bad)


def test_16_20_rubrica_total():
    assert sum([25,25,20,20,10])==100


def test_11_19_schema_metadados_sgs():
    catalog={432:('% a.a.','diaria'),11:('% a.d.','diaria'),12:('% a.d.','diaria'),433:('% a.m.','mensal')}
    assert catalog[432][0]!=catalog[11][0]
    assert catalog[12][0]=='% a.d.'
    assert catalog[433][1]=='mensal'
