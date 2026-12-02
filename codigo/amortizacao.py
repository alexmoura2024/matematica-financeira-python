"""SAC, Price e amortização extraordinária — MODELOS DIDÁTICOS.

- Regime composto, taxa efetiva CONSTANTE por período, pagamentos no fim do período.
- Sem indexação, impostos, tarifas embutidas no saldo, seguros ou calendários irregulares.
- Amortizações extraordinárias são feitas APÓS a prestação normal da data t.
- Resultados em precisão interna de ponto flutuante, sem arredondamento periódico.
  Para um contrato real, o critério de arredondamento e ajuste final deve ser explícito.
- Taxa implícita calculada pelos fluxos é ilustrativa, NÃO um CET regulatório.
"""
from __future__ import annotations
from collections.abc import Mapping, Sequence
from math import isfinite


def _validar(principal: float, taxa: float, n: int) -> tuple[float, float, int]:
    principal, taxa = float(principal), float(taxa)
    if not isfinite(principal) or principal <= 0:
        raise ValueError("Principal deve ser positivo e finito")
    if not isfinite(taxa) or taxa < 0:
        raise ValueError("Taxa deve ser não negativa e finita neste modelo")
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Número de períodos deve ser inteiro positivo")
    return principal, taxa, n


def _extras(extras: Mapping[int, float] | None, n: int) -> dict[int, float]:
    out = {}
    for t, amount in (extras or {}).items():
        if isinstance(t, bool) or not isinstance(t, int) or not 1 <= t <= n:
            raise ValueError("Datas de pagamentos extras devem estar entre 1 e n")
        amount = float(amount)
        if not isfinite(amount) or amount < 0:
            raise ValueError("Pagamento extraordinário deve ser finito e não negativo")
        out[t] = amount
    return out


def prestacao_price(principal: float, taxa: float, n: int) -> float:
    """P=L*i/[1-(1+i)**(-n)] para série uniforme postecipada; P=L/n em i=0."""
    principal, taxa, n = _validar(principal, taxa, n)
    if taxa == 0:
        return principal / n
    # evita cancelamento grave para taxas pequenas
    from math import expm1, log1p
    return principal * taxa / (-expm1(-n * log1p(taxa)))


def cronograma(principal: float, taxa: float, n: int, *, sistema: str = "PRICE",
               extras: Mapping[int, float] | None = None,
               estrategia: str = "reduzir_prazo") -> list[dict[str, float | int]]:
    """Retorna tabela detalhada, aplicando extras após a prestação regular.

    Estrategias:
      reduzir_prazo: mantém a prestação Price ou a cota SAC original, quitando antes.
      reduzir_prestacao: mantém o vencimento final original e recalcula prestação
                        Price ou cota SAC após amortização extra.
    """
    principal, taxa, n = _validar(principal, taxa, n)
    sistema = sistema.upper().strip()
    if sistema not in {"SAC", "PRICE"}:
        raise ValueError("Sistema deve ser SAC ou PRICE")
    if estrategia not in {"reduzir_prazo", "reduzir_prestacao"}:
        raise ValueError("Estratégia inválida")
    extra = _extras(extras, n)
    saldo = principal
    cota_sac = principal / n
    pmt = prestacao_price(principal, taxa, n)
    linhas = []
    for t in range(1, n + 1):
        if saldo <= 1e-8:
            break
        inicial = saldo
        juros = inicial * taxa
        if sistema == "SAC":
            amortizacao = min(inicial, cota_sac)
        else:
            amortizacao = min(inicial, max(0.0, pmt - juros))
        regular = juros + amortizacao
        saldo = max(0.0, inicial - amortizacao)
        extra_t = min(extra.get(t, 0.0), saldo)
        saldo = max(0.0, saldo - extra_t)
        linhas.append({
            "periodo": t, "saldo_inicial": inicial, "juros": juros,
            "amortizacao": amortizacao, "prestacao": regular,
            "extra": extra_t, "desembolso": regular + extra_t,
            "saldo_final": saldo,
        })
        if saldo <= 1e-8:
            linhas[-1]["saldo_final"] = 0.0
            break
        if extra_t > 0 and estrategia == "reduzir_prestacao" and t < n:
            rem = n - t
            if sistema == "PRICE":
                pmt = prestacao_price(saldo, taxa, rem)
            else:
                cota_sac = saldo / rem
    if abs(linhas[-1]["saldo_final"]) > max(1e-6, principal * 1e-10):
        raise ArithmeticError("Saldo final inconsistente")
    return linhas


def resumo(linhas: Sequence[dict]) -> dict[str, float | int]:
    if not linhas:
        raise ValueError("Cronograma vazio")
    principal = float(linhas[0]["saldo_inicial"])
    total_juros = sum(float(x["juros"]) for x in linhas)
    total_extra = sum(float(x["extra"]) for x in linhas)
    amort_total = sum(float(x["amortizacao"]) + float(x["extra"]) for x in linhas)
    total = sum(float(x["desembolso"]) for x in linhas)
    if abs(amort_total - principal) > max(1e-6, 1e-9 * principal):
        raise ArithmeticError("Soma de amortizações não reconcilia com o principal")
    if abs(total - principal - total_juros) > max(1e-6, 1e-9 * principal):
        raise ArithmeticError("Soma de desembolsos não reconcilia")
    return {"numero_prestacoes": len(linhas), "principal": principal,
            "juros": total_juros, "extraordinario": total_extra,
            "desembolso_total": total, "saldo_final": float(linhas[-1]["saldo_final"])}


def taxa_implicita_periodica(recebido_liquido: float,
                              desembolsos: Sequence[float], tol: float = 1e-12) -> float:
    """Taxa periódica não negativa que iguala VP das saídas ao líquido recebido.

    Trata fluxos periodicamente espaçados: negativo no t=0, desembolsos t=1,...
    Para custos efetivos regulatórios há exigências adicionais de data, composição
    de encargos, divulgação e metodologia. Esta função NÃO os substitui.
    """
    recebido = float(recebido_liquido)
    ps = [float(x) for x in desembolsos]
    if not isfinite(recebido) or recebido <= 0 or not ps:
        raise ValueError("Recebimento líquido positivo e pagamentos são exigidos")
    if any(not isfinite(p) or p < 0 for p in ps):
        raise ValueError("Pagamentos devem ser finitos e não negativos")
    if sum(ps) < recebido - tol:
        raise ValueError("Não existe taxa implícita não negativa para estes fluxos")
    if abs(sum(ps) - recebido) <= tol:
        return 0.0
    def f(i):
        return sum(p / (1 + i) ** t for t, p in enumerate(ps, 1)) - recebido
    lo, hi = 0.0, 0.01
    while f(hi) > 0:
        hi *= 2
        if hi > 1e6:
            raise ArithmeticError("Falha no enquadramento da raiz")
    for _ in range(220):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def comparar(principal: float, taxa: float, n: int) -> dict[str, dict]:
    return {nome: resumo(cronograma(principal, taxa, n, sistema=nome))
            for nome in ("PRICE", "SAC")}
