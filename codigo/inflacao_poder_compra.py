"""Inflação acumulada, atualização, deflação e retorno real.

Entrada de percentuais em forma decimal; cálculos didáticos sem séries externas.
"""
from math import isfinite, prod


def _valida(taxas):
    valores = list(taxas)
    for taxa in valores:
        if not isinstance(taxa, (float,int)) or not isfinite(taxa) or taxa <= -1:
            raise ValueError('Variações devem ser números finitos maiores que -100%')
    return valores


def fator_precos(variacoes_periodicas):
    """Produto de (1+pi_t), preservando variações negativas acima de -100%."""
    valores = _valida(variacoes_periodicas)
    return prod(1 + taxa for taxa in valores)


def inflacao_acumulada(variacoes_periodicas):
    return fator_precos(variacoes_periodicas) - 1


def valor_corrigido(valor_inicial, variacoes_periodicas):
    if not isinstance(valor_inicial,(float,int)) or not isfinite(valor_inicial):
        raise ValueError('Valor inicial inválido')
    return valor_inicial * fator_precos(variacoes_periodicas)


def valor_em_reais_base(valor_nominal, variacoes_periodicas):
    """Converte valor nominal da data final para poder de compra na origem."""
    if not isinstance(valor_nominal,(float,int)) or not isfinite(valor_nominal):
        raise ValueError('Valor inválido')
    return valor_nominal / fator_precos(variacoes_periodicas)


def retorno_real(retorno_nominal, inflacao_periodo):
    """Identidade ex-post: 1+r=(1+i)/(1+pi)."""
    if not all(isinstance(x,(float,int)) and isfinite(x) and x>-1
               for x in (retorno_nominal,inflacao_periodo)):
        raise ValueError('Fatores nominais e de preços devem ser positivos')
    return (1 + retorno_nominal)/(1 + inflacao_periodo)-1


def retorno_nominal_de_real(retorno_real_alvo, inflacao):
    if not all(isinstance(x,(float,int)) and isfinite(x) and x>-1
               for x in (retorno_real_alvo,inflacao)):
        raise ValueError('Fatores de acumulação devem ser positivos')
    return (1 + retorno_real_alvo)*(1 + inflacao)-1


def serie_poder_compra(valores, indice_precos):
    """Lista de valores em preços da primeira observação.

    indice_precos e valores devem corresponder às MESMAS datas e ao MESMO índice.
    """
    valores, indice_precos = list(valores),list(indice_precos)
    if not valores or len(valores)!=len(indice_precos):
        raise ValueError('Listas alinhadas e não vazias são necessárias')
    if any(not isinstance(x,(float,int)) or not isfinite(x) for x in valores):
        raise ValueError('Valor monetário inválido')
    if any(not isinstance(p,(float,int)) or not isfinite(p) or p<=0
           for p in indice_precos):
        raise ValueError('Índices de preços devem ser positivos e finitos')
    return [v*(indice_precos[0]/p) for v,p in zip(valores,indice_precos)]
