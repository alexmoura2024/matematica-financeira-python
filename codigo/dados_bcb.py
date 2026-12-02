"""Acesso opcional e reprodutivel ao SGS do Banco Central.

Requer internet; nao invoca a API ao importar o modulo.
A serie 433 e IPCA (variacao mensal em %).
A serie 11 e Selic diaria (% ao dia), NAO anual.
Nunca misture frequencias ou unidades sem converter explicitamente.
"""
from datetime import datetime
import pandas as pd
import requests


def serie_sgs(codigo: int, inicio: str, fim: str) -> pd.DataFrame:
    """inicio e fim em dd/mm/aaaa; consultas delimitadas <= 10 anos."""
    data_i = datetime.strptime(inicio, '%d/%m/%Y')
    data_f = datetime.strptime(fim, '%d/%m/%Y')
    if not data_i <= data_f:
        raise ValueError('Data inicial posterior a data final.')
    if (data_f - data_i).days > 3652:
        raise ValueError('Consulte janelas de no maximo 10 anos.')
    url = f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados'
    resp = requests.get(url, params={
        'formato': 'json', 'dataInicial': inicio, 'dataFinal': fim
    }, timeout=20)
    resp.raise_for_status()
    df = pd.DataFrame(resp.json())
    if df.empty:
        return pd.DataFrame(columns=['data', 'taxa_pct'])
    df['data'] = pd.to_datetime(df['data'], format='%d/%m/%Y')
    df['taxa_pct'] = pd.to_numeric(df['valor'], errors='raise')
    return df[['data', 'taxa_pct']].sort_values('data').reset_index(drop=True)


def inflacao_acumulada(taxas_pct) -> float:
    """Converte percentuais mensais em fator acumulado, em decimal."""
    fator = 1.0
    for taxa in taxas_pct:
        fator *= 1 + taxa / 100.0
    return fator - 1


if __name__ == '__main__':
    exemplo = [0.5, 0.6, -0.2]  # dados sinteticos, NAO IPCA observado
    print('Inflacao acumulada sintetica:', inflacao_acumulada(exemplo))
    # Execucao real: descomente em ambiente com rede.
    # print(serie_sgs(433, '01/01/2025', '31/12/2025'))
