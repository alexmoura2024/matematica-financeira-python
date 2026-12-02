"""TIR, múltiplas raízes, TIRM e taxas para datas irregulares.

Fluxos hipotéticos; para fluxos periódicos, o primeiro pertence a t=0.
Não se deve interpretar qualquer raiz como retorno economicamente único.
"""
from __future__ import annotations

from datetime import date
from collections.abc import Sequence
import math
import numpy as np

from codigo.vpl_investimentos import vpl


def _fluxos(fluxos: Sequence[float]) -> tuple[float, ...]:
    try:
        dados = tuple(float(x) for x in fluxos)
    except (TypeError, ValueError) as exc:
        raise ValueError('Fluxos devem ser numéricos') from exc
    if len(dados) < 2 or not all(math.isfinite(x) for x in dados):
        raise ValueError('Informe ao menos dois fluxos finitos')
    return dados


def _taxa(i: float) -> float:
    x = float(i)
    if not math.isfinite(x) or x <= -1:
        raise ValueError('Taxa deve ser finita e superior a -100%')
    return x


def mudancas_sinal(fluxos: Sequence[float]) -> int:
    """Quantidade de alternâncias dos coeficientes não nulos, limite de Descartes."""
    sinais = [1 if x > 0 else -1 for x in _fluxos(fluxos) if x != 0]
    return sum(a != b for a, b in zip(sinais, sinais[1:]))


def tirs_reais(fluxos: Sequence[float], *, tol: float = 1e-7) -> list[float]:
    """Raízes reais r > -1 da equação do VPL para intervalos iguais.

    Resolve o polinômio em x=1/(1+r)>0; método adequado a casos
    didáticos de pequeno grau, não um certificado geral de todas as raízes.
    """
    fs = list(_fluxos(fluxos))
    if not (0 < tol < 1e-2):
        raise ValueError('tol fora do intervalo de trabalho')
    while len(fs) > 1 and fs[-1] == 0:
        fs.pop()
    if len(fs) < 2 or all(x >= 0 for x in fs) or all(x <= 0 for x in fs):
        return []
    escala = max(abs(x) for x in fs)
    roots = np.roots(np.asarray(fs[::-1], dtype=float) / escala)
    taxas: list[float] = []
    for x in roots:
        if abs(x.imag) > tol * max(1.0, abs(x.real)) or x.real <= 0:
            continue
        r = 1.0 / float(x.real) - 1.0
        if not math.isfinite(r) or r <= -1:
            continue
        residual = abs(vpl(r, fs))
        if residual > tol * max(1, sum(abs(y) for y in fs)):
            continue
        if not any(math.isclose(r, z, abs_tol=tol, rel_tol=tol) for z in taxas):
            taxas.append(r)
    return sorted(taxas)


def tir_unica(fluxos: Sequence[float]) -> float:
    """Devolve TIR apenas quando exatamente uma raiz real r>-1 foi encontrada."""
    rs = tirs_reais(fluxos)
    if len(rs) != 1:
        raise ValueError(f'Foram encontradas {len(rs)} taxas; o critério não é unívoco')
    return rs[0]


def bissecao(func, a: float, b: float, *, tol: float = 1e-12, max_iter: int = 300) -> float:
    """Bisseção num intervalo de sinal trocado, sem pretensão de achar todas raízes."""
    a, b = _taxa(a), _taxa(b)
    if a >= b:
        raise ValueError('Necessário a < b')
    fa, fb = float(func(a)), float(func(b))
    if not (math.isfinite(fa) and math.isfinite(fb)):
        raise ValueError('Função não finita nos extremos')
    if fa == 0:
        return a
    if fb == 0:
        return b
    if fa * fb > 0:
        raise ValueError('Extremos sem mudança de sinal: método não aplicável')
    for _ in range(max_iter):
        m = (a+b) / 2
        fm = float(func(m))
        if not math.isfinite(fm):
            raise ValueError('Função não finita durante a iteração')
        if fm == 0 or (b-a) <= tol:
            return m
        if fa * fm > 0:
            a, fa = m, fm
        else:
            b, fb = m, fm
    raise RuntimeError('Bisseção não convergiu')


def tir_bissecao(fluxos: Sequence[float], a: float = 0, b: float = 1) -> float:
    fs = _fluxos(fluxos)
    return bissecao(lambda r: vpl(r, fs), a, b)


def tirm(fluxos: Sequence[float], taxa_financiamento: float, taxa_reinvestimento: float) -> float:
    """TIRM com financiamento dos CF negativos e reinvestimento dos positivos.

    Exige ao menos um fluxo positivo e um negativo; horizonte n=len(CF)-1.
    """
    fs = _fluxos(fluxos)
    f, j = _taxa(taxa_financiamento), _taxa(taxa_reinvestimento)
    if not any(x > 0 for x in fs) or not any(x < 0 for x in fs):
        raise ValueError('TIRM exige fluxos de sinais opostos')
    n = len(fs) - 1
    vp_neg = -math.fsum(x / (1+f)**t for t, x in enumerate(fs) if x < 0)
    vf_pos = math.fsum(x * (1+j)**(n-t) for t, x in enumerate(fs) if x > 0)
    return (vf_pos / vp_neg)**(1/n)-1


def tir_datas(fluxos: Sequence[float], datas: Sequence[date], a: float=-0.90, b: float=2.0) -> float:
    """TIR por datas ACT/365F com uma raiz no intervalo declarado.

    Usa primeiro fluxo em sua data inicial; requer datas estritamente crescentes.
    Não garante unicidade da solução fora do intervalo fornecido.
    """
    fs = _fluxos(fluxos)
    ds = tuple(datas)
    if len(ds) != len(fs) or not all(isinstance(d, date) for d in ds):
        raise ValueError('Datas inválidas ou quantidade inconsistente')
    if any(d1 >= d2 for d1, d2 in zip(ds, ds[1:])):
        raise ValueError('Datas devem ser estritamente crescentes')
    anos = tuple((d - ds[0]).days/365 for d in ds)
    return bissecao(lambda r: math.fsum(cf/(1+r)**t for cf, t in zip(fs, anos)), a, b)
