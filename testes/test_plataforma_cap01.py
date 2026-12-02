import math
import pytest
from plataforma_financeira.cap01 import (FluxoCaixa, valor_futuro, valor_presente,
    taxa_implicita, prazo_implicito, valor_presente_liquido, exportar_fluxos_csv, desenhar_fluxo)

@pytest.mark.parametrize('i,n',[(0.0,0),(.12,1),(.015,8),(.005,360),(-.05,2.5)])
def test_identidades_inversas(i,n):
    vp = 10000.0
    vf = valor_futuro(vp,i,n)
    assert valor_presente(vf,i,n) == pytest.approx(vp,rel=1e-12)
    if n>0:
        assert taxa_implicita(vp,vf,n) == pytest.approx(i,abs=1e-12)
    if i!=0:
        assert prazo_implicito(vp,vf,i) == pytest.approx(n,abs=1e-11)

def test_numeros_livro():
    assert valor_presente(11500, .12, 1) == pytest.approx(10267.857142857)
    assert valor_futuro(8000,.2,1) == pytest.approx(9600)
    assert taxa_implicita(8000,9600,1) == pytest.approx(.2)
    assert prazo_implicito(8000,9600,.2) == pytest.approx(1)
    assert valor_presente_liquido([FluxoCaixa(0,-8000),FluxoCaixa(1,9600)],.12) == pytest.approx(571.4285714)

def test_multiplos_fluxos_mesma_data():
    f=[FluxoCaixa(0,-500),FluxoCaixa(1,200),FluxoCaixa(1,300),FluxoCaixa(2,400)]
    assert valor_presente_liquido(f,0)==pytest.approx(400)

def test_sinais_e_arquivo(tmp_path):
    eventos=[FluxoCaixa(0,-15000,'compra'),FluxoCaixa(2,17000,'venda')]
    csv=exportar_fluxos_csv(eventos,tmp_path/'fluxo.csv')
    assert '15000' in csv.read_text(encoding='utf-8-sig')
    fig,ax=desenhar_fluxo(eventos,tmp_path/'fluxo.png')
    assert (tmp_path/'fluxo.png').is_file()
    assert len(ax.get_xticks())==2
    assert '+ R$ 17.000,00' in [t.get_text() for t in ax.texts]
    assert '- R$ 15.000,00' in [t.get_text() for t in ax.texts]
    import matplotlib.pyplot as plt
    plt.close(fig)

@pytest.mark.parametrize('fn,args',[
 (valor_futuro,(100,-1,1)),(valor_futuro,(100,.01,-1)),
 (valor_presente,(0,.01,1)),(taxa_implicita,(100,200,0)),
 (prazo_implicito,(100,100,0)),(prazo_implicito,(100,200,-.1)),
 (valor_presente,(float('nan'),.1,1)),(taxa_implicita,(-100,200,1)),
 (valor_presente_liquido,([], .1)),
])
def test_dominios_invalidos(fn,args):
    with pytest.raises(ValueError): fn(*args)

def test_negocios_com_taxa_zero():
    assert taxa_implicita(5000,5000,12)==pytest.approx(0)
    assert prazo_implicito(5000,5000,.1)==pytest.approx(0)
    assert valor_presente_liquido([FluxoCaixa(0,-100),FluxoCaixa(3,110)],0)==pytest.approx(10)


def test_despesa_adicional_no_periodo_um():
    f=[FluxoCaixa(0,-8000), FluxoCaixa(1,9600), FluxoCaixa(1,-200)]
    assert valor_presente_liquido(f,.12)==pytest.approx(392.857142857,abs=1e-8)
