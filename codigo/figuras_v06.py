"""Gráficos vetoriais do Capítulo 9 — exemplos hipotéticos."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

OUT=Path(__file__).resolve().parents[1]/'figuras'
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})

fluxos=np.array([-195000,50000,55000,60000,65000,105000],dtype=float)
anos=np.arange(len(fluxos))
vp=fluxos/(1.12**anos)
fig,ax=plt.subplots(figsize=(6.8,3.7))
ax.bar(anos-.18,fluxos/1000,width=.35,label='Fluxos em cada data')
ax.bar(anos+.18,vp/1000,width=.35,label='Valor presente em t=0')
ax.axhline(0,linewidth=.8,color='#333333')
ax.set_xticks(anos)
ax.set_xlabel('Ano')
ax.set_ylabel('R$ mil')
ax.set_title('Projeto produtivo: valores nominais e descontados')
ax.legend(frameon=False,ncol=2,loc='upper center',fontsize=7)
fig.tight_layout()
fig.savefig(OUT/'vpl_fluxos_contribuicoes.pdf',bbox_inches='tight')
plt.close(fig)

taxas=np.linspace(.02,.25,150)
npvs=np.array([sum(cf/(1+r)**t for t,cf in enumerate(fluxos)) for r in taxas])
fig,ax=plt.subplots(figsize=(6.8,3.6))
ax.plot(taxas*100,npvs/1000,linewidth=2)
ax.axhline(0,linewidth=.8,color='#333333')
ax.axvline(12,linestyle='--',alpha=.5)
ax.scatter([12],[sum(cf/(1.12)**t for t,cf in enumerate(fluxos))/1000],zorder=4)
ax.set_xlabel('TMA efetiva anual (%)')
ax.set_ylabel('VPL (R$ mil na data 0)')
ax.set_title('Sensibilidade do valor criado ao custo de oportunidade')
fig.tight_layout()
fig.savefig(OUT/'vpl_sensibilidade_tma.pdf',bbox_inches='tight')
plt.close(fig)
print('2 figuras PDF vetoriais do Capítulo 9 geradas em',OUT)
