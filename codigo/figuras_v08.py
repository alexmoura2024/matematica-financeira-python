"""Figuras vetoriais originais do capítulo 11, com cenários hipotéticos."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from codigo.renda_fixa import preco_zero_cupom, fator_di_anual, taxa_real_exata

PASTA=Path(__file__).resolve().parents[1]/'figuras'
PASTA.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,
                     'axes.spines.top':False,'axes.spines.right':False,
                     'pdf.fonttype':42})

x=np.linspace(.06,.22,240)
y=1000/(1+x)
fig,ax=plt.subplots(figsize=(6.25,3.0))
ax.plot(100*x,y,lw=2.6,color='#087E83')
for taxa in (.08,.12,.16):
    ax.scatter(100*taxa,preco_zero_cupom(1000,taxa,252),s=30,color='#B18845',zorder=3)
ax.set(xlabel='Taxa de mercado anual (%)',ylabel='Preço teórico (R$)',
       title='Pagamento de R$ 1.000 em 252 dias úteis restantes')
ax.xaxis.set_major_formatter(FuncFormatter(lambda v,pos: f'{v:g}'.replace('.',',')))
ax.grid(alpha=.2)
fig.tight_layout()
fig.savefig(PASTA/'renda_fixa_preco_taxa.pdf');plt.close(fig)

x=np.arange(0,253)
base=np.array([(1+.12)**(int(d)/252)-1 for d in x])
f105=np.array([fator_di_anual([.12]*int(d),1.05)-1 for d in x])
fig,ax=plt.subplots(figsize=(6.25,3.0))
ax.plot(x,100*base,label='100% do DI hipotético',color='#16324A',lw=2.1)
ax.plot(x,100*f105,label='105% do DI hipotético',color='#087E83',lw=2.1)
ax.set(xlabel='Dias úteis (cenário constante)',ylabel='Rentabilidade acumulada (%)',
       title='Remuneração percentual do DI: acumulação diária')
ax.legend(frameon=False)
ax.grid(alpha=.18)
fig.tight_layout()
fig.savefig(PASTA/'renda_fixa_percentual_di.pdf');plt.close(fig)

pis=np.linspace(0,.15,200)
fig,ax=plt.subplots(figsize=(6.25,3.0))
for i, cor in [(0.10,'#B18845'),(.13,'#087E83')]:
    ax.plot(100*pis,100*np.array([taxa_real_exata(i,p) for p in pis]),
            label=f'Taxa nominal de {i:.0%} a.a.',lw=2.2,color=cor)
ax.axhline(0,ls='--',lw=.75,color='#606060')
ax.set(xlabel='Inflação no ano (%)',ylabel='Retorno real anual (%)',
       title='Retorno nominal não é retorno real')
ax.legend(frameon=False)
ax.grid(alpha=.18)
fig.tight_layout()
fig.savefig(PASTA/'renda_fixa_retorno_real.pdf');plt.close(fig)
