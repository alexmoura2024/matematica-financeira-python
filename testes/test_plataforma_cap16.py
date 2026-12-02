"""Testes da auditoria integradora. Casos hipotéticos e checagens adversariais."""
from __future__ import annotations
import csv
import hashlib
import math
from pathlib import Path
import pytest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plataforma_financeira.cap16 import (
    auditar_credito, auditar_investimento, auditar_renda_fixa,
    auditar_empresa, auditar_csv_sintetico, relatorio_integrado,
    exportar_dossie_json, exportar_resumo_csv)

BASE=Path(__file__).resolve().parents[1]/'dados'/'macro_hipotetico.csv'


def test_credito_base():
    r=auditar_credito();assert r['cenarios']['PRICE']['recebido_liquido']==117600
    assert r['cenarios']['PRICE']['juros_totais']==pytest.approx(12019.18978497,abs=.0001)
    assert r['cenarios']['SAC']['juros_totais']==pytest.approx(11700)
    assert r['diferenca_juros_price_menos_sac']==pytest.approx(319.18978497)

@pytest.mark.parametrize('sistema',('PRICE','SAC'))
def test_credito_custo(sistema):
    p=auditar_credito()['cenarios'][sistema]
    assert p['vp_parcelas_ao_custo']==pytest.approx(p['recebido_liquido'],abs=1e-4)
    assert p['custo_implicito_mensal']>.015
    assert p['custo_implicito_anual']==pytest.approx((1+p['custo_implicito_mensal'])**12-1)

@pytest.mark.parametrize('p,i,n,t',[(0,.015,12,0),(-1,.015,12,0),(120000,.015,12,120000),
 (120000,.015,12,-1),(120000,.015,0,0),(120000,.015,601,0),(120000,float('nan'),12,0),
 (120000,.015,True,0),(120000,.015,12,float('inf'))])
def test_credito_invalidos(p,i,n,t):
    with pytest.raises(ValueError): auditar_credito(p,i,n,t)


def test_investimento_base():
    r=auditar_investimento()
    assert r['fluxos_incrementais']==[-170000,55000,65000,125000]
    assert r['vpl']==pytest.approx(19897.2758746356,abs=.0001)
    assert r['vpl_tma_alternativa']==pytest.approx(12632.4429109092,abs=.0001)
    assert r['vpl_choque_operacional']==pytest.approx(4110.55940233236,abs=.0001)


def test_investimento_giro_parcial():
    r=auditar_investimento(recuperacao_giro=10000)
    assert r['fluxos_incrementais'][-1]==115000
    assert r['vpl']<auditar_investimento()['vpl']

@pytest.mark.parametrize('kwargs',[
 {'investimento':-1},{'giro':-1},{'residual':-1},{'tma':-1},
 {'choque_fluxos':1.1},{'choque_fluxos':-.1},{'tma_alternativa':-1},
 {'recuperacao_giro':30000},{'operacionais':[]},{'operacionais':[float('nan')]},
 {'operacionais':'abc'}])
def test_investimento_invalidos(kwargs):
    with pytest.raises(ValueError): auditar_investimento(**kwargs)


def test_inflacao_real_precos():
    a=auditar_renda_fixa()
    assert a['inflacao_periodo']==pytest.approx(.01103501294)
    assert a['retorno_real_periodo']==pytest.approx(.00886713807658)
    assert a['precos']==pytest.approx([797.19387755,783.14668338],abs=.0001)
    assert a['variacao_preco']<0

@pytest.mark.parametrize('kwargs',[{'inflacao_mensal_pct':[]},{'inflacao_mensal_pct':[-100]},
 {'inflacao_mensal_pct':[float('nan')]},{'taxas_spot':[]},{'taxas_spot':[-1,.15]},
 {'retorno_nominal_periodo':-1},{'prazo_anos':0},{'valor_face':0}])
def test_renda_invalidos(kwargs):
    with pytest.raises(ValueError): auditar_renda_fixa(**kwargs)


def test_empresa():
    r=auditar_empresa()
    assert r['valor_firma_mil_reais']==pytest.approx(768.060792016)
    assert r['valor_por_acao_reais']==pytest.approx(64.8060792016)
    assert r['percentual_valor_terminal']==pytest.approx(.827537862907)
    assert r['valor_presente_fluxos_mil']+r['valor_presente_terminal_mil']==pytest.approx(r['valor_firma_mil_reais'])

@pytest.mark.parametrize('kwargs',[{'wacc':.02,'g':.03},{'acoes':0},
 {'wacc':float('inf')},{'fluxos_mil_reais':[10,float('nan'),11]}])
def test_empresa_invalidos(kwargs):
    with pytest.raises(ValueError): auditar_empresa(**kwargs)


def test_csv_sintetico():
    a=auditar_csv_sintetico(BASE)
    assert a['qtd_meses']==12 and a['periodo_inicio']=='2025-01'
    assert a['ipca_acumulado']==pytest.approx(.0342107117766)
    assert a['hash_sha256']==hashlib.sha256(BASE.read_bytes()).hexdigest()
    assert 'SINTÉTICA' in a['origem']

@pytest.mark.parametrize('change',[
  lambda r: r[0].__setitem__(0,'2025-02'),
  lambda r: r[4].__setitem__(0,'2025-06'),
  lambda r: r[3].__setitem__(1,'abc'),
  lambda r: r[2].__setitem__(2,'NaN'),
  lambda r: r[2].__setitem__(1,'-100')])
def test_csv_invalidos(tmp_path,change):
    rs=list(csv.reader(BASE.read_text().splitlines()));header,*linhas=rs
    change(linhas)
    p=tmp_path/'macro.csv';p.write_text('\n'.join(','.join(x) for x in [header,*linhas]))
    with pytest.raises(ValueError): auditar_csv_sintetico(p)


def test_csv_ausencia_mes(tmp_path):
    rs=BASE.read_text().splitlines()
    p=tmp_path/'faltam.csv';p.write_text('\n'.join(rs[:7]+rs[8:]))
    with pytest.raises(ValueError,match='contígua'): auditar_csv_sintetico(p)


def test_relatorio_e_exportacao(tmp_path):
    a=relatorio_integrado(BASE)
    assert len(a['projetos'])==5
    assert a['controle']['dados_sinteticos_rotulados'] is True
    assert 'HIPOTET' in a['natureza']
    p=exportar_dossie_json(a,tmp_path/'a.json')
    q=exportar_resumo_csv(a,tmp_path/'a.csv')
    assert p.exists() and q.exists()
    assert len(q.read_text(encoding='utf-8-sig').splitlines())==8
    assert 'HIPOTETICO' in q.read_text(encoding='utf-8-sig')
    assert len(p.read_text())>1000

@pytest.mark.parametrize('f', [exportar_dossie_json,exportar_resumo_csv])
def test_export_invalid(f,tmp_path):
    with pytest.raises(ValueError): f({},tmp_path/'no')


def test_cli_integrado(tmp_path):
    from plataforma_financeira.cli16 import main
    saida=tmp_path/'integrado'
    assert main(['--csv',str(BASE),'--saida',str(saida)])==0
    assert (saida/'auditoria.json').is_file()
    assert (saida/'indicadores.csv').is_file()


def test_cli_csv_ausente(tmp_path):
    from plataforma_financeira.cli16 import main
    with pytest.raises(FileNotFoundError):
        main(['--csv',str(tmp_path/'inexistente.csv'),'--saida',str(tmp_path/'out')])


def test_empresa_sem_fluxo():
    with pytest.raises(ValueError,match='não pode ser vazio'):
        auditar_empresa(fluxos_mil_reais=[])


def test_r42_exporta_periodo_real_e_natureza(tmp_path):
    import csv
    p=tmp_path/'entrada.csv'
    p.write_text('mes,ipca_mensal_pct,di_anual_hipotetica_pct\n2025-01,.5,10\n2025-02,.6,11\n')
    d=relatorio_integrado(p)
    q=exportar_resumo_csv(d,tmp_path/'resumo.csv')
    with q.open(encoding='utf-8-sig') as fp:
        linha=list(csv.DictReader(fp,delimiter=';'))[-1]
    assert linha['unidade']=='fração em 2 mês(es)'
    assert linha['natureza']=='SINTETICA'
