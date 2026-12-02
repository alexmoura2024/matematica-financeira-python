"""Verificações independentes dos estudos integradores da versão V1.3."""
import math
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'codigo'))
import projetos_integradores as pi

DADOS = Path(__file__).resolve().parents[1] / 'dados' / 'macro_hipotetico.csv'


def test_credito_liquido():
    x=pi.comparar_credito(120000,.015,12,2400)
    assert x['PRICE']['recebido_liquido']==117600


def test_credito_juros_price():
    x=pi.comparar_credito(120000,.015,12,2400)
    assert x['PRICE']['resumo']['juros']==pytest.approx(12019.18978497,abs=.01)


def test_credito_juros_sac():
    x=pi.comparar_credito(120000,.015,12,2400)
    assert x['SAC']['resumo']['juros']==pytest.approx(11700)


def test_credito_taxa_implicita_price():
    x=pi.comparar_credito(120000,.015,12,2400)
    assert x['PRICE']['taxa_implicita_mensal']==pytest.approx(.01825823425,rel=1e-7)


def test_credito_taxa_anual():
    x=pi.comparar_credito(120000,.015,12,2400)
    r=x['PRICE']; assert r['taxa_implicita_anual']==pytest.approx((1+r['taxa_implicita_mensal'])**12-1)


def test_credito_tarifa_zero_taxa_contratual():
    x=pi.comparar_credito(120000,.015,12,0)
    assert x['PRICE']['taxa_implicita_mensal']==pytest.approx(.015,abs=1e-9)
    assert x['SAC']['taxa_implicita_mensal']==pytest.approx(.015,abs=1e-9)


@pytest.mark.parametrize('principal,tarifa', [(120000,120000),(120000,-1),(0,0),(-2,0)])
def test_credito_tarifas_invalidas(principal,tarifa):
    with pytest.raises(ValueError): pi.comparar_credito(principal,.015,12,tarifa)


def test_projeto_fluxos():
    a=pi.avaliar_projeto(150000,20000,[55000,65000,80000],25000,.12)
    assert a['fluxos']==(-170000,55000,65000,125000)


def test_projeto_vpl():
    assert pi.avaliar_projeto(150000,20000,[55000,65000,80000],25000,.12)['vpl']==pytest.approx(19897.27587,abs=.01)


def test_projeto_sensibilidade_tma():
    a=pi.avaliar_projeto(150000,20000,[55000,65000,80000],25000,.12)
    assert a['vpl_tma_mais_2pp']==pytest.approx(12632.44291,abs=.01)
    assert a['vpl_tma_mais_2pp'] < a['vpl']


def test_projeto_sensibilidade_fluxos():
    a=pi.avaliar_projeto(150000,20000,[55000,65000,80000],25000,.12)
    assert a['vpl_fluxos_menos_10pct']==pytest.approx(4110.55940,abs=.01)
    assert a['vpl_fluxos_menos_10pct'] < a['vpl']


def test_inflacao_composta():
    assert pi.inflacao_acumulada([.4,.5,-.1,.3])==pytest.approx(.01103501294,abs=1e-12)


def test_inflacao_um_mes():
    assert pi.inflacao_acumulada([.5])==pytest.approx(.005)


def test_inflacao_vazia():
    with pytest.raises(ValueError): pi.inflacao_acumulada([])


def test_inflacao_menos_100():
    with pytest.raises(ValueError): pi.inflacao_acumulada([-100])


def test_retorno_real():
    assert pi.retorno_real(.02,.01103501294)==pytest.approx(.00886713808,rel=1e-9)


def test_retorno_real_mesmo_fator():
    assert pi.retorno_real(.05,.05)==pytest.approx(0)


def test_preco_bond():
    assert pi.preco_zero_cupom(1000,.12,2)==pytest.approx(797.19387755,abs=.0001)


def test_preco_bond_cai():
    assert pi.preco_zero_cupom(1000,.13,2)<pi.preco_zero_cupom(1000,.12,2)


@pytest.mark.parametrize('face,taxa,prazo',[(0,.12,2),(1000,-1,2),(1000,.12,0)])
def test_preco_bond_parametros_invalidos(face,taxa,prazo):
    with pytest.raises(ValueError): pi.preco_zero_cupom(face,taxa,prazo)


def test_fcff_ev():
    x=pi.avaliar_fcff([50,54,58],.105,.035,120,10000)
    assert x['valor_firma_mil_reais']==pytest.approx(768.0607920,abs=.0001)


def test_fcff_valor_acao():
    x=pi.avaliar_fcff([50,54,58],.105,.035,120,10000)
    assert x['valor_por_acao_reais']==pytest.approx(64.806079,abs=.0001)


def test_fcff_terminal():
    x=pi.avaliar_fcff([50,54,58],.105,.035,120,10000)
    assert x['percentual_valor_terminal']==pytest.approx(.8275378629)


def test_fcff_crescimento_invalido():
    with pytest.raises(ValueError): pi.avaliar_fcff([50,54,58],.03,.04,120,10000)


def test_fcff_acoes_zero():
    with pytest.raises(ValueError): pi.avaliar_fcff([50,54,58],.105,.035,120,0)


def test_dataset_identidade():
    d,m=pi.ler_csv_macro_hipotetico(DADOS)
    assert len(d)==12 and 'SINTÉTICA' in m.origem
    assert len(m.arquivo_sha256)==64


def test_dataset_ipca():
    d,_=pi.ler_csv_macro_hipotetico(DADOS)
    out=pi.montar_relatorio_cenario(d)
    assert out['ipca_acumulado']==pytest.approx(.03421071177660395)
    assert out['media_aritmetica_di_anual_pct']==pytest.approx(11.5708333333)
    assert out['numero_meses']==12


def test_dataset_rejeita_dados_repetidos(tmp_path):
    p=tmp_path/'x.csv';p.write_text('mes,ipca_mensal_pct,di_anual_hipotetica_pct\n2025-01,.5,10\n2025-01,.6,11\n')
    with pytest.raises(ValueError): pi.ler_csv_macro_hipotetico(p)


def test_dataset_rejeita_colunas_erradas(tmp_path):
    p=tmp_path/'x.csv';p.write_text('mes,ipca_mensal_pct\n2025-01,.5\n')
    with pytest.raises(ValueError): pi.ler_csv_macro_hipotetico(p)


def test_dataset_rejeita_mes_invalido(tmp_path):
    p=tmp_path/'x.csv';p.write_text('mes,ipca_mensal_pct,di_anual_hipotetica_pct\n2025-13,.5,10\n')
    with pytest.raises(ValueError): pi.ler_csv_macro_hipotetico(p)


def test_dataset_rejeita_percentual_invalido(tmp_path):
    p=tmp_path/'x.csv';p.write_text('mes,ipca_mensal_pct,di_anual_hipotetica_pct\n2025-01,-100,10\n')
    with pytest.raises(ValueError): pi.ler_csv_macro_hipotetico(p)


# R42: entrada malformada não pode ser interpretada como dado válido.
@pytest.mark.parametrize('linha', [',.5,10', '2025-01,.5,10,99', '2025-01,.5', '2025-01,,10'])
def test_r42_csv_invalido(tmp_path, linha):
    p=tmp_path/'x.csv'
    p.write_text('mes,ipca_mensal_pct,di_anual_hipotetica_pct\n'+linha+'\n')
    with pytest.raises(ValueError):
        pi.ler_csv_macro_hipotetico(p)
