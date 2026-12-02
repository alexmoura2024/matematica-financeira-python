"""Capítulo 16 — estudos integradores de Matemática Financeira.

Exemplos com dados estritamente hipotéticos; resultados não constituem proposta de
crédito, CET regulatório, precificação executável nem recomendação de investimento.
Taxas sempre em DECIMAL na frequência expressa em cada função.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from io import BytesIO
from math import isfinite, prod
from pathlib import Path
import re
from typing import Sequence

import pandas as pd

from amortizacao import cronograma, resumo, taxa_implicita_periodica
from vpl_investimentos import fluxos_projeto, vpl


def _positivo_finito(x: float, nome: str) -> float:
    x = float(x)
    if not isfinite(x) or x <= 0:
        raise ValueError(f"{nome} deve ser positivo e finito")
    return x


def comparar_credito(principal: float, taxa_mensal: float, meses: int,
                     tarifa_inicial: float = 0) -> dict:
    """Compara pagamentos postecipados, custo implícito, sem afirmar CET oficial.

    A tarifa é DESCONTADA DO VALOR LÍQUIDO em t=0 e não capitalizada no saldo.
    Os desembolsos são espaçados em períodos mensais iguais, sem seguro nem tributos.
    """
    p = _positivo_finito(principal, "principal")
    tarifa = float(tarifa_inicial)
    if not isfinite(tarifa) or tarifa < 0 or tarifa >= p:
        raise ValueError("Tarifa deve pertencer ao intervalo [0, principal)")
    liquido = p - tarifa
    saidas = {}
    for sistema in ("PRICE", "SAC"):
        tabela = cronograma(p, taxa_mensal, meses, sistema=sistema)
        custo_mes = taxa_implicita_periodica(liquido, [linha['desembolso'] for linha in tabela])
        saidas[sistema] = {
            'tabela': tabela, 'resumo': resumo(tabela),
            'recebido_liquido': liquido, 'taxa_implicita_mensal': custo_mes,
            'taxa_implicita_anual': (1 + custo_mes) ** 12 - 1,
        }
    return saidas


def avaliar_projeto(investimento: float, capital_giro: float,
                    caixas_anuais: Sequence[float], residual: float,
                    tma_anual: float) -> dict:
    """Construção do FCL simplificado com reintegração total do capital de giro no fim."""
    fluxos = fluxos_projeto(investimento, caixas_anuais, capital_giro,
                            residual, recuperacao_giro=capital_giro)
    base = vpl(tma_anual, fluxos)
    return {'fluxos': fluxos, 'vpl': base,
            'vpl_tma_mais_2pp': vpl(tma_anual + .02, fluxos),
            'vpl_fluxos_menos_10pct': vpl(tma_anual,
                [fluxos[0], *[f * .9 for f in fluxos[1:-1]],
                 (fluxos[-1] - residual - capital_giro) * .9 + residual + capital_giro])}


def inflacao_acumulada(taxas_mensais_pct: Sequence[float]) -> float:
    """Percentuais mensais (ex.: 0.4 = 0,4%) para variação acumulada decimal."""
    taxas = list(taxas_mensais_pct)
    if not taxas:
        raise ValueError("Informe pelo menos uma taxa")
    if any(not isfinite(float(t)) or float(t) <= -100 for t in taxas):
        raise ValueError("Percentual mensal inválido: requer valor > -100")
    return prod(1 + float(t) / 100 for t in taxas) - 1


def retorno_real(retorno_nominal_periodo: float, inflacao_periodo: float) -> float:
    r, p = float(retorno_nominal_periodo), float(inflacao_periodo)
    if not isfinite(r) or not isfinite(p) or r <= -1 or p <= -1:
        raise ValueError("Fatores de retorno e inflação devem ser positivos")
    return (1 + r) / (1 + p) - 1


def preco_zero_cupom(valor_face: float, taxa_spot_anual: float, anos: float) -> float:
    f, r, t = float(valor_face), float(taxa_spot_anual), float(anos)
    if not all(map(isfinite, [f, r, t])) or f <= 0 or r <= -1 or t <= 0:
        raise ValueError("Valor de face positivo, spot > -100% e maturidade positiva")
    return f / (1 + r) ** t


def avaliar_fcff(fcff_anos: Sequence[float], wacc: float, g: float,
                 divida_liquida: float, quantidade_acoes: float) -> dict:
    """FCFF em MILHARES de R$; dívida líquida também em milhares.

    Quantidade de ações em unidades. Valor por ação sai em reais.
    FCFF do ano n+1 é extrapolado a partir do fluxo do ano n.
    """
    f = [float(x) for x in fcff_anos]
    w, g, dl = float(wacc), float(g), float(divida_liquida)
    a = _positivo_finito(quantidade_acoes, "número de ações")
    if not f or not all(map(isfinite, f)) or not all(map(isfinite, [w, g, dl])):
        raise ValueError("Fluxos e parâmetros devem ser finitos e não vazios")
    if w <= g or g <= -1:
        raise ValueError("Modelo estável exige WACC > g > -100%")
    tv = f[-1] * (1 + g) / (w - g)
    vp_fluxos = sum(cf / (1 + w) ** t for t, cf in enumerate(f, 1))
    vp_terminal = tv / (1 + w) ** len(f)
    ve = vp_fluxos + vp_terminal
    patrimonio = ve - dl
    return {'valor_firma_mil_reais': ve, 'valor_patrimonio_mil_reais': patrimonio,
            'valor_por_acao_reais': patrimonio * 1000 / a,
            'percentual_valor_terminal': vp_terminal / ve if ve else float('nan')}


@dataclass(frozen=True)
class MetadadosFonte:
    origem: str
    nome: str
    periodicidade: str
    unidade: str
    data_consulta: str
    url: str
    arquivo_sha256: str


def ler_csv_macro_hipotetico(caminho: str | Path) -> tuple[pd.DataFrame, MetadadosFonte]:
    """Lê CSV sintético com formato fixo e cria trilha de auditoria local."""
    p = Path(caminho)
    raw = p.read_bytes()
    import csv
    from io import StringIO
    try:
        rows = list(csv.reader(StringIO(raw.decode('utf-8-sig')), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("CSV inválido") from exc
    if not rows or any(len(row) != 3 for row in rows):
        raise ValueError("CSV deve conter exatamente três campos por linha")
    df = pd.read_csv(BytesIO(raw), dtype={'mes': str}, index_col=False)
    colunas = ['mes','ipca_mensal_pct','di_anual_hipotetica_pct']
    if list(df.columns) != colunas or df.empty:
        raise ValueError("CSV deve conter mes, ipca_mensal_pct, di_anual_hipotetica_pct")
    # R19-DATA-004: o parser de datas é permissivo e aceita '2025-1'.
    # A validação de formato precede a conversão para datetime.
    if not df['mes'].map(lambda x: isinstance(x, str) and bool(re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', x))).all():
        raise ValueError("Mês deve usar AAAA-MM")
    try:
        dt = pd.to_datetime(df['mes'] + '-01', format='%Y-%m-%d', errors='raise')
    except (ValueError, TypeError) as exc:
        raise ValueError("Mês deve usar AAAA-MM") from exc
    if dt.duplicated().any() or not dt.is_monotonic_increasing:
        raise ValueError("Meses precisam ser únicos e crescentes")
    for col in colunas[1:]:
        df[col] = pd.to_numeric(df[col], errors='raise')
        if not df[col].map(isfinite).all():
            raise ValueError("Taxas inválidas ou não finitas")
    if (df['ipca_mensal_pct'] <= -100).any() or (df['di_anual_hipotetica_pct'] <= -100).any():
        raise ValueError("Percentuais exigem valores maiores que -100")
    meta = MetadadosFonte(
        origem='SINTÉTICA - não é dado oficial', nome='Cenários didáticos de IPCA e DI',
        periodicidade='mensal', unidade='taxas em % (DI anual hipotética por mês)',
        data_consulta='não se aplica (dados gerados para ensino)', url='não se aplica',
        arquivo_sha256=sha256(raw).hexdigest())
    return df, meta


def montar_relatorio_cenario(df: pd.DataFrame) -> dict:
    """Composição IPCA; média DI é descritiva, NÃO taxa realizada acumulada."""
    if df.empty or not {'ipca_mensal_pct','di_anual_hipotetica_pct'}.issubset(df.columns):
        raise ValueError("Dados incompletos")
    return {'ipca_acumulado': inflacao_acumulada(df['ipca_mensal_pct'].tolist()),
            'media_aritmetica_di_anual_pct': float(df['di_anual_hipotetica_pct'].mean()),
            'numero_meses': len(df)}
