"""Gráficos vetoriais originais do capítulo 10. Execute da raiz do livro."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'figuras'
OUT.mkdir(exist_ok=True)


def npv(k, fs):
    k=np.asarray(k)
    return sum(cf/(1+k)**t for t, cf in enumerate(fs))

plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,
                     'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,
                     'legend.fontsize':8,'axes.titlesize':10, 'pdf.fonttype':42})

x=np.linspace(.06,.24,400)
fig,ax=plt.subplots(figsize=(6.25,3.15))
ax.plot(100*x,npv(x,[-100,230,-132]),linewidth=2.5,color='#087E83')
ax.axhline(0,color='#606060',linewidth=.85)
for k in [.10,.20]:
    ax.plot(100*k,0,'o',ms=5.5,color='#B18845')
    ax.annotate(f'{100*k:.0f}%',(100*k,0),xytext=(0,-15),textcoords='offset points',ha='center',fontsize=9)
ax.axvspan(10,20,alpha=.08,color='#087E83')
ax.set(xlim=(6,24),ylim=(-.55,.31),xlabel='Taxa por período (%)',
       ylabel='VPL (milhares de R$)',
       title='Duas TIRs no mesmo fluxo: ampliação entre 6% e 24%')
ax.grid(alpha=.16)
fig.tight_layout(pad=.8)
fig.savefig(OUT/'tir_multiplas_raizes.pdf')
plt.close(fig)

x=np.linspace(0,.55,300)
fig,ax=plt.subplots(figsize=(6.25,3.1))
ax.plot(100*x,npv(x,[-100,140,0]),label='Tecnologia A: recebimento cedo',linewidth=2,color='#B18845')
ax.plot(100*x,npv(x,[-100,0,170]),label='Tecnologia B: recebimento tardio',linewidth=2,color='#087E83')
ax.axhline(0,color='#555555',lw=.65)
ax.axvline(100*(170/140-1),linewidth=1,ls='--',color='#16324A')
ax.annotate('Cruzamento: 21,43%',(170/140-1)*np.array([100])[0],xytext=(1,1)) if False else None
ax.text(100*(170/140-1)+.7,14,'TMA de cruzamento\n21,43%',fontsize=8,color='#16324A')
ax.set(xlabel='Taxa mínima de atratividade (%)',ylabel='VPL (milhares de R$)',title='TIR maior não implica VPL maior')
ax.legend(frameon=False,loc='upper right')
ax.grid(alpha=.15)
fig.tight_layout(pad=.8)
fig.savefig(OUT/'tir_conflito_projetos.pdf')
plt.close(fig)
