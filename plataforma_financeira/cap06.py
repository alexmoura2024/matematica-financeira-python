"""Capítulo 6 — Inflação, deflação, poder de compra e coerência nominal-real.

Projeto didático OFFLINE. Taxas sempre decimais: 0.06 = 6%.
Cada índice e valor deve se referir à mesma data/período; dados são hipotéticos.
Float e arredondamento de apresentação não substituem regras contratuais.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from .cap01 import valor_presente_liquido, FluxoCaixa


def _numero(valor, nome: str) -> float:
    if isinstance(valor, bool):
        raise ValueError(f'{nome}: booleano não é uma grandeza financeira')
    try:
        x = float(valor)
    except (TypeError, ValueError, OverflowError) as e:
        raise ValueError(f'{nome}: informe um número real') from e
    if not math.isfinite(x):
        raise ValueError(f'{nome}: número deve ser finito')
    return x


def _fator(taxa, nome: str) -> float:
    x = _numero(taxa, nome)
    if x <= -1:
        raise ValueError(f'{nome}: o fator 1+taxa deve ser positivo')
    return 1+x


def _indice(x, nome='indice') -> float:
    v = _numero(x, nome)
    if v <= 0:
        raise ValueError(f'{nome}: deve ser positivo')
    return v


def formato_brl(valor: float) -> str:
    x = _numero(valor, 'valor monetário')
    return ('-' if x < 0 else '') + 'R$ ' + f'{abs(x):,.2f}'.replace(',', '#').replace('.', ',').replace('#','.')


def indice_acumulado(taxas: Iterable[float], *, indice_inicial: float = 100.0) -> list[dict]:
    """Inclui t=0. Não faz download de índice de preços e não inventa datas."""
    base = _indice(indice_inicial, 'indice inicial')
    resultado=[{'periodo':0,'taxa_decimal':0.,'fator_periodo':1.,
                'fator_acumulado':1.,'indice':base,'inflacao_acumulada':0.}]
    fator=1.
    for j, taxa in enumerate(taxas, 1):
        ft = _fator(taxa, f'inflacao[{j}]')
        fator *= ft
        idx = base*fator
        if not math.isfinite(fator) or not math.isfinite(idx) or fator <= 0:
            raise ValueError('Acumulado não representável em ponto flutuante')
        resultado.append({'periodo':j,'taxa_decimal':ft-1,'fator_periodo':ft,
            'fator_acumulado':fator,'indice':idx,'inflacao_acumulada':fator-1})
    if len(resultado)==1:
        raise ValueError('Informe ao menos uma variação de preços')
    return resultado


def inflacao_acumulada(taxas: Iterable[float]) -> float:
    return indice_acumulado(taxas)[-1]['inflacao_acumulada']


def deflacionar_serie(valores: Sequence[float], indices: Sequence[float],
                      *, base: int=0) -> list[dict]:
    """Base é a POSIÇÃO do índice (0 = primeira observação). Mesmas datas."""
    v, p = list(valores),list(indices)
    if not v or len(v)!=len(p):
        raise ValueError('Valores e índices não vazios devem ter o mesmo tamanho')
    if type(base) is not int or base not in range(len(v)):
        raise ValueError('Escolha base como índice inteiro válido na série')
    pp=[_indice(z, f'indice[{k}]') for k,z in enumerate(p)]
    vv=[_numero(z, f'valor[{k}]') for k,z in enumerate(v)]
    b=pp[base]
    resultado=[]
    for k,(nom,ind) in enumerate(zip(vv,pp)):
        real=nom*b/ind
        if not math.isfinite(real):raise ValueError('Valor real fora da faixa numérica')
        resultado.append(dict(periodo=k, valor_nominal=nom, indice=ind,
              base=base, indice_base=b, valor_real=real))
    return resultado


def retorno_real(nominal: float, inflacao: float) -> float:
    """Fisher EX POST na mesma janela temporal, em taxas decimais."""
    return _fator(nominal, 'retorno nominal')/_fator(inflacao, 'inflacao') - 1


def nominal_de_real(real: float, inflacao: float) -> float:
    return _fator(real,'taxa real')*_fator(inflacao,'inflacao') - 1


def comparativo_poder_compra(*,capital:float,nominal:float,
                             inflacao:float) -> dict:
    c=_indice(capital,'capital')
    f_nom=_fator(nominal,'taxa nominal')
    f_p=_fator(inflacao,'inflacao')
    return dict(capital=c,nominal=nominal,inflacao=inflacao,
                montante_nominal=c*f_nom,
                montante_real=c*f_nom/f_p,
                taxa_real=retorno_real(nominal,inflacao))


def vp_nominal_real(fluxos_reais: Sequence[float], indices: Sequence[float],
                    *, taxa_real:float) -> dict:
    """Demonstra consistência exata com curva NOMINAL por período.

    Fluxos reais são expressos em preços da data 0, nos períodos 0..T.
    P_t/P_0 é a projeção de preços (hipotética, determinística).
    Taxa REAL efetiva constante; taxa nominal implícita pode variar por período.
    NUNCA usar taxa nominal constante se as variações de índice não forem constantes.
    """
    r=_fator(taxa_real,'taxa real')
    fl,idx=list(fluxos_reais),list(indices)
    if not fl or len(fl)!=len(idx):
        raise ValueError('Fluxos e índices devem ter o mesmo tamanho')
    preco=[_indice(x,f'indice[{j}]') for j,x in enumerate(idx)]
    valor=[_numero(x,f'fluxo[{j}]') for j,x in enumerate(fl)]
    nivel0=preco[0]
    linhas=[]
    for t,(f,p) in enumerate(zip(valor,preco)):
        factor_p=p/nivel0
        taxa_nominal_fator=(r**t)*factor_p
        real_vp=f/(r**t)
        nominal_f=f*factor_p
        nominal_vp=nominal_f/taxa_nominal_fator
        linhas.append(dict(periodo=t,indice=p,fluxo_real=f,
                     fluxo_nominal=nominal_f,
                     fator_desconto_real=r**t,
                     fator_desconto_nominal=taxa_nominal_fator,
                     vp_real=real_vp,vp_nominal=nominal_vp))
    vp_r=sum(z['vp_real'] for z in linhas)
    vp_n=sum(z['vp_nominal'] for z in linhas)
    if not all(math.isfinite(k) for k in (vp_r,vp_n)):
        raise ValueError('Valor presente não representável')
    # Conferência independente pelo módulo de fluxos de caixa (Capítulo 1)
    checagem=valor_presente_liquido(
        [FluxoCaixa(t,x) for t,x in enumerate(valor)], taxa_real)
    if not math.isclose(vp_r,checagem,rel_tol=1e-10,abs_tol=1e-8):
        raise ArithmeticError('Falha de integração com o motor do Capítulo 1')
    return dict(vp_real=vp_r,vp_nominal=vp_n,diferenca=vp_n-vp_r,linhas=linhas,
                hipotese='indices projetados e taxa real deterministica')


def exportar_csv(linhas: Sequence[Mapping], destino: str | Path) -> Path:
    rows=[dict(row) for row in linhas]
    if not rows:raise ValueError('Sem dados para exportar')
    colunas=list(rows[0])
    if any(set(row)!=set(colunas) for row in rows):
        raise ValueError('Linhas devem ter mesmas colunas')
    p=Path(destino);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=colunas,delimiter=';')
        wr.writeheader();wr.writerows(rows)
    return p


def grafico_poder_compra(linhas: Sequence[Mapping],
                         destino: str|Path|None=None):
    """Gráfico: duas séries monetárias na MESMA referência de datas.

    Requer colunas periodo, valor_nominal, valor_real (deflacionar_serie).
    """
    import matplotlib.pyplot as plt
    dados=list(linhas)
    if not dados:raise ValueError('Sem dados')
    t=[k['periodo'] for k in dados]
    nom=[_numero(k['valor_nominal'],'nominal') for k in dados]
    real=[_numero(k['valor_real'],'real') for k in dados]
    fig,ax=plt.subplots(figsize=(8,4.5))
    ax.plot(t,nom,marker='o',label='Valor nominal')
    ax.plot(t,real,marker='s',label='Valor real (poder de compra da base)')
    ax.set(xlabel='Período',ylabel='Valor (R$)',title='Nominal x real — série hipotética')
    ax.grid(alpha=.25);ax.legend()
    fig.tight_layout()
    if destino is not None:
        path=Path(destino);path.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(path,dpi=170)
    return fig,ax
