"""Figuras vetoriais originais do Capítulo 13; todos os dados hipotéticos."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .avaliacao_empresas import gordon,avaliar_fcff

OUT=Path(__file__).resolve().parent.parent/'figuras'
OUT.mkdir(exist_ok=True)


def gera_figuras():
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.bbox':'tight'})
    gs=np.linspace(0,.099,121)
    fig,ax=plt.subplots(figsize=(7.2,3.4))
    for ke in [.11,.13,.15]:
        ax.plot(gs*100,[gordon(5,ke,g) for g in gs],label=f'Ke = {ke:.0%}')
    ax.set(xlabel='Crescimento perpétuo g (% a.a.)',ylabel='Valor estimado (R$/ação)',ylim=(0,520))
    ax.legend();ax.grid(alpha=.22)
    fig.savefig(OUT/'acoes_gordon_sensibilidade.pdf');plt.close(fig)
    r=avaliar_fcff([80,90,100],.12,.03,50,200,100)
    fig,ax=plt.subplots(figsize=(7.2,3.5))
    # bridge as signed contributions: explicit, terminal, caixa, dívida
    vals=[r['vp_explicito'],r['vp_terminal'],50,-200]
    labels=['VP dos FCFF\nexplícitos','VP do valor\nterminal','Caixa não\noperacional','Dívida\nfinanceira']
    running=0
    for i,delta in enumerate(vals):
        start=min(running,running+delta)
        ax.bar(i,abs(delta),bottom=start,alpha=.82,width=.55)
        running+=delta
        ax.text(i,start+abs(delta)+20,f'{delta:+.1f}',ha='center',fontsize=9)
    ax.bar(4,r['valor_patrimonio'],alpha=.8,width=.55)
    ax.text(4,r['valor_patrimonio']+20,f'{r["valor_patrimonio"]:.1f}',ha='center',fontsize=9)
    ax.set_xticks(range(5),labels+['Valor do\npatrimônio'])
    ax.set_ylabel('R$ milhões')
    ax.set_ylim(0,1250);ax.grid(axis='y',alpha=.22)
    fig.subplots_adjust(bottom=.22)
    fig.savefig(OUT/'acoes_valor_firma_ponte.pdf');plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.2,3.5))
    ggrid=np.linspace(.01,.06,81)
    for w in [.10,.12,.14]:
        res=[avaliar_fcff([80,90,100],w,g,50,200,100)['valor_acao'] for g in ggrid]
        ax.plot(ggrid*100,res,label=f'WACC = {w:.0%}')
    ax.set(xlabel='Crescimento terminal g (% a.a.)',ylabel='Valor estimado (R$/ação)')
    ax.legend();ax.grid(alpha=.22)
    fig.savefig(OUT/'acoes_sensibilidade_wacc_g.pdf');plt.close(fig)

if __name__=='__main__':
    gera_figuras()
