"""Capítulo 3 — Conversão rigorosa de taxas e comparação temporal.

Durações expressas NA MESMA UNIDADE (p.ex. dias ou meses).
Todas as taxas em formato decimal (0.12 equivale a 12%).
Hipóteses: capitalização composta; taxa constante; períodos homogêneos;
sem impostos, tarifas ou risco, salvo simulação simplificada explícita.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from .cap01 import valor_futuro, _formatar_brl


def _real(x: float, nome: str) -> float:
    if isinstance(x, bool):
        raise ValueError(f'{nome}: booleano não é um valor numérico.')
    try:
        v = float(x)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f'{nome}: informe um número real.') from exc
    if not math.isfinite(v):
        raise ValueError(f'{nome}: informe um número finito.')
    return v


def _duracao(x: float, nome: str) -> float:
    v = _real(x, nome)
    if v <= 0:
        raise ValueError(f'{nome}: a duração precisa ser positiva.')
    return v


def _taxa(x: float, nome: str = 'taxa efetiva') -> float:
    v = _real(x, nome)
    if v <= -1:
        raise ValueError(f'{nome}: o fator 1+i deve ser positivo (i > -100%).')
    return v


def _saida_finita(valor: float, nome: str) -> float:
    if not math.isfinite(valor):
        raise ValueError(f'{nome}: resultado não representável numericamente.')
    return valor


def equivalente(taxa_origem: float, duracao_origem: float, duracao_destino: float) -> float:
    """i_dest = (1+i_orig)^(dur_dest/dur_orig)-1.

    Exemplo: 15% ao ano (12 meses) convertido para taxa por mês (1 mês).
    """
    i = _taxa(taxa_origem)
    origem = _duracao(duracao_origem, 'duração origem')
    destino = _duracao(duracao_destino, 'duração destino')
    try:
        return _saida_finita(math.expm1(math.log1p(i) * (destino / origem)), 'taxa equivalente')
    except OverflowError as exc:
        raise ValueError('Taxa equivalente excede a faixa representável.') from exc


def proporcional(taxa_origem: float, duracao_origem: float, duracao_destino: float) -> float:
    """Proporcionalidade linear; NÃO substitui equivalência composta."""
    i = _real(taxa_origem, 'taxa origem')
    origem = _duracao(duracao_origem, 'duração origem')
    destino = _duracao(duracao_destino, 'duração destino')
    return _saida_finita(i * (destino / origem), 'taxa proporcional')


def nominal_anual_para_efetiva(nominal_anual: float, capitalizacoes_ano: int) -> float:
    """j^(m) anual com m capitalizações periódicas proporcionais ao ano."""
    j = _real(nominal_anual, 'taxa nominal anual')
    if isinstance(capitalizacoes_ano, bool) or not isinstance(capitalizacoes_ano, int) or capitalizacoes_ano <= 0:
        raise ValueError('A frequência de capitalização deve ser inteiro positivo.')
    sub = j / capitalizacoes_ano
    if sub <= -1:
        raise ValueError('Taxa periódica nominal/m deve ser superior a -100%.')
    try:
        return _saida_finita(math.expm1(capitalizacoes_ano * math.log1p(sub)), 'efetiva anual')
    except OverflowError as exc:
        raise ValueError('Taxa anual não representável numericamente.') from exc


def efetiva_para_nominal_anual(efetiva_anual: float, capitalizacoes_ano: int) -> float:
    i = _taxa(efetiva_anual, 'efetiva anual')
    if isinstance(capitalizacoes_ano, bool) or not isinstance(capitalizacoes_ano, int) or capitalizacoes_ano <= 0:
        raise ValueError('A frequência deve ser inteiro positivo.')
    return _saida_finita(capitalizacoes_ano * math.expm1(math.log1p(i)/capitalizacoes_ano), 'nominal anual')


def continua_para_efetiva(forca: float, anos: float = 1.0) -> float:
    """Força anual constante delta; devolve taxa efetiva do horizonte em anos."""
    d = _real(forca, 'força de juros anual')
    t = _duracao(anos, 'horizonte em anos')
    try:
        return _saida_finita(math.expm1(d*t), 'taxa efetiva contínua')
    except OverflowError as exc:
        raise ValueError('Resultado fora da faixa numérica.') from exc


def efetiva_anual_para_continua(efetiva_anual: float) -> float:
    return math.log1p(_taxa(efetiva_anual, 'efetiva anual'))


def prazo_fracionario(capital: float, taxa_periodo: float, prazo: float, criterio: str) -> float:
    """Extensão exponencial ou linear no último período fracionário.

    Não representa juros simples durante o prazo inteiro.
    """
    c = _real(capital, 'capital')
    if c <= 0:
        raise ValueError('Capital deve ser positivo.')
    i = _taxa(taxa_periodo)
    n = _real(prazo, 'prazo')
    if n < 0:
        raise ValueError('Prazo deve ser não negativo.')
    if criterio not in ('exponencial', 'linear_final'):
        raise ValueError('Critério deve ser exponencial ou linear_final.')
    if criterio == 'exponencial':
        return valor_futuro(c, i, n)
    k = math.floor(n)
    alpha = n - k
    return _saida_finita(valor_futuro(c, i, k) * (1+i*alpha), 'montante fracionário')


def custo_pagamento_unico(valor_bruto: float, tarifa_retida: float,
                          pagamento_final: float, prazo_periodos: float = 1.0) -> float:
    """Taxa efetiva por período do caixa simplificado do tomador; NÃO é CET."""
    bruto = _real(valor_bruto, 'crédito bruto')
    tarifa = _real(tarifa_retida, 'tarifa')
    final = _real(pagamento_final, 'pagamento final')
    prazo = _duracao(prazo_periodos, 'prazo')
    if bruto <= 0 or tarifa < 0 or tarifa >= bruto or final <= 0:
        raise ValueError('Exige bruto>0, 0<=tarifa<bruto e pagamento final positivo.')
    return equivalente(final / (bruto - tarifa) - 1, prazo, 1.0)


def comparar_investimentos(capital: float, taxa_a: float, periodo_a: float,
                           taxa_b: float, periodo_b: float, horizonte: float) -> dict[str, float | str]:
    """Compara montantes na mesma data, sem distinguir risco/tributos/liquidez."""
    c = _real(capital, 'capital')
    if c <= 0:
        raise ValueError('Capital deve ser positivo.')
    t = _duracao(horizonte, 'horizonte')
    ia = equivalente(taxa_a, periodo_a, t)
    ib = equivalente(taxa_b, periodo_b, t)
    a = valor_futuro(c, ia, 1)
    b = valor_futuro(c, ib, 1)
    return {'capital': c, 'montante_a': a, 'montante_b': b,
            'diferenca_a_menos_b': a-b, 'taxa_a_horizonte': ia,
            'taxa_b_horizonte': ib,
            'maior_montante': 'A' if a > b else 'B' if b > a else 'empate'}


def exportar_comparacao_csv(comparacao: dict, arquivo: str | Path) -> Path:
    destino = Path(arquivo)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(['grandeza', 'valor'])
        for k, v in comparacao.items():
            writer.writerow([k, v])
    return destino


def grafico_frequencia(nominal_anual: float, destino: str | Path | None = None):
    """Gráfico nominal anual fixa versus capitalizações/ano e limite contínuo."""
    import matplotlib.pyplot as plt
    m = [1, 2, 4, 6, 12, 24, 52, 252, 365, 1000]
    a = [nominal_anual_para_efetiva(nominal_anual, k) for k in m]
    limite = continua_para_efetiva(nominal_anual)
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.plot(m, [100*v for v in a], '-o', label='Taxa efetiva anual')
    ax.axhline(100*limite, linestyle='--', label='Limite de capitalização contínua')
    ax.set_xscale('log')
    ax.set_xticks(m)
    ax.set_xticklabels([str(k) for k in m], rotation=45)
    ax.set_xlabel('Capitalizações por ano (escala logarítmica)')
    ax.set_ylabel('Taxa efetiva anual (%)')
    ax.set_title(f'Taxa nominal anual fixa: {100*nominal_anual:g}%')
    ax.grid(alpha=0.2)
    ax.legend()
    fig.tight_layout()
    if destino is not None:
        caminho = Path(destino)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(caminho, dpi=175, bbox_inches='tight')
    return fig, ax


if __name__ == '__main__':
    print('15% a.a. equivale a %.4f%% a.m.' % (100*equivalente(.15,12,1)))
    print('Nominal 18%% a.a., m=12: %.4f%% efetivos a.a.' % (100*nominal_anual_para_efetiva(.18,12)))
    r = comparar_investimentos(50000,.011,1,.135,12,12)
    print('Montante A:', _formatar_brl(r['montante_a']), 'B:', _formatar_brl(r['montante_b']))
