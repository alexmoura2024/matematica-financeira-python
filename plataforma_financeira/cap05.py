"""Capítulo 5 — Auditor didático de descontos e antecipação de recebíveis.

Modelos de desconto com taxas DECIMAIS por período, n na unidade da taxa,
sem risco de inadimplência, recompra, tributos não informados ou CET regulatório.
Float para ensino: não é ferramenta de liquidação contratual.
"""
from __future__ import annotations
import csv
import math
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from .cap01 import FluxoCaixa, valor_presente_liquido
from .cap04 import dias_corridos as contar_dias_corridos

METODOS = ('racional_simples', 'comercial_simples',
           'racional_composto', 'comercial_composto')


def _numero(valor: float, nome: str) -> float:
    if isinstance(valor, bool):
        raise ValueError(f'{nome}: booleano não é número financeiro')
    try:
        x = float(valor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f'{nome}: esperado número real') from exc
    if not math.isfinite(x):
        raise ValueError(f'{nome}: deve ser finito')
    return x


def _positivo(valor: float, nome: str) -> float:
    x = _numero(valor, nome)
    if x <= 0:
        raise ValueError(f'{nome}: deve ser positivo')
    return x


def _nao_negativo(valor: float, nome: str) -> float:
    x = _numero(valor, nome)
    if x < 0:
        raise ValueError(f'{nome}: deve ser não negativo')
    return x


def formato_brl(valor: float) -> str:
    x = _numero(valor, 'valor')
    return ('-' if x < 0 else '') + 'R$ ' + f'{abs(x):,.2f}'.replace(',', '#').replace('.', ',').replace('#', '.')


def valor_atual(nominal: float, taxa: float, periodos: float, metodo: str) -> float:
    """N para A em quatro convenções; taxas e prazos coerentes.

    Modelo pedagógico de desconto positivo: 0 <= taxa; n >= 0.
    Comercial simples exige taxa*n < 1. Comercial composto exige taxa < 1.
    """
    N = _positivo(nominal, 'nominal')
    t = _nao_negativo(taxa, 'taxa (decimal)')
    n = _nao_negativo(periodos, 'periodos')
    if metodo not in METODOS:
        raise ValueError(f'Método inválido: escolha {METODOS}')
    if metodo == 'racional_simples':
        A = N / (1 + t*n)
    elif metodo == 'comercial_simples':
        if t*n >= 1:
            raise ValueError('Comercial simples requer taxa*periodos < 1')
        A = N*(1-t*n)
    elif metodo == 'racional_composto':
        A = N*math.exp(-n*math.log1p(t))
    else:
        if t >= 1:
            raise ValueError('Comercial composto requer taxa < 1')
        A = N*math.exp(n*math.log1p(-t))
    if not math.isfinite(A) or A <= 0:
        raise ValueError('Valor atual não representável e positivo')
    return A


def simular_antecipacao(*, nominal: float, taxa: float, periodos: float,
                        metodo: str, tarifa: float = 0, tributos: float = 0,
                        dias: int, nome: str = 'Proposta') -> dict:
    """Pagamento único em dias de calendário, com tarifa/tributo iniciais explícitos.

    dias é informado independentemente de periodos: ex. 90 dias = 3 meses de
    30 dias SOMENTE quando assim pactuado. Taxa anualizada não equivale a CET.
    """
    if type(dias) is not int or dias <= 0:
        raise ValueError('dias: informe número inteiro positivo de dias corridos')
    N = _positivo(nominal, 'nominal')
    n = _positivo(periodos, 'periodos')
    tar = _nao_negativo(tarifa, 'tarifa')
    trib = _nao_negativo(tributos, 'tributos')
    A = valor_atual(N, taxa, n, metodo)
    L = A-tar-trib
    if not math.isfinite(L) or L <= 0:
        raise ValueError('Caixa líquido deve permanecer positivo')
    custo = N/L - 1
    try:
        anual = math.expm1((365/dias)*math.log(N/L))
    except OverflowError as exc:
        raise ValueError('Taxa anual fora da faixa numérica') from exc
    if not math.isfinite(anual):
        raise ValueError('Taxa anual não representável')
    return dict(nome=str(nome),nominal=N,metodo=metodo,taxa_decimal=_numero(taxa,'taxa'),
                periodos=n,dias=dias,tarifa=tar,tributos=trib,valor_atual=A,
                desconto=N-A,liquido=L,custo_prazo=custo,taxa_anual_act365f=anual,
                modelo='hipotetico; sem CET regulatorio, risco ou garantias')


def comparar_propostas(propostas: Sequence[Mapping]) -> list[dict]:
    """Ordena maior caixa líquido APENAS para mesmo N, prazo e convenção.

    Todos os fluxos são idealizados como único pagamento no mesmo vencimento.
    Esta ordenação não inclui risco, recompra e custos não informados.
    """
    propostas = list(propostas)
    if len(propostas) < 2:
        raise ValueError('Informe no mínimo duas propostas')
    resultados = [simular_antecipacao(**dict(p)) for p in propostas]
    base = resultados[0]
    for r in resultados[1:]:
        if (r['nominal'] != base['nominal'] or r['periodos'] != base['periodos']
                or r['dias'] != base['dias']):
            raise ValueError('Ranking requer nominal, periodos e dias idênticos')
    return sorted(resultados,key=lambda r:(-r['liquido'],r['nome']))


def valor_presente_carteira(fluxos: Iterable[tuple[float,float]], taxa: float) -> float:
    """Pares (tempo em períodos, valor com sinal) na data focal zero.

    Reutiliza o motor de fluxos do Capítulo 1.
    """
    eventos=[FluxoCaixa(t,v) for t,v in fluxos]
    return valor_presente_liquido(eventos, taxa)


def taxa_anual_fluxos(recebimento: float,
                      pagamentos: Sequence[tuple[int,float]],
                      *, tolerancia: float=1e-11) -> float:
    """Bisseção em y=ln(1+r); solução única para pagamentos estritamente positivos.

    Retorna taxa efetiva anual ACT/365F sob fluxos positivos futuros. Não é CET.
    """
    L = _positivo(recebimento,'recebimento')
    pagamentos=list(pagamentos)
    if not pagamentos:
        raise ValueError('Informe ao menos um pagamento')
    p=[]
    for dias, valor in pagamentos:
        if type(dias) is not int or dias <= 0:
            raise ValueError('Dia do pagamento deve ser inteiro >0')
        p.append((dias,_positivo(valor,'pagamento')))
    tol=_positivo(tolerancia,'tolerancia')
    def func(y):
        try:
            return sum(v*math.exp(-y*d/365) for d,v in p)-L
        except OverflowError:
            return math.inf
    low,high=-1.,1.
    for _ in range(15):
        if func(low)>=0:break
        low*=2
    else:raise ValueError('Não foi possível estabelecer limite inferior')
    for _ in range(15):
        if func(high)<=0:break
        high*=2
    else:raise ValueError('Não foi possível estabelecer limite superior')
    for _ in range(250):
        mid=(low+high)/2
        if func(mid)>0:low=mid
        else:high=mid
        if high-low<tol:break
    try:
        r=math.expm1((high+low)/2)
    except OverflowError as exc:
        raise ValueError('Taxa não representável') from exc
    if not math.isfinite(r) or r<=-1:
        raise ValueError('Taxa inadmissível')
    return r


def receber_dias(inicio, fim) -> int:
    """Integra intervalo civil do Capítulo 4, sem calendário de feriados."""
    return contar_dias_corridos(inicio, fim)


def exportar_comparacao_csv(resultados: Sequence[Mapping], destino: str | Path) -> Path:
    """CSV com números decimais de máquina (ponto) e colunas documentadas."""
    dados=list(resultados)
    if not dados:raise ValueError('Tabela vazia')
    campos=['nome','nominal','metodo','taxa_decimal','periodos','dias','tarifa',
            'tributos','valor_atual','desconto','liquido','custo_prazo','taxa_anual_act365f','modelo']
    caminho=Path(destino)
    caminho.parent.mkdir(parents=True,exist_ok=True)
    with caminho.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=campos,delimiter=';',extrasaction='ignore')
        writer.writeheader();writer.writerows(dados)
    return caminho


def grafico_propostas(resultados: Sequence[Mapping], destino: str | Path | None = None):
    import matplotlib.pyplot as plt
    dados=list(resultados)
    if not dados:raise ValueError('Não há propostas para desenhar')
    fig,ax=plt.subplots(figsize=(8.4,4.5))
    valores=[float(r['liquido']) for r in dados]
    pos=ax.bar([str(r['nome']) for r in dados],valores)
    ax.set_ylabel('Caixa líquido hoje (R$)')
    ax.set_title('Antecipação — cenários hipotéticos comparáveis')
    for barra,v in zip(pos,valores):
        ax.text(barra.get_x()+barra.get_width()/2,barra.get_height(),formato_brl(v),
                ha='center',va='bottom',fontsize=9)
    ax.set_ylim(0,max(valores)*1.18)
    fig.tight_layout()
    if destino:
        path=Path(destino);path.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(path,dpi=180,bbox_inches='tight')
    return fig,ax
