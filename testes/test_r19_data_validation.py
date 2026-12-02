"""R19: regressão adversarial da proveniência e dos meses (dados fictícios)."""
import csv
import json
from pathlib import Path
import pytest
from plataforma_financeira.cap11 import importar_cache_sgs_auditado
from plataforma_financeira.cap16 import auditar_csv_sintetico


def _cache(tmp_path: Path, **overrides):
    stem = 'sgs_12_02-01-2026_06-01-2026'
    (tmp_path / f'{stem}.csv').write_text(
        'data,taxa_pct\n2026-01-02,0.05\n2026-01-05,0.04\n', encoding='utf-8')
    meta = {'fonte':'Banco Central do Brasil, SGS', 'codigo':12,
            'unidade':'percentual ao dia', 'inicio':'02/01/2026',
            'fim':'06/01/2026', 'coletado_em_utc':'2026-01-06T10:00:00+00:00',
            'url_base':'https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados'}
    meta.update(overrides)
    (tmp_path / f'{stem}.json').write_text(json.dumps(meta),encoding='utf-8')
    return lambda: importar_cache_sgs_auditado('di_cdi_dia','02/01/2026','06/01/2026',tmp_path)


@pytest.mark.parametrize('wrong_url', [
 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados',
 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados/extra',
 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?alias=11',
 'http://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados',
])
def test_sgs_url_exata(tmp_path,wrong_url):
    with pytest.raises(ValueError,match='Metadados SGS'):
        _cache(tmp_path,url_base=wrong_url)()


@pytest.mark.parametrize('timestamp', [
 'abc', '', '2026-01-06T10:00:00', '2026-01-06',
 '2026-01-06T10:00:00-03:00', '2026-14-77T01:00:00Z',
])
def test_sgs_timestamp_utc_exigido(tmp_path,timestamp):
    with pytest.raises(ValueError,match='Metadados SGS'):
        _cache(tmp_path,coletado_em_utc=timestamp)()


@pytest.mark.parametrize('classification', ['PREVISAO','SINTETICO','PROJECAO','SIMULADO'])
def test_sgs_nao_confunde_natureza(tmp_path,classification):
    with pytest.raises(ValueError,match='Metadados SGS'):
        _cache(tmp_path,natureza=classification)()


@pytest.mark.parametrize('stamp', ['2026-01-06T10:00:00Z','2026-01-06T10:00:00+00:00'])
def test_sgs_utc_valido(tmp_path,stamp):
    data,meta=_cache(tmp_path,coletado_em_utc=stamp,natureza='OBSERVADO')()
    assert len(data)==2 and meta['natureza']=='OBSERVADO'


def test_sgs_legado_sem_natureza_nao_e_autenticado(tmp_path):
    _,meta=_cache(tmp_path)()
    assert 'natureza' not in meta  # aceito por compatibilidade, SEM prova de autenticidade


@pytest.mark.parametrize('month', ['2025-1','2025-00','2025-13','2025-01 ','2025-001','25-01'])
def test_mes_exige_formato_aaaa_mm(tmp_path,month):
    f=tmp_path/'entrada.csv'
    with f.open('w',newline='',encoding='utf-8') as fp:
        out=csv.writer(fp)
        out.writerow(['mes','ipca_mensal_pct','di_anual_hipotetica_pct'])
        out.writerow([month,0.4,10])
    with pytest.raises(ValueError,match='AAAA-MM'):
        auditar_csv_sintetico(f)


def test_mes_valido_mantido(tmp_path):
    f=tmp_path/'entrada.csv'
    f.write_text('mes,ipca_mensal_pct,di_anual_hipotetica_pct\n2025-01,0.4,10\n2025-02,0.5,11\n')
    r=auditar_csv_sintetico(f)
    assert r['qtd_meses']==2 and r['periodo_fim']=='2025-02'
