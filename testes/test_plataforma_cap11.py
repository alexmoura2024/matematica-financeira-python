"""Testes de cenários didáticos, limites de domínio e rastreabilidade SGS."""
import json
from pathlib import Path
import math
from unittest.mock import patch
import pandas as pd
import pytest
from codigo.renda_fixa import preco_zero_cupom, taxa_periodo_du, fator_di_anual, fator_di_percentuais_diarios
from plataforma_financeira.cap11 import (
    prefixado,di,ipca_mais,comparar_126du,exportar_csv,grafico_cenarios,
    importar_cache_sgs_auditado,brl
)

@pytest.mark.parametrize('n',[0,1,21,63,126,252,504])
def test_prefixado_vencimento_reconcilia(n):
    r=prefixado(capital=10000,taxa_aa=.12,prazo_du=n)
    assert r['valor_face']==pytest.approx(10000*(1+taxa_periodo_du(.12,n)))
    assert r['caixa_saida_liquido']==pytest.approx(r['valor_face'])
    assert r['retorno_liquido_periodo']==pytest.approx(taxa_periodo_du(.12,n))

@pytest.mark.parametrize('y',[.06,.08,.12,.16,.35])
def test_preco_venda_mark_to_market(y):
    r=prefixado(capital=10000,taxa_aa=.12,prazo_du=504,
               dias_decorridos=252,taxa_mercado_aa=y)
    assert r['preco_saida_bruto']==pytest.approx(preco_zero_cupom(r['valor_face'],y,252))
    assert r['cenario']=='HIPOTETICO'

def test_preco_inversao_taxa():
    barato=prefixado(capital=10000,taxa_aa=.12,prazo_du=504,dias_decorridos=252,taxa_mercado_aa=.16)
    caro=prefixado(capital=10000,taxa_aa=.12,prazo_du=504,dias_decorridos=252,taxa_mercado_aa=.08)
    assert barato['preco_saida_bruto']<caro['preco_saida_bruto']

def test_imposto_nao_taxa_real():
    r=prefixado(capital=10000,taxa_aa=.13,prazo_du=252,imposto_hipotetico=.15,tarifa=0)
    assert r['caixa_saida_liquido']==pytest.approx(11105)
    assert r['premissas'].startswith('zero cupom')

def test_tarifa_hypo():
    a=prefixado(capital=100,taxa_aa=.12,prazo_du=252,tarifa=2)
    assert a['caixa_saida_liquido']==pytest.approx(110)

@pytest.mark.parametrize('n',[1,2,21,126,252])
def test_di_anual_original(n):
    r=di(capital=10000,taxas=[.12]*n,percentual_di=1.05)
    assert r['fator']==pytest.approx(fator_di_anual([.12]*n,1.05))
    assert r['valor_final_bruto']==pytest.approx(10000*r['fator'])
    assert len(r['trilha'])==n
@pytest.mark.parametrize('seq,p',[
    ([.04,.05,.06],1.0),([.04,.05,.06],1.1),([0.,0.,0.],1.),([-.01,.02],.5)])
def test_di_sgs_unit(seq,p):
    r=di(capital=10000,taxas=seq,percentual_di=p,unidade='sgs12_percentual_diario')
    assert r['fator']==pytest.approx(fator_di_percentuais_diarios(seq,p))
    assert all(x['unidade']=='sgs12_percentual_diario' for x in r['trilha'])

def test_di_sgs_05_percentual_nao_cinco():
    r=di(capital=100,taxas=[.05],unidade='sgs12_percentual_diario')
    assert r['valor_final_bruto']==pytest.approx(100.05)
    assert r['trilha'][0]['incremento_referencia']==pytest.approx(.0005)

def test_di_negative_daily_factor_rejected():
    with pytest.raises(ValueError):di(capital=100,taxas=[-120.],unidade='sgs12_percentual_diario')

def test_di_no_hidden_data():
    with pytest.raises(ValueError):di(capital=100,taxas=[])

def test_di_invalid_unit():
    with pytest.raises(ValueError):di(capital=100,taxas=[.12],unidade='percentual anual')

def test_di_max_gain():
    r=di(capital=10000,taxas=[.12]*21,percentual_di=1.05,imposto_hipotetico=.15,tarifa=2)
    assert r['valor_final_liquido']==pytest.approx(10000+(r['valor_final_bruto']-10000)*.85-2)

@pytest.mark.parametrize('pis,real',[([.04],.06),([.02,.03],.005),([-.01,.04,.01],0.),([0.]*12,.01)])
def test_ipca_mais_composto(pis,real):
    r=ipca_mais(capital=10000,inflacoes_mensais=pis,taxa_real_mensal=real)
    assert r['valor_final_bruto']==pytest.approx(10000*math.prod([(1+x)*(1+real) for x in pis]))
    assert r['retorno_real_liquido_periodo']==pytest.approx((1+real)**len(pis)-1)

def test_ipca_real_6pct_periodo():
    r=ipca_mais(capital=10000,inflacoes_mensais=[.04],taxa_real_mensal=.06)
    assert r['valor_final_bruto']==pytest.approx(11024)

def test_ipca_empty_rejected():
    with pytest.raises(ValueError):ipca_mais(capital=10000,inflacoes_mensais=[],taxa_real_mensal=.01)

def test_ipca_tax_alters_real_return():
    bruto=ipca_mais(capital=10000,inflacoes_mensais=[.04],taxa_real_mensal=.06)
    tax=ipca_mais(capital=10000,inflacoes_mensais=[.04],taxa_real_mensal=.06,imposto_hipotetico=.15)
    assert tax['retorno_real_liquido_periodo']<bruto['retorno_real_liquido_periodo']

@pytest.mark.parametrize('pi',[.02,.05,.10])
def test_comparacao_real_mais_inflacao_menor_retorno(pi):
    r=comparar_126du(inflacoes_periodo=[pi])
    assert len(r)==2
    assert r[0]['retorno_real_periodo']<r[0]['retorno_nominal_periodo']
    assert r[1]['retorno_nominal_periodo']>r[0]['retorno_nominal_periodo']

def test_comparacao_126_reproduz_exercicio():
    r=comparar_126du()
    assert r[0]['retorno_nominal_periodo']==pytest.approx(math.sqrt(1.12)-1)
    assert r[1]['retorno_nominal_periodo']==pytest.approx(.0613024613530655)
    assert all(x['cenario']=='HIPOTETICO' for x in r)

def test_comparacao_nulo_rejeitado():
    with pytest.raises(ValueError):comparar_126du(du_intervalo=0)

def test_exportacao_e_grafico(tmp_path):
    r=comparar_126du()
    path=exportar_csv(r,tmp_path/'dados.csv')
    fig=grafico_cenarios(r,tmp_path/'fig.png')
    assert path.exists() and 'produto;' in path.read_text(encoding='utf-8-sig')
    assert fig.exists() and fig.stat().st_size>2000

def test_csv_colunas_mistas_rejeitadas(tmp_path):
    with pytest.raises(ValueError):exportar_csv([{'a':1},{'b':2}],tmp_path/'x.csv')

def test_csv_sem_dados(tmp_path):
    with pytest.raises(ValueError):exportar_csv([],tmp_path/'x.csv')

def test_brl_brasileiro():
    assert brl(10094.89)=='R$ 10.094,89'
    assert brl(-100.8)=='R$ -100,80'

@pytest.mark.parametrize('kwargs',[
    {'capital':0,'taxa_aa':.12,'prazo_du':21},
    {'capital':True,'taxa_aa':.12,'prazo_du':21},
    {'capital':100,'taxa_aa':-1,'prazo_du':21},
    {'capital':100,'taxa_aa':.12,'prazo_du':21.0},
    {'capital':100,'taxa_aa':.12,'prazo_du':-1},
    {'capital':100,'taxa_aa':.12,'prazo_du':21,'dias_decorridos':22},
    {'capital':100,'taxa_aa':.12,'prazo_du':21,'dias_decorridos':10},
    {'capital':100,'taxa_aa':.12,'prazo_du':21,'imposto_hipotetico':1.5},
    {'capital':100,'taxa_aa':.12,'prazo_du':21,'tarifa':-2},
])
def test_prefixado_rejeita_invalido(kwargs):
    with pytest.raises(ValueError):prefixado(**kwargs)

@pytest.mark.parametrize('kwargs',[
    {'capital':100,'taxas':[float('nan')]},
    {'capital':100,'taxas':[float('inf')]},
    {'capital':100,'taxas':[.12],'percentual_di':-2},
    {'capital':100,'taxas':[-1]},
    {'capital':100,'taxas':[.12],'imposto_hipotetico':1.01},
])
def test_di_invalid(kwargs):
    with pytest.raises(ValueError):di(**kwargs)

def _make_cache(p:Path,corrupt=None):
    stem='sgs_12_02-01-2026_06-01-2026'
    (p/f'{stem}.csv').write_text('data,taxa_pct\n2026-01-02,0.05\n2026-01-05,0.04\n',encoding='utf-8')
    meta={'fonte':'Banco Central do Brasil, SGS','codigo':12,'unidade':'percentual ao dia',
          'inicio':'02/01/2026','fim':'06/01/2026',
          'coletado_em_utc':'2026-01-06T10:00:00+00:00',
          'url_base':'https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados'}
    if corrupt=='codigo':meta['codigo']=11
    if corrupt=='unidade':meta['unidade']='% anual'
    if corrupt=='sem_coleta':meta['coletado_em_utc']=''
    (p/f'{stem}.json').write_text(json.dumps(meta),encoding='utf-8')
    return meta

def test_cache_real_rastreavel_somente_offline(tmp_path):
    meta=_make_cache(tmp_path)
    with patch('codigo.dados_renda_fixa.serie_sgs') as online:
        r,m=importar_cache_sgs_auditado('di_cdi_dia','02/01/2026','06/01/2026',tmp_path)
        online.assert_not_called()
    assert len(r)==2 and m['codigo']==12 and r['taxa_pct'].iloc[0]==pytest.approx(.05)

@pytest.mark.parametrize('corrupt',['codigo','unidade','sem_coleta'])
def test_cache_metadados_errados_rejeitados(tmp_path,corrupt):
    _make_cache(tmp_path,corrupt)
    with pytest.raises(ValueError):importar_cache_sgs_auditado('di_cdi_dia','02/01/2026','06/01/2026',tmp_path)

def test_cache_sem_metadados_nao_e_oficial(tmp_path):
    with pytest.raises(FileNotFoundError):importar_cache_sgs_auditado('di_cdi_dia','02/01/2026','06/01/2026',tmp_path)

def test_cache_data_duplicada_rejeita(tmp_path):
    _make_cache(tmp_path)
    stem='sgs_12_02-01-2026_06-01-2026'
    (tmp_path/f'{stem}.csv').write_text('data,taxa_pct\n2026-01-02,0.05\n2026-01-02,0.04\n')
    with pytest.raises(ValueError):importar_cache_sgs_auditado('di_cdi_dia','02/01/2026','06/01/2026',tmp_path)

def test_cache_data_fora_periodo(tmp_path):
    _make_cache(tmp_path)
    stem='sgs_12_02-01-2026_06-01-2026'
    (tmp_path/f'{stem}.csv').write_text('data,taxa_pct\n2026-01-10,0.05\n')
    with pytest.raises(ValueError):importar_cache_sgs_auditado('di_cdi_dia','02/01/2026','06/01/2026',tmp_path)
