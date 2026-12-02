"""Modelos didáticos de VPL: fluxos no fim de períodos regulares, i > -1.

Autor: Alex Sander de Moura. Casos numéricos hipotéticos.
Não reproduz tributação, contratos ou curvas a termo reais.
"""
from __future__ import annotations
import math
from collections.abc import Sequence


def _fluxos_validos(fluxos: Sequence[float]) -> tuple[float, ...]:
    try:
        valores = tuple(float(v) for v in fluxos)
    except (TypeError, ValueError) as e:
        raise ValueError("Fluxos devem ser valores numéricos") from e
    if not valores or not all(math.isfinite(v) for v in valores):
        raise ValueError("Fluxos precisam ser não vazios e finitos")
    return valores


def _taxa_valida(taxa: float) -> float:
    taxa = float(taxa)
    if not math.isfinite(taxa) or taxa <= -1:
        raise ValueError("A taxa deve ser finita e maior que -100% por período")
    return taxa


def vpl(taxa: float, fluxos: Sequence[float]) -> float:
    """VPL com CF[0] na data 0; CF[t] no fim do período t."""
    taxa = _taxa_valida(taxa)
    valores = _fluxos_validos(fluxos)
    return math.fsum(cf / ((1.0 + taxa) ** t) for t, cf in enumerate(valores))


def vpl_taxas_variaveis(taxas: Sequence[float], fluxos: Sequence[float]) -> float:
    """Taxas spot condicionais por trecho: t=1 descontado por (1+r_1), etc."""
    valores = _fluxos_validos(fluxos)
    taxas = tuple(_taxa_valida(r) for r in taxas)
    if len(taxas) != len(valores) - 1:
        raise ValueError("Precisa haver uma taxa por intervalo entre fluxos")
    fator = 1.0
    parcelas = [valores[0]]
    for r, cf in zip(taxas, valores[1:]):
        fator *= 1 + r
        parcelas.append(cf / fator)
    return math.fsum(parcelas)


def fluxos_projeto(investimento: float, fluxos_operacionais: Sequence[float],
                  capital_giro_inicial: float = 0.0, valor_residual: float = 0.0,
                  recuperacao_giro: float | None = None) -> tuple[float, ...]:
    """Investimento e NCG são saídas em t=0; residuais e recuperação em t=n."""
    receita = _fluxos_validos(fluxos_operacionais)
    if investimento < 0 or capital_giro_inicial < 0:
        raise ValueError("Desembolso inicial e capital de giro devem ser >=0")
    if recuperacao_giro is None:
        recuperacao_giro = capital_giro_inicial
    if recuperacao_giro < 0 or recuperacao_giro > capital_giro_inicial:
        raise ValueError("Recuperação de giro fora do intervalo [0, capital_giro_inicial]")
    if not math.isfinite(valor_residual):
        raise ValueError("Valor residual inválido")
    return (-(investimento + capital_giro_inicial),
            *receita[:-1], receita[-1] + valor_residual + recuperacao_giro)


def diferenca_incremental(fluxos_alternativa: Sequence[float],
                            fluxos_base: Sequence[float]) -> tuple[float, ...]:
    a, b = _fluxos_validos(fluxos_alternativa), _fluxos_validos(fluxos_base)
    if len(a) != len(b):
        raise ValueError("As opções precisam estar alinhadas na mesma linha do tempo")
    return tuple(x - y for x, y in zip(a, b))


def sensibilidade_tma(fluxos: Sequence[float], taxas: Sequence[float]) -> list[tuple[float, float]]:
    _fluxos_validos(fluxos)
    return [(float(t), vpl(t, fluxos)) for t in taxas]


def valor_anual_equivalente(vpl_projeto: float, taxa: float, periodos: int) -> float:
    """VAE=VPL/a(n,i), análise comparativa apenas com hipóteses pertinentes."""
    taxa = _taxa_valida(taxa)
    if not isinstance(periodos, int) or periodos <= 0:
        raise ValueError("Número de períodos deve ser positivo")
    fator = periodos if taxa == 0 else (1 - (1 + taxa) ** (-periodos)) / taxa
    return float(vpl_projeto) / fator


def payback(fr: Sequence[float], taxa: float | None = None) -> float | None:
    """Retorna a primeira recuperação por interpolação linear; ilustrativo."""
    fluxos = _fluxos_validos(fr)
    if taxa is not None:
        taxa = _taxa_valida(taxa)
    saldo = fluxos[0]
    if saldo >= 0:
        return 0.0
    for t, cf in enumerate(fluxos[1:], 1):
        cf_vp = cf if taxa is None else cf / ((1 + taxa) ** t)
        anterior = saldo
        saldo += cf_vp
        if saldo >= 0 and cf_vp > 0:
            return (t - 1) + (-anterior / cf_vp)
    return None


def vpl_cenarios(taxa: float, cenarios: Sequence[tuple[float, Sequence[float]]]) -> float:
    """Média ponderada dos VPLs sob uma TMA comum; não precifica risco."""
    pares = list(cenarios)
    if not pares:
        raise ValueError("Informe pelo menos um cenário")
    probabilidades = [float(p) for p, _ in pares]
    if not all(math.isfinite(p) and 0 <= p <= 1 for p in probabilidades) or not math.isclose(
        math.fsum(probabilidades), 1, abs_tol=1e-10, rel_tol=0
    ):
        raise ValueError("Probabilidades precisam ser não negativas e somar 1")
    tamanho = len(_fluxos_validos(pares[0][1]))
    if any(len(_fluxos_validos(fluxos)) != tamanho for _, fluxos in pares):
        raise ValueError("Os cenários precisam ter horizonte comum")
    return math.fsum(p * vpl(taxa, fluxos) for p, fluxos in pares)


def fluxo_operacional_pos_imposto(ebit: float, aliquota: float,
                                   depreciacao: float, capex: float,
                                   variacao_capital_giro: float) -> float:
    """FCFF=(EBIT*(1-T))+depreciação-CAPEX-variação NCG; sem juros.

    Alíquota simplificada constante, sem prejuízos fiscais, benefícios ou regimes especiais.
    """
    if not 0 <= aliquota <= 1:
        raise ValueError("Alíquota fora do intervalo [0,1]")
    if depreciacao < 0 or capex < 0:
        raise ValueError("Depreciação e CAPEX devem ser não negativos")
    return ebit * (1 - aliquota) + depreciacao - capex - variacao_capital_giro
