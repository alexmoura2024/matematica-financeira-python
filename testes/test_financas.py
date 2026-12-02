import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'codigo'))
from financas_basicas import (
    montante_simples, montante_composto, valor_presente, taxa_equivalente, vpl)
from dados_bcb import inflacao_acumulada

def test_montante_simples():
    assert math.isclose(montante_simples(40000, .02, 5), 44000)

def test_montante_composto():
    assert math.isclose(montante_composto(40000, .02, 5), 40000*1.02**5)

def test_valor_presente():
    assert math.isclose(valor_presente(11500, .12, 1), 11500/1.12)

def test_taxa_equivalente():
    assert math.isclose(taxa_equivalente(.01, 12), 1.01**12-1)

def test_vpl():
    assert math.isclose(vpl(.10, [-50000, 20000, 20000, 20000]),
                        -50000 + sum(20000/1.1**i for i in (1,2,3)))

def test_ipca_composto():
    assert math.isclose(inflacao_acumulada([1.0, 2.0]), 1.01*1.02-1)

def test_identidade_composta():
    c,i,n,m = 12000, .015, 8, 5
    lhs=montante_composto(c,i,n+m)
    rhs=montante_composto(montante_composto(c,i,n),i,m)
    assert math.isclose(lhs,rhs)
