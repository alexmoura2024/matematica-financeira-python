"""Funcoes didaticas da edicao de desenvolvimento.

Taxas sao decimais por periodo: 2% = 0.02.
Os resultados nao incluem tarifas, tributos ou arredondamentos contratuais.
"""
from math import isfinite


def _validar(capital: float, taxa: float, periodos: float) -> None:
    if not all(isfinite(float(x)) for x in (capital, taxa, periodos)):
        raise ValueError('Todos os parametros devem ser finitos.')
    if taxa <= -1:
        raise ValueError('A taxa deve ser maior que -100%.')
    if periodos < 0:
        raise ValueError('O prazo deve ser nao negativo.')


def montante_simples(capital: float, taxa: float, periodos: float) -> float:
    _validar(capital, taxa, periodos)
    return capital * (1 + taxa * periodos)


def montante_composto(capital: float, taxa: float, periodos: float) -> float:
    _validar(capital, taxa, periodos)
    return capital * (1 + taxa) ** periodos


def valor_presente(futuro: float, taxa: float, periodos: float) -> float:
    _validar(futuro, taxa, periodos)
    return futuro / (1 + taxa) ** periodos


def taxa_equivalente(taxa_origem: float, qtd_periodos: float) -> float:
    """Taxa em horizonte com qtd_periodos do periodo de origem.

    Ex.: taxa mensal para anual: qtd_periodos=12.
    Ex.: taxa anual para mensal: qtd_periodos=1/12.
    """
    _validar(1, taxa_origem, qtd_periodos)
    return (1 + taxa_origem) ** qtd_periodos - 1


def vpl(taxa: float, fluxos: list[float]) -> float:
    """VPL para fluxos igualmente espaçados, incluindo t=0."""
    _validar(1, taxa, 0)
    return sum(valor / (1 + taxa)**t for t, valor in enumerate(fluxos))


if __name__ == '__main__':
    print(f'VP oferta: R$ {valor_presente(11500, 0.12, 1):,.2f}')
    print(f'Montante simples: R$ {montante_simples(40000, .02, 5):,.2f}')
    print(f'Montante composto: R$ {montante_composto(40000, .02, 5):,.2f}')
