"""Capítulo 1 — Fluxo de caixa e equivalência financeira.

Modelo introdutório de capitalização composta a taxa efetiva constante:
VF = VP * (1+i)**n. Taxa i sempre decimal por período, com i > -1.
Prazos n expressos na mesma unidade temporal da taxa; n >= 0.

Limitações: não são modelados tributos, tarifas, datas civis, inflação,
risco, taxa variável, nem capitalização simples. Valores em float
são aproximações: não usar como motor de liquidação contratual.
"""
from __future__ import annotations
from dataclasses import dataclass
import csv
import math
from pathlib import Path
from typing import Iterable


def _real_finito(valor: float, nome: str) -> float:
    if isinstance(valor, bool):
        raise ValueError(f'{nome}: informe um número real, não um booleano.')
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{nome}: informe um número real.') from exc
    if not math.isfinite(numero):
        raise ValueError(f'{nome}: o valor deve ser finito.')
    return numero


def _capital_positivo(valor: float, nome: str) -> float:
    x = _real_finito(valor, nome)
    if x <= 0:
        raise ValueError(f'{nome} deve ser maior que zero nesta calculadora.')
    return x


def _prazo_nao_negativo(n: float) -> float:
    n = _real_finito(n, 'n')
    if n < 0:
        raise ValueError('Prazo n deve ser não negativo.')
    return n


def _taxa_admissivel(i: float) -> float:
    i = _real_finito(i, 'i')
    if i <= -1:
        raise ValueError('A taxa efetiva por período deve ser maior que -100%.')
    return i


def _formatar_brl(valor: float) -> str:
    """Formata valor monetário para apresentação didática em português (BR)."""
    x = _real_finito(valor, 'valor monetário')
    return ('- ' if x < 0 else '') + 'R$ ' + f'{abs(x):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def valor_futuro(vp: float, i: float, n: float) -> float:
    """VF para capital positivo, taxa decimal i e n períodos."""
    vp, i, n = _capital_positivo(vp, 'VP'), _taxa_admissivel(i), _prazo_nao_negativo(n)
    try:
        vf = vp * math.exp(n * math.log1p(i))
    except OverflowError as exc:
        raise ValueError('O valor futuro excede os limites numéricos.') from exc
    if not math.isfinite(vf) or vf <= 0:
        raise ValueError('Resultado fora da faixa numérica representável.')
    return vf


def valor_presente(vf: float, i: float, n: float) -> float:
    """VP de um recebimento futuro positivo."""
    vf, i, n = _capital_positivo(vf, 'VF'), _taxa_admissivel(i), _prazo_nao_negativo(n)
    try:
        vp = vf * math.exp(-n * math.log1p(i))
    except OverflowError as exc:
        raise ValueError('O valor presente excede os limites numéricos.') from exc
    if not math.isfinite(vp) or vp <= 0:
        raise ValueError('Resultado fora da faixa numérica representável.')
    return vp


def taxa_implicita(vp: float, vf: float, n: float) -> float:
    """Resolve i=(VF/VP)**(1/n)-1, n>0 e capitais positivos."""
    vp, vf, n = _capital_positivo(vp, 'VP'), _capital_positivo(vf, 'VF'), _prazo_nao_negativo(n)
    if n == 0:
        raise ValueError('Com n=0 a taxa é indeterminada: VF=VP não identifica i.')
    try:
        i = math.expm1((math.log(vf) - math.log(vp)) / n)
    except OverflowError as exc:
        raise ValueError('Taxa fora da faixa numérica representável.') from exc
    if not math.isfinite(i) or i <= -1:
        raise ValueError('Taxa fora da faixa numérica admissível.')
    return i


def prazo_implicito(vp: float, vf: float, i: float) -> float:
    """Resolve n=ln(VF/VP)/ln(1+i); retorna n>=0 apenas."""
    vp, vf, i = _capital_positivo(vp, 'VP'), _capital_positivo(vf, 'VF'), _taxa_admissivel(i)
    if i == 0:
        raise ValueError('Taxa zero: se VF=VP, qualquer prazo serve; senão, nenhum prazo serve.')
    n = (math.log(vf) - math.log(vp)) / math.log1p(i)
    if not math.isfinite(n):
        raise ValueError('Prazo não representável numericamente.')
    if n < -1e-12:
        raise ValueError('Dados incompatíveis com prazo não negativo e taxa informada.')
    return max(0.0, n)


@dataclass(frozen=True)
class FluxoCaixa:
    periodo: float
    valor: float
    descricao: str = ''

    def __post_init__(self) -> None:
        p = _real_finito(self.periodo, 'período')
        v = _real_finito(self.valor, 'valor do fluxo')
        if p < 0:
            raise ValueError('O período deve ser >= 0 (t=0 é a data focal).')
        object.__setattr__(self, 'periodo', p)
        object.__setattr__(self, 'valor', v)
        object.__setattr__(self, 'descricao', str(self.descricao))


def _validar_fluxos(fluxos: Iterable[FluxoCaixa]) -> list[FluxoCaixa]:
    sequencia = list(fluxos)
    if not sequencia:
        raise ValueError('Informe ao menos um fluxo de caixa.')
    if any(not isinstance(f, FluxoCaixa) for f in sequencia):
        raise ValueError('Todos os eventos devem ser objetos FluxoCaixa.')
    return sorted(sequencia, key=lambda f: f.periodo)


def valor_presente_liquido(fluxos: Iterable[FluxoCaixa], taxa: float) -> float:
    """Soma fluxos sinalizados descontados para t=0; datas em períodos iguais."""
    i = _taxa_admissivel(taxa)
    eventos = _validar_fluxos(fluxos)
    total = math.fsum(f.valor * math.exp(-f.periodo * math.log1p(i)) for f in eventos)
    if not math.isfinite(total):
        raise ValueError('VPL fora da faixa numérica representável.')
    return total


def exportar_fluxos_csv(fluxos: Iterable[FluxoCaixa], destino: str | Path) -> Path:
    """Arquivo UTF-8 (separador ;, números decimais com ponto) para planilhas."""
    caminho = Path(destino)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open('w', newline='', encoding='utf-8-sig') as arquivo:
        w = csv.writer(arquivo, delimiter=';')
        w.writerow(['periodo', 'valor_sinalizado', 'descricao'])
        for f in _validar_fluxos(fluxos):
            w.writerow([f.periodo, f.valor, f.descricao])
    return caminho


def desenhar_fluxo(fluxos: Iterable[FluxoCaixa], destino: str | Path | None = None,
                   titulo: str = 'Fluxo de caixa do agente econômico'):
    """Gera diagrama de setas +entradas/-saídas, escala ilustrativa.

    Retorna (figura, eixo). O chamador pode usar plt.show().
    """
    import matplotlib.pyplot as plt
    eventos = _validar_fluxos(fluxos)
    tempos = sorted(set(f.periodo for f in eventos))
    totais = {t: math.fsum(f.valor for f in eventos if f.periodo == t) for t in tempos}
    escala = max(abs(v) for v in totais.values()) or 1.0
    n = len(tempos)
    fig, ax = plt.subplots(figsize=(max(8, min(16, 1.15 * n + 4)), 5.3))
    ax.axhline(0, color='black', lw=1.2)
    for t in tempos:
        valor = totais[t]
        y = (valor / escala) * 0.95
        if abs(y) < 0.08 and valor != 0:
            y = math.copysign(0.08, valor)
        cor = '#007f78' if valor >= 0 else '#c0504a'
        ax.annotate('', xy=(t, y), xytext=(t, 0),
                    arrowprops={'arrowstyle': '-|>', 'color': cor, 'linewidth': 2.6,
                                'mutation_scale': 16})
        rotulo = ('+ ' if valor > 0 else '') + _formatar_brl(valor)
        ax.annotate(rotulo, xy=(t, y), xytext=(0, 8 if valor >= 0 else -10),
                    textcoords='offset points', ha='center',
                    va='bottom' if valor >= 0 else 'top', fontsize=9)
    ax.set_xticks(tempos, [f'{t:g}' for t in tempos]); ax.set_xlabel('Tempo em períodos')
    ax.set_ylim(-1.55, 1.55); ax.set_yticks([])
    ax.set_xlim(min(tempos)-0.5, max(tempos)+0.5 if max(tempos) > min(tempos) else max(tempos)+0.5)
    ax.set_title(titulo)
    fig.text(.5, .01, 'Verde: entrada (+) | Vermelho: saída (-). Altura das setas ilustrativa; valores rotulados.',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, 1))
    if destino is not None:
        caminho = Path(destino)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(caminho, dpi=200, bbox_inches='tight')
    return fig, ax


if __name__ == '__main__':
    entradas_saidas = [FluxoCaixa(0, -8000, 'Investimento'),
                      FluxoCaixa(1, 9600, 'Resgate')]
    print('VF:', valor_futuro(8000, 0.20, 1))
    print('VP:', valor_presente(9600, 0.20, 1))
    print('Taxa:', taxa_implicita(8000, 9600, 1))
    print('Prazo:', prazo_implicito(8000, 9600, 0.20))
    print('VPL (12% a.p.):', valor_presente_liquido(entradas_saidas, .12))
