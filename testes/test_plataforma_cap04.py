"""Testes independentes do Capítulo 4: exemplos, casos de borda, integração."""
from datetime import date, timedelta
from math import prod
import csv
import pytest
from plataforma_financeira.cap01 import valor_futuro
from plataforma_financeira.cap03 import equivalente
from plataforma_financeira.cap04 import (
    dias_corridos,dias_30e_360,fracao_ano,datas_uteis,dias_uteis,
    montante_calendario,montante_252,fator_di,acumular_serie_di,exportar_csv,grafico_convencoes)

a=date(2026,1,31); b=date(2026,3,31)
@pytest.mark.parametrize('conv,frac',[('ACT/360',59/360),('ACT/365F',59/365),('30E/360',60/360)])
def test_fracoes_exemplo(conv,frac):
    assert fracao_ano(a,b,conv)==pytest.approx(frac)

def test_exemplo_4_1():
    assert dias_corridos(a,b)==59 and dias_30e_360(a,b)==60
    assert montante_calendario(100000,.14,a,b,'ACT/360','simples')==pytest.approx(102294.4444444)
    assert montante_calendario(100000,.14,a,b,'ACT/365F','simples')==pytest.approx(102263.0136986)
    assert montante_calendario(100000,.14,a,b,'30E/360','simples')==pytest.approx(102333.3333333)

def test_exemplos_4_2_e_4_3():
    inicio=date(2026,1,1);fim=inicio+timedelta(days=180)
    assert montante_calendario(80000,.12,inicio,fim,'ACT/365F')==pytest.approx(84598.349203)
    assert valor_futuro(50000,.12,63/252)==pytest.approx(51436.867236)
    assert equivalente(.12,252,63)==pytest.approx(1.12**.25-1)

def test_exemplos_4_4_e_4_5():
    assert fator_di([.11,.111,.112])==pytest.approx(1.0012538835579)
    assert (fator_di([.11,.111,.112])-1)*100000==pytest.approx(125.38835579)
    assert fator_di([.11]*63,1.1)-1==pytest.approx(.0291141771861)
    assert fator_di([.11]*63)==pytest.approx(1.11**.25,rel=1e-13)

def test_dias_uteis_feriados():
    s=date(2026,1,5);t=date(2026,1,13)
    assert dias_uteis(s,t,feriados=[])==6
    assert dias_uteis(s,t,feriados=[date(2026,1,7)])==5
    assert dias_uteis(s,t,feriados=[date(2026,1,7),date(2026,1,7)])==5

def test_252_necessita_feriados():
    with pytest.raises(ValueError):montante_252(50000,.12,date(2026,1,5),date(2026,1,13),feriados=None)
    assert montante_252(50000,.12,date(2026,1,5),date(2026,1,13),feriados=[])==pytest.approx(valor_futuro(50000,.12,6/252))

@pytest.mark.parametrize('s,t,expected',[(date(2024,2,29),date(2024,3,1),2),
                                      (date(2024,2,28),date(2024,3,1),3),
                                      (date(2026,1,31),date(2026,2,28),28),
                                      (date(2026,2,28),date(2026,3,31),32)])
def test_30e_360_fevereiro(s,t,expected):
    assert dias_30e_360(s,t)==expected

def test_bissexto_act365f():
    s=date(2024,2,28); t=date(2024,3,1)
    assert dias_corridos(s,t)==2
    assert fracao_ano(s,t,'ACT/365F')==pytest.approx(2/365)

def test_sem_datas_e_taxas_invalidas():
    with pytest.raises(ValueError): dias_corridos(b,a)
    with pytest.raises(ValueError): fracao_ano(a,b,'30/360')
    with pytest.raises(TypeError): dias_uteis(a,b,feriados=['2026-02-01'])
    with pytest.raises(ValueError): montante_calendario(0,.1,a,b,'ACT/360')
    with pytest.raises(ValueError): montante_calendario(1000,-1,a,b,'ACT/360')
    with pytest.raises(ValueError): montante_calendario(1000,-99,a,b,'ACT/360','simples')
    with pytest.raises(ValueError): montante_calendario(1000,.1,a,b,'ACT/360','invalido')
    with pytest.raises(ValueError): fator_di([float('nan')])
    with pytest.raises(ValueError): fator_di([-.99],200)
    with pytest.raises(ValueError): fator_di([.11],-1)

def test_di_serie_integridade():
    s=date(2026,1,5);t=date(2026,1,9)
    datas=datas_uteis(s,t,feriados=[date(2026,1,7)])
    assert [d.isoformat() for d in datas]==['2026-01-05','2026-01-06','2026-01-08']
    rr=list(zip(datas,[.11,.111,.112]))
    linhas=acumular_serie_di(rr,s,t,feriados=[date(2026,1,7)],percentual_di=1.1,capital=100000)
    assert len(linhas)==3 and linhas[-1]['saldo']==pytest.approx(100000*fator_di([.11,.111,.112],1.1))
    with pytest.raises(ValueError): acumular_serie_di(rr[:-1],s,t,feriados=[date(2026,1,7)])
    with pytest.raises(ValueError): acumular_serie_di(rr+[rr[-1]],s,t,feriados=[date(2026,1,7)])
    with pytest.raises(ValueError): acumular_serie_di(rr[::-1],s,t,feriados=[date(2026,1,7)])
    with pytest.raises(ValueError): acumular_serie_di(rr,s,t,feriados=[])
    with pytest.raises(ValueError): acumular_serie_di(rr,s,t,feriados=None)
    with pytest.raises(ValueError): acumular_serie_di(rr,s,t,feriados=[date(2026,1,7)],capital=0)

def test_exportacao_e_grafico(tmp_path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    s=date(2026,1,5);t=date(2026,1,9)
    rr=[(d,.11) for d in datas_uteis(s,t,feriados=[])]
    tabela=acumular_serie_di(rr,s,t,feriados=[])
    arquivo=exportar_csv(tabela,tmp_path/'di.csv')
    with arquivo.open(encoding='utf-8-sig',newline='') as f:
        dados=list(csv.DictReader(f,delimiter=';'))
    assert len(dados)==4 and 'saldo' in dados[0]
    fig,ax=grafico_convencoes(100000,.14,a,b,destino=tmp_path/'convencoes.png')
    assert len(ax.patches)==3 and (tmp_path/'convencoes.png').stat().st_size>1000
    plt.close(fig)

def test_interface_publica():
    from plataforma_financeira import dias_uteis_financeiros, montante_calendario as m
    assert dias_uteis_financeiros(date(2026,1,5),date(2026,1,7),feriados=[])==2
    assert m(1000,.12,a,b,'ACT/365F')==pytest.approx(valor_futuro(1000,.12,59/365))
