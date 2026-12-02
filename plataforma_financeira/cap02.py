"""Capítulo 2 — Simulador de juros simples e compostos integrado ao Capítulo 1.

Taxas DECIMAIS por período (2% = .02), capital positivo e n em períodos
inteiros para evolução da tabela. Não há pagamentos intermediários, tarifas,
tributos, inadimplência, calendário civil nem arredondamento contratual.
Não é um calculador de CET regulatório.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import csv
import math
from typing import Literal

from .cap01 import valor_futuro, _formatar_brl

Regime = Literal['simples', 'composto']


def _numero(x: float, nome: str) -> float:
    if isinstance(x, bool):
        raise ValueError(f'{nome}: valor booleano não é número financeiro.')
    try:
        z = float(x)
    except (ValueError, TypeError) as exc:
        raise ValueError(f'{nome}: informe um número real.') from exc
    if not math.isfinite(z):
        raise ValueError(f'{nome}: informe um número finito.')
    return z


def _entrada(capital: float, taxa: float, periodos: int, regime: Regime) -> tuple[float, float, int]:
    c = _numero(capital, 'capital')
    i = _numero(taxa, 'taxa')
    if c <= 0:
        raise ValueError('Capital inicial deve ser positivo.')
    if i < 0:
        raise ValueError('Esta primeira versão trabalha com taxas não negativas.')
    if isinstance(periodos, bool) or not isinstance(periodos, int) or periodos < 0:
        raise ValueError('A tabela exige períodos inteiros e não negativos.')
    if regime not in ('simples', 'composto'):
        raise ValueError("Regime deve ser 'simples' ou 'composto'.")
    return c, i, periodos


@dataclass(frozen=True)
class LinhaCapitalizacao:
    periodo: int
    saldo_inicial: float
    juros_periodo: float
    saldo_final: float
    juros_acumulados: float


def tabela_capitalizacao(capital: float, taxa: float, periodos: int,
                         regime: Regime) -> list[LinhaCapitalizacao]:
    """Evolução para principal sem aportes ou amortizações intermediários."""
    c, i, n = _entrada(capital, taxa, periodos, regime)
    linhas = [LinhaCapitalizacao(0, c, 0.0, c, 0.0)]
    saldo = c
    for t in range(1, n + 1):
        base = c if regime == 'simples' else saldo
        juros = base * i
        novo_saldo = saldo + juros
        if not math.isfinite(novo_saldo):
            raise ValueError('Saldo excedeu a precisão representável.')
        linhas.append(LinhaCapitalizacao(t, saldo, juros, novo_saldo, novo_saldo - c))
        saldo = novo_saldo
    return linhas


def montante(capital: float, taxa: float, periodos: int, regime: Regime) -> float:
    c, i, n = _entrada(capital, taxa, periodos, regime)
    if regime == 'simples':
        resultado = c * (1 + i * n)
    else:
        # Integração real: reutiliza o motor de VF do Capítulo 1.
        resultado = valor_futuro(c, i, n)
    if not math.isfinite(resultado):
        raise ValueError('Montante fora da faixa numérica.')
    return resultado


def comparar(capital: float, taxa: float, periodos: int) -> dict[str, float]:
    simples = montante(capital, taxa, periodos, 'simples')
    composto = montante(capital, taxa, periodos, 'composto')
    return {'simples': simples, 'composto': composto,
            'diferenca_composto_menos_simples': composto - simples,
            'juros_simples': simples - capital,
            'juros_compostos': composto - capital}


def taxa_implicita(capital: float, montante_final: float, periodos: int,
                   regime: Regime) -> float:
    c = _numero(capital, 'capital')
    m = _numero(montante_final, 'montante')
    if c <= 0 or m < c:
        raise ValueError('Capital positivo e montante >= capital são necessários.')
    _entrada(c, 0.0, periodos, regime)
    if periodos == 0:
        raise ValueError('No instante zero, a taxa não é identificável.')
    if regime == 'simples':
        return (m / c - 1) / periodos
    return math.expm1(math.log(m / c) / periodos)


def taxa_efetiva_anual(taxa_nominal_anual: float, capitalizacoes_ano: int) -> float:
    j = _numero(taxa_nominal_anual, 'taxa nominal anual')
    if j < 0:
        raise ValueError('Esta versão trabalha com taxas nominais não negativas.')
    if isinstance(capitalizacoes_ano, bool) or not isinstance(capitalizacoes_ano, int) or capitalizacoes_ano <= 0:
        raise ValueError('A quantidade anual de capitalizações deve ser inteiro positivo.')
    return math.expm1(capitalizacoes_ano * math.log1p(j / capitalizacoes_ano))


def exportar_tabela_csv(linhas: list[LinhaCapitalizacao], destino: str | Path) -> Path:
    if not linhas:
        raise ValueError('Tabela vazia.')
    saida = Path(destino)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open('w', encoding='utf-8-sig', newline='') as arq:
        w = csv.DictWriter(arq, fieldnames=list(asdict(linhas[0])), delimiter=';')
        w.writeheader()
        w.writerows(asdict(l) for l in linhas)
    return saida


def grafico_comparativo(capital: float, taxa: float, periodos: int,
                       destino: str | Path | None = None):
    """Figura com regimes em eixos iguais; retorna (fig, ax)."""
    import matplotlib.pyplot as plt
    a = tabela_capitalizacao(capital, taxa, periodos, 'simples')
    b = tabela_capitalizacao(capital, taxa, periodos, 'composto')
    fig, ax = plt.subplots(figsize=(8.5, 4.7))
    ax.plot([l.periodo for l in a], [l.saldo_final for l in a], marker='o', label='Juros simples')
    ax.plot([l.periodo for l in b], [l.saldo_final for l in b], marker='s', label='Juros compostos')
    ax.set_xlabel('Períodos (mesma unidade da taxa)')
    ax.set_ylabel('Montante (R$)')
    ax.set_title(f'Capitalização: C={_formatar_brl(capital)}, i={taxa*100:g}% por período')
    from matplotlib.ticker import FuncFormatter
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, p: f'R$ {x:,.0f}'.replace(',', '.')))
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    if destino is not None:
        arquivo = Path(destino)
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(arquivo, dpi=180, bbox_inches='tight')
    return fig, ax


if __name__ == '__main__':
    print(comparar(40000, .02, 5))
    linhas = tabela_capitalizacao(40000, .02, 5, 'composto')
    print(linhas[-1])
