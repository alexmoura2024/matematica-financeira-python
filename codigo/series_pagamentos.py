"""Séries de pagamentos — modelos didáticos (taxas efetivas por período).

Fluxos vencem em períodos inteiros, t=1,...,n, salvo argumento explícito.
Não implementa CET regulatório, calendários de mercado nem impostos.
"""
from __future__ import annotations
import math
from collections.abc import Sequence


def _check_rate(i: float) -> float:
    i = float(i)
    if not math.isfinite(i) or i <= -1:
        raise ValueError('A taxa efetiva por período deve ser finita e maior que -1.')
    return i


def _check_n(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError('n deve ser um inteiro não negativo.')
    return n


def fator_valor_presente(i: float, n: int) -> float:
    """a_{n|i}=(1-(1+i)**(-n))/i; limite n quando i=0."""
    i, n = _check_rate(i), _check_n(n)
    if n == 0: return 0.0
    if i == 0: return float(n)
    return -math.expm1(-n * math.log1p(i)) / i


def fator_valor_futuro(i: float, n: int) -> float:
    """s_{n|i}=((1+i)**n-1)/i; limite n quando i=0."""
    i, n = _check_rate(i), _check_n(n)
    if n == 0: return 0.0
    if i == 0: return float(n)
    return math.expm1(n * math.log1p(i)) / i


def vp_uniforme(p: float, i: float, n: int, *, antecipada=False, carencia=0) -> float:
    """Pagamentos P em t=1+c,...,n+c (postecipada), ou t=c,...,n+c-1 (antecipada)."""
    i, n, carencia = _check_rate(i), _check_n(n), _check_n(carencia)
    factor = fator_valor_presente(i, n) * (1 + i if antecipada else 1)
    return float(p) * factor / ((1 + i) ** carencia)


def vf_uniforme(p: float, i: float, n: int, *, antecipada=False) -> float:
    """Valor futuro na data n; a antecipada começa em t=0 e termina em n-1."""
    i, n = _check_rate(i), _check_n(n)
    return float(p) * fator_valor_futuro(i, n) * (1 + i if antecipada else 1)


def prestacao(vp: float, i: float, n: int, *, antecipada=False) -> float:
    """Prestação uniforme para VP em n datas especificadas; sem encargos externos."""
    i, n = _check_rate(i), _check_n(n)
    if n == 0: raise ValueError('É necessário n >= 1 para calcular prestação.')
    factor = fator_valor_presente(i, n) * (1 + i if antecipada else 1)
    return float(vp) / factor


def vp_crescente(p1: float, i: float, g: float, n: int) -> float:
    """Primeiro pagamento P1 em t=1; P_t=P1*(1+g)^(t-1)."""
    i, g, n = _check_rate(i), _check_rate(g), _check_n(n)
    if n == 0: return 0.0
    if math.isclose(i, g, rel_tol=0, abs_tol=1e-13):
        return float(p1) * n / (1+i)
    # factor=((1+g)/(1+i))^n calculado sem perdas importantes para i≈g.
    log_ratio = math.log1p(g) - math.log1p(i)
    return float(p1) * (-math.expm1(n * log_ratio)) / (i-g)


def vp_fluxos(fluxos: Sequence[tuple[int, float]], i: float) -> float:
    """Valor presente para pares (t, fluxo); t inteiro >=0; sinais preservados."""
    i = _check_rate(i)
    total = 0.0
    for t, fluxo in fluxos:
        _check_n(t)
        if not math.isfinite(float(fluxo)):
            raise ValueError('Fluxo deve ser finito')
        total += float(fluxo) / (1+i)**t
    return total


def taxa_implicita_uniforme(vp: float, p: float, n: int, *,
                            taxa_minima=0.0, taxa_maxima=1.0,
                            tol=1e-12) -> float:
    """Bisseção em [taxa_minima,taxa_maxima]. Exige solução no intervalo."""
    n = _check_n(n)
    if n == 0: raise ValueError('n deve ser positivo')
    if vp <= 0 or p <= 0: raise ValueError('VP e pagamento positivos neste modelo')
    lo, hi = _check_rate(taxa_minima), _check_rate(taxa_maxima)
    if lo >= hi: raise ValueError('Intervalo inválido')
    def f(x): return vp_uniforme(p,x,n) - vp
    flo, fhi = f(lo), f(hi)
    if abs(flo) < tol: return lo
    if abs(fhi) < tol: return hi
    if flo*fhi > 0: raise ValueError('Solução não identificada no intervalo')
    for _ in range(200):
        mid=(lo+hi)/2
        fm=f(mid)
        if abs(fm) < tol or hi-lo < tol: return mid
        if flo*fm > 0: lo,flo=mid,fm
        else: hi=mid
    return (lo+hi)/2
