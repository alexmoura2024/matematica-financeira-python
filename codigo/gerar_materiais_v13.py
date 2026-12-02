"""Gera os três gráficos originais para o Capítulo 16."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'codigo'))
from projetos_integradores import comparar_credito,avaliar_projeto,avaliar_fcff

OUT=ROOT/'figuras';OUT.mkdir(exist_ok=True)
AZUL='#16324A';TEAL='#087E83';OURO='#B18845'
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'font.size':10,'pdf.fonttype':42})

c=comparar_credito(120000,.015,12,2400)
fig,ax=plt.subplots(figsize=(8.1,3.6))
for metodo,cor in [('PRICE',AZUL),('SAC',TEAL)]:
    linhas=c[metodo]['tabela']
    ax.plot([x['periodo'] for x in linhas],[x['prestacao'] for x in linhas],marker='o',lw=2.2,label=metodo,color=cor)
ax.set(xlabel='Mês de pagamento',ylabel='Prestação (R$)',xticks=range(1,13))
ax.grid(alpha=.22);ax.legend(frameon=False);fig.tight_layout();fig.savefig(OUT/'int_credito_sac_price.pdf');plt.close(fig)

base=[55000,65000,80000];fig,ax=plt.subplots(figsize=(8.1,3.6))
tmas=np.linspace(.06,.2,81)
for mult,cor,estilo in [(1,AZUL,'-'),(.9,OURO,'--')]:
    vals=[]
    for taxa in tmas:
        fl=avaliar_projeto(150000,20000,[v*mult for v in base],25000,float(taxa))
        vals.append(fl['vpl'])
    ax.plot(tmas*100,np.array(vals)/1000,lw=2.2,linestyle=estilo,label=f'Operacional: {int(mult*100)}%',color=cor)
ax.axhline(0,color='gray',lw=.9)
ax.set(xlabel='Taxa mínima de atratividade (% a.a.)',ylabel='VPL (mil R$)')
ax.legend(frameon=False);ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/'int_investimento_vpl.pdf');plt.close(fig)

fig,ax=plt.subplots(figsize=(8.1,3.6))
gs=np.array([.025,.035,.045])
for g,cor in zip(gs,[OURO,TEAL,AZUL]):
    ws=np.linspace(.08,.14,81)
    vals=[avaliar_fcff([50,54,58],float(w),float(g),120,10000)['valor_por_acao_reais'] for w in ws]
    ax.plot(ws*100,vals,lw=2,label=f'g = {g*100:.1f}% a.a.',color=cor)
ax.set(xlabel='WACC (% a.a.)',ylabel='Valor estimado por ação (R$)')
ax.legend(frameon=False);ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/'int_empresa_sensibilidade.pdf');plt.close(fig)
print('Geradas 3 figuras do Capítulo 16')
