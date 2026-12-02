from datetime import date
from math import exp, isclose, log
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'codigo'))
from taxas_conversoes import (
    taxa_efetiva_equivalente, nominal_anual_para_efetiva, efetiva_para_nominal_anual,
    continua_para_efetiva, efetiva_para_continua, montante_periodo_fracionario,
    taxa_custo_pagamento_unico)
from calendarios_financeiros import (
    dias_corridos, dias_30e_360, fracao_ano, dias_uteis,
    fator_efetivo_anual, juros_simples_base, fator_di)


def test_anual_mensal_ida_volta():
    mes = taxa_efetiva_equivalente(.15,12,1)
    assert isclose(mes,1.15**(1/12)-1)
    assert isclose(taxa_efetiva_equivalente(mes,1,12),.15)


def test_nominal():
    taxa = nominal_anual_para_efetiva(.18,12)
    assert isclose(taxa,1.015**12-1)
    assert isclose(efetiva_para_nominal_anual(taxa,12),.18)


def test_continua():
    assert isclose(continua_para_efetiva(.12),exp(.12)-1)
    assert isclose(efetiva_para_continua(.12),log(1.12))


def test_fracionarios():
    exp_ = montante_periodo_fracionario(20000,.02,5.5,'exponencial')
    lin_ = montante_periodo_fracionario(20000,.02,5.5,'linear')
    assert isclose(exp_,20000*1.02**5.5)
    assert isclose(lin_,20000*1.02**5*(1+.02*.5))
    assert lin_ > exp_
    assert isclose(montante_periodo_fracionario(20000,.02,5.0,'linear'),20000*1.02**5)


def test_tarifa_credito():
    assert isclose(taxa_custo_pagamento_unico(50000,900,56000),56000/49100-1)
    assert taxa_custo_pagamento_unico(50000,1500,56000)>taxa_custo_pagamento_unico(50000,900,56000)


def test_daycounts():
    d0,d1=date(2026,1,31),date(2026,3,31)
    assert dias_corridos(d0,d1)==59
    assert dias_30e_360(d0,d1)==60
    assert isclose(fracao_ano(d0,d1,'ACT/360'),59/360)
    assert isclose(fracao_ano(d0,d1,'ACT/365F'),59/365)
    assert isclose(fracao_ano(d0,d1,'30E/360'),60/360)
    assert isclose(juros_simples_base(100000,.14,d0,d1,'30E/360'),100000*(1+.14*60/360))


def test_du_feriado_explicito():
    inicio, fim=date(2026,1,5),date(2026,1,13) # segunda a terça
    assert dias_uteis(inicio,fim,feriados=[])==6
    assert dias_uteis(inicio,fim,feriados=[date(2026,1,7)])==5
    with pytest.raises(ValueError):
        dias_uteis(inicio,fim,feriados=None)


def test_fatores():
    assert isclose(fator_efetivo_anual(.12,63/252),1.12**(63/252))
    assert isclose(fator_di([.11]*63,1.0),1.11**(63/252),rel_tol=1e-12)
    assert fator_di([.11]*63,1.1)>fator_di([.11]*63,1.0)
    assert isclose(fator_di([]),1)


def test_erros_contrato():
    with pytest.raises(ValueError): taxa_efetiva_equivalente(-1,12,1)
    with pytest.raises(ValueError): nominal_anual_para_efetiva(.12,0)
    with pytest.raises(ValueError): montante_periodo_fracionario(100,.02,5,'invalido')
    with pytest.raises(ValueError): fracao_ano(date(2026,1,1),date(2025,12,31),'ACT/360')
    with pytest.raises(ValueError): fator_di([.1,-1.1])
