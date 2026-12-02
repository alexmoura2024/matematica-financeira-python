import json
import math
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
import pytest
from codigo.renda_fixa import (taxa_diaria_252, taxa_periodo_du,
    fator_di_anual, fator_di_percentuais_diarios, preco_zero_cupom,
    taxa_nominal_ipca_mais, taxa_real_exata, valor_liquido_aliquota_exemplo)
from codigo.dados_renda_fixa import consultar, SERIES

@pytest.mark.parametrize('i',[0,.04,.12,.14,.45])
def test_equivalencia_taxa_diaria(i):
    assert (1+taxa_diaria_252(i))**252-1==pytest.approx(i,abs=1e-11)

@pytest.mark.parametrize('n',[0,1,21,63,126,252,504])
def test_consistencia_du(n):
    assert 1+taxa_periodo_du(.12,n)==pytest.approx((1.12)**(n/252))

def test_105_di():
    assert fator_di_anual([.12]*21,1.05)==pytest.approx(1.00996547640828)
    assert fator_di_anual([.12]*252,1.00)==pytest.approx(1.12)
    assert fator_di_anual([.12]*21,1.05)>fator_di_anual([.12]*21,1.)

def test_cdi_diario_percentual():
    assert fator_di_percentuais_diarios([.04,.05,.06])==pytest.approx(1.00150074012)
    assert fator_di_percentuais_diarios([.04,.05,.06],1.10)==pytest.approx(1.00165089556)

def test_preco_marca_mercado():
    assert preco_zero_cupom(1000,.12,504)==pytest.approx(797.193877551)
    assert preco_zero_cupom(1000,.16,252)<preco_zero_cupom(1000,.08,252)
    assert preco_zero_cupom(1000,.12,0)==pytest.approx(1000)

def test_preco_npv_independente():
    from codigo.vpl_investimentos import vpl
    # A 252 DU, desconto anual coincide com um ano da função geral de VPL.
    assert preco_zero_cupom(1000,.12,252)==pytest.approx(vpl(.12,[0,1000]))

@pytest.mark.parametrize('pi',[0,.02,.04,.05,.15])
def test_fisher(pi):
    ireal=.06
    nominal=taxa_nominal_ipca_mais(pi,ireal)
    assert taxa_real_exata(nominal,pi)==pytest.approx(ireal)

def test_lucro_tributo_exemplo():
    assert valor_liquido_aliquota_exemplo(10000,.13,.15)==pytest.approx(11105)
    assert valor_liquido_aliquota_exemplo(10000,-.04,.15)==pytest.approx(9600)

@pytest.mark.parametrize('fn,args',[
    (taxa_diaria_252,(-1,)),
    (taxa_periodo_du,(.12,-3)),
    (fator_di_anual,([.12],-1)),
    (fator_di_percentuais_diarios,([float('nan')],1)),
    (preco_zero_cupom,(0,.12,252)),
    (preco_zero_cupom,(1000,-1,252)),
    (valor_liquido_aliquota_exemplo,(1000,.10,1.1)),
])
def test_validacoes(fn,args):
    with pytest.raises(ValueError):fn(*args)

def test_sgs_meta_unidades():
    assert SERIES['selic_meta_aa']['codigo']==432
    assert SERIES['selic_efetiva_dia']['unidade']=='percentual ao dia'
    assert SERIES['di_cdi_dia']['codigo']==12
    assert SERIES['ipca_mensal']['unidade']=='percentual ao mês'

def test_cache_requer_arquivo(tmp_path):
    with pytest.raises(FileNotFoundError):consultar('di_cdi_dia','01/01/2026','05/01/2026',cache_dir=tmp_path)

def test_cache_mock_sem_rede(tmp_path):
    ficticio=pd.DataFrame({'data':pd.to_datetime(['2026-01-02']), 'taxa_pct':[.04]})
    with patch('codigo.dados_renda_fixa.serie_sgs',return_value=ficticio) as mock:
        d1=consultar('di_cdi_dia','01/01/2026','05/01/2026',modo_online=True,cache_dir=tmp_path)
        d2=consultar('di_cdi_dia','01/01/2026','05/01/2026',modo_online=False,cache_dir=tmp_path)
        mock.assert_called_once()
    assert d1['taxa_pct'].iloc[0]==pytest.approx(.04)
    assert d2['taxa_pct'].iloc[0]==pytest.approx(.04)
    assert list(tmp_path.glob('*.json'))

def test_falha_periodo_invertido():
    with pytest.raises(ValueError):consultar('di_cdi_dia','06/01/2026','05/01/2026')
