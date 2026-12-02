"""Conversão didática de taxas e fatores com hipóteses explícitas.

Taxas são frações decimais por período (0.12 = 12%), não porcentagens.
O módulo evita declarar taxas nominais 'equivalentes' sem especificar
frequência e assume capitalização composta onde indicado.
"""
from math import exp, expm1, floor, isfinite, log1p


def _finito(x, nome):
    if not isfinite(float(x)):
        raise ValueError(f'{nome} deve ser finito')


def taxa_efetiva_equivalente(taxa_origem: float, duracao_origem: float,
                             duracao_destino: float) -> float:
    """Converte uma taxa efetiva entre períodos medidos na MESMA unidade.

    Ex.: 15% a.a. para 1 mês: (0.15, 12, 1) se durações estão em meses.
    A equivalência conserva o fator de acumulação.
    """
    for name, val in [('taxa_origem', taxa_origem), ('duracao_origem', duracao_origem),
                      ('duracao_destino', duracao_destino)]:
        _finito(val, name)
    if taxa_origem <= -1:
        raise ValueError('A taxa efetiva deve ser maior que -100%.')
    if duracao_origem <= 0 or duracao_destino <= 0:
        raise ValueError('As durações devem ser positivas.')
    return expm1(log1p(taxa_origem) * duracao_destino / duracao_origem)


def nominal_anual_para_efetiva(nominal_anual: float, capitalizacoes_anuais: int) -> float:
    """i_a=(1+j/m)^m-1, conforme convenção nominal j^(m)."""
    _finito(nominal_anual, 'nominal_anual')
    if not isinstance(capitalizacoes_anuais, int) or capitalizacoes_anuais <= 0:
        raise ValueError('Número inteiro positivo de capitalizações exigido.')
    if nominal_anual / capitalizacoes_anuais <= -1:
        raise ValueError('Taxa periódica deve ser maior que -100%.')
    return expm1(capitalizacoes_anuais * log1p(nominal_anual / capitalizacoes_anuais))


def efetiva_para_nominal_anual(efetiva_anual: float, capitalizacoes_anuais: int) -> float:
    """Converte uma taxa anual efetiva para nominal anual cotada com m períodos."""
    _finito(efetiva_anual, 'efetiva_anual')
    if efetiva_anual <= -1:
        raise ValueError('Taxa efetiva deve ser maior que -100%.')
    if not isinstance(capitalizacoes_anuais, int) or capitalizacoes_anuais <= 0:
        raise ValueError('Número inteiro positivo de capitalizações exigido.')
    return capitalizacoes_anuais * expm1(log1p(efetiva_anual) / capitalizacoes_anuais)


def continua_para_efetiva(forca_juros: float, anos: float = 1.0) -> float:
    """Retorno efetivo de capitalização contínua constante por anos."""
    _finito(forca_juros, 'forca_juros'); _finito(anos, 'anos')
    if anos < 0:
        raise ValueError('anos deve ser não negativo')
    return expm1(forca_juros * anos)


def efetiva_para_continua(efetiva_anual: float) -> float:
    """Força de juros anual constante equivalente a uma taxa anual efetiva."""
    _finito(efetiva_anual, 'efetiva_anual')
    if efetiva_anual <= -1:
        raise ValueError('Taxa efetiva deve ser maior que -100%.')
    return log1p(efetiva_anual)


def montante_periodo_fracionario(capital: float, taxa_periodica: float,
                                 periodos: float, criterio: str = 'exponencial') -> float:
    """Exponencial: C(1+i)^n. Linear: C(1+i)^k (1+i*(n-k))."""
    for nome, v in [('capital', capital), ('taxa_periodica', taxa_periodica),
                    ('periodos', periodos)]:
        _finito(v, nome)
    if taxa_periodica <= -1 or periodos < 0:
        raise ValueError('Taxa deve ser > -1 e prazo não negativo')
    if criterio == 'exponencial':
        return capital * exp(periodos * log1p(taxa_periodica))
    if criterio == 'linear':
        completos = floor(periodos)
        resto = periodos - completos
        return capital * exp(completos * log1p(taxa_periodica)) * (1+taxa_periodica*resto)
    raise ValueError('criterio deve ser exponencial ou linear')


def taxa_custo_pagamento_unico(valor_contratual: float, tarifa_retida: float,
                                pagamento_final: float, periodos: float = 1.0) -> float:
    """Taxa efetiva por período para tomador: crédito líquido vs quitação única.

    Não é cálculo de CET regulatório. O prazo está na unidade da taxa retornada.
    """
    for nome, v in [('valor_contratual', valor_contratual), ('tarifa_retida', tarifa_retida),
                    ('pagamento_final', pagamento_final), ('periodos', periodos)]:
        _finito(v, nome)
    liquido = valor_contratual - tarifa_retida
    if valor_contratual <= 0 or liquido <= 0 or tarifa_retida < 0 or pagamento_final <= 0 or periodos <= 0:
        raise ValueError('Verifique valores de crédito, tarifa, quitação e período.')
    return expm1(log1p(pagamento_final / liquido - 1) / periodos)
