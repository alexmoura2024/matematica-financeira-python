"""Modelos didáticos de risco financeiro, reproduzíveis e sem acesso à rede.

Convenções: retornos simples em FRAÇÃO por período; losses = -returns
(ou -P&L). VaR e ES monetários podem ser negativos em amostras com
retornos necessariamente positivos; não são truncados artificialmente.
Não é biblioteca de capital regulatório ou de execução de investimentos.
"""
from __future__ import annotations
from math import exp, isfinite, pi, sqrt
from statistics import NormalDist
import numpy as np


def _vector(x, min_size=2):
    a = np.asarray(x, dtype=float)
    if a.ndim != 1 or a.size < min_size or not np.all(np.isfinite(a)):
        raise ValueError(f"Informe um vetor finito, com pelo menos {min_size} observações")
    return a


def _alpha(alpha):
    if not isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("A confiança deve satisfazer 0 < alpha < 1")


def retorno_simples(precos):
    p = _vector(precos)
    if np.any(p <= 0):
        raise ValueError("Preços devem ser estritamente positivos")
    return p[1:] / p[:-1] - 1


def volatilidade_amostral(retornos):
    return float(np.std(_vector(retornos), ddof=1))


def matriz_covariancia(retornos):
    """Linhas = períodos; colunas = ativos. Covariância amostral ddof=1."""
    x = np.asarray(retornos, dtype=float)
    if x.ndim != 2 or min(x.shape) < 2 or not np.all(np.isfinite(x)):
        raise ValueError("Matriz precisa de >=2 períodos e >=2 ativos finitos")
    return np.cov(x, rowvar=False, ddof=1)


def risco_carteira(pesos, cov):
    w = _vector(pesos, 2)
    s = np.asarray(cov, dtype=float)
    if s.shape != (w.size, w.size) or not np.all(np.isfinite(s)):
        raise ValueError("Dimensões incompatíveis ou covariância inválida")
    if not np.isclose(w.sum(), 1.0, atol=1e-10):
        raise ValueError("Pesos devem somar 1; posições vendidas podem ser negativas")
    if not np.allclose(s, s.T, atol=1e-10):
        raise ValueError("A covariância precisa ser simétrica")
    if np.linalg.eigvalsh(s).min() < -1e-10:
        raise ValueError("Covariância não é semidefinida positiva")
    v = float(w @ s @ w)
    if v < -1e-10:
        raise ValueError("Covariância não é semidefinida positiva")
    return sqrt(max(0, v))


def ganhos_carteira(retornos_ativos, pesos, patrimonio=1.0):
    x = np.asarray(retornos_ativos, dtype=float)
    w = _vector(pesos)
    if x.ndim != 2 or x.shape[1] != len(w) or not np.all(np.isfinite(x)):
        raise ValueError("Retornos devem ter uma coluna por ativo")
    if not np.isclose(w.sum(), 1.0):
        raise ValueError("Pesos devem somar um")
    if not isfinite(patrimonio) or patrimonio <= 0:
        raise ValueError("Patrimônio deve ser positivo")
    return patrimonio * (x @ w)


def var_historico(perdas, alpha=0.95):
    """VaR empírico: quantil inverso (primeira massa acumulada >= alpha)."""
    _alpha(alpha)
    a = np.sort(_vector(perdas))
    # Compare cumulative probabilities directly: ceil(alpha*n) can round up
    # at a grid point (e.g. 0.14*50 = 7.000000000000001).
    grade = np.arange(1, a.size + 1, dtype=float) / a.size
    return float(a[np.searchsorted(grade, alpha, side="left")])


def es_historico(perdas, alpha=0.95):
    """ES exato para F empírica: média integrada da cauda de massa (1-alpha).
    Usa ponderação fracionária se n*(1-alpha) não é inteiro.
    """
    _alpha(alpha)
    a = np.sort(_vector(perdas))[::-1]
    tail_mass = a.size * (1 - alpha)
    # Normalize before multiplying losses; do not discard tiny tail masses.
    pesos = np.clip(tail_mass - np.arange(a.size), 0., 1.) / tail_mass
    return float(np.dot(a, pesos))


def var_normal(mu_retorno, sigma_retorno, alpha=0.95, patrimonio=1.0):
    _alpha(alpha)
    if not all(map(isfinite, (mu_retorno, sigma_retorno, patrimonio))) or sigma_retorno < 0 or patrimonio <= 0:
        raise ValueError("Média, desvio e patrimônio inválidos")
    z = NormalDist().inv_cdf(alpha)
    return patrimonio * (-mu_retorno + z * sigma_retorno)


def es_normal(mu_retorno, sigma_retorno, alpha=0.95, patrimonio=1.0):
    _alpha(alpha)
    if not all(map(isfinite, (mu_retorno, sigma_retorno, patrimonio))) or sigma_retorno < 0 or patrimonio <= 0:
        raise ValueError("Média, desvio e patrimônio inválidos")
    z = NormalDist().inv_cdf(alpha)
    phi = exp(-z * z / 2) / sqrt(2 * pi)
    return patrimonio * (-mu_retorno + sigma_retorno * phi / (1 - alpha))


def excecoes_var(perdas_realizadas, vars_previstos):
    """Comparação ex post, somente observações com previsão disponível."""
    losses = _vector(perdas_realizadas)
    if np.isscalar(vars_previstos):
        limits = np.full(losses.size, float(vars_previstos))
    else:
        limits = _vector(vars_previstos)
    if losses.shape != limits.shape or not np.all(np.isfinite(limits)):
        raise ValueError("Vetores finitos e mesmo número de observações")
    n = int(np.count_nonzero(losses > limits))
    return {"excecoes": n, "observacoes": losses.size, "taxa": n / losses.size}


def vpl_cenario(investimento, receitas, custos, taxa):
    """Receitas e custos anuais no fim do ano; investimento em t=0."""
    r = _vector(receitas, min_size=1)
    c = _vector(custos, min_size=1)
    if len(r) != len(c) or not isfinite(investimento) or investimento < 0 or not isfinite(taxa) or taxa <= -1:
        raise ValueError("Parâmetros incompatíveis")
    return float(-investimento + sum((r[t] - c[t]) / (1 + taxa)**(t + 1) for t in range(len(r))))


def cenarios_discretos(valores, probabilidades):
    v = _vector(valores, min_size=1)
    p = _vector(probabilidades, min_size=1)
    if len(v) != len(p) or np.any(p < 0) or not np.isclose(p.sum(), 1):
        raise ValueError("Probabilidades >=0 somando um, com mesmo tamanho")
    media = float(p @ v)
    desvio = sqrt(float(p @ (v - media) ** 2))  # Populacional: cenários exaustivos
    return media, desvio
