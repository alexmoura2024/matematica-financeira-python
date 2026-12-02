"""Conector opcional e testável para séries oficiais do BCB (SGS).

A utilização de rede é sempre explícita. Para preservar integridade não são
usados valores inventados como se fossem observações da API.
"""
from pathlib import Path
import json
from datetime import datetime, timezone
import pandas as pd
from codigo.dados_bcb import serie_sgs

SERIES = {
    'selic_efetiva_dia': {'codigo': 11, 'unidade':'percentual ao dia'},
    'di_cdi_dia': {'codigo': 12, 'unidade':'percentual ao dia'},
    'selic_meta_aa': {'codigo': 432, 'unidade':'percentual ao ano'},
    'ipca_mensal': {'codigo': 433, 'unidade':'percentual ao mês'},
}


def consultar(nome, inicio, fim, *, modo_online=False, cache_dir=None):
    """Retorna DataFrame, com metadados de fonte e período.

    modo_online=False lê exclusivamente cache pré-existente; não inventa dados.
    """
    if nome not in SERIES:
        raise ValueError(f'Série desconhecida: {nome}')
    datetime.strptime(inicio,'%d/%m/%Y')
    datetime.strptime(fim,'%d/%m/%Y')
    if datetime.strptime(inicio,'%d/%m/%Y') > datetime.strptime(fim,'%d/%m/%Y'):
        raise ValueError('Período invertido.')
    import re
    stem=f"sgs_{SERIES[nome]['codigo']}_{inicio.replace('/','-')}_{fim.replace('/','-')}"
    pasta=Path(cache_dir) if cache_dir else None
    arquivo = pasta/f'{stem}.csv' if pasta else None
    if modo_online:
        dados=serie_sgs(SERIES[nome]['codigo'],inicio,fim)
        if pasta:
            pasta.mkdir(parents=True,exist_ok=True)
            dados.to_csv(arquivo,index=False,date_format='%Y-%m-%d')
            (pasta/f'{stem}.json').write_text(json.dumps({
                'fonte':'Banco Central do Brasil, SGS',
                'codigo':SERIES[nome]['codigo'],
                'unidade':SERIES[nome]['unidade'],
                'inicio':inicio,'fim':fim,
                'coletado_em_utc':datetime.now(timezone.utc).isoformat(),
                'url_base':f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{SERIES[nome]['codigo']}/dados"
            },ensure_ascii=False,indent=2),encoding='utf-8')
    elif arquivo and arquivo.exists():
        dados=pd.read_csv(arquivo,parse_dates=['data'])
    else:
        raise FileNotFoundError('Cache ausente; habilite explicitamente modo_online=True para coletar.')
    return dados.assign(serie=nome,unidade=SERIES[nome]['unidade'])
