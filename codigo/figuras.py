"""Gera figuras vetoriais utilizadas no livro; executar na raiz do projeto."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = Path('figuras')
out.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                     'axes.spines.top': False, 'axes.spines.right': False})
from matplotlib.ticker import FuncFormatter
def _br_num(v, casas=2):
    return f'{v:,.{casas}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def _eixo_br(v, pos):
    return f'{v:g}'.replace('.', ',')


fig, ax = plt.subplots(figsize=(6.3, 3.25))
r = np.linspace(0, .25, 200)
ax.plot(100*r, 25000/(1+r)**8, linewidth=2.3, color='#087E83')
ax.set(xlabel='Taxa efetiva por período (%)', ylabel='Valor presente (R$)',
       title='Sensibilidade do valor presente à taxa de desconto')
ax.grid(alpha=.2)
fig.tight_layout()
fig.savefig(out/'vp_taxa.pdf', bbox_inches='tight')
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.3, 3.25))
n = np.arange(0, 37)
ax.plot(n, 10000*(1+.02*n), color='#B18845', label='Juros simples', linewidth=2.1)
ax.plot(n, 10000*(1.02)**n, color='#087E83', label='Juros compostos', linewidth=2.1)
ax.set(xlabel='Prazo (meses)', ylabel='Montante (R$)',
       title='Capitalização: comparação entre regimes')
ax.grid(alpha=.2); ax.legend()
fig.tight_layout()
fig.savefig(out/'simples_compostos.pdf', bbox_inches='tight')
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.3, 3.25))
freq = np.array([1,2,4,6,12,24,52,252,365,1000])
i_efe = (1 + .12/freq)**freq - 1
ax.plot(freq, i_efe*100, 'o-', linewidth=2.1, color='#087E83', label='Capitalização discreta')
ax.axhline((np.exp(.12)-1)*100, color='#B18845', linestyle='--', label='Limite contínuo')
ax.set(xscale='log', xlabel='Capitalizações no ano (escala log)', ylabel='Taxa anual efetiva (%)',
       title='Taxa nominal de 12% ao ano: frequência e taxa efetiva')
ax.grid(alpha=.2); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(out/'frequencia_capitalizacao.pdf', bbox_inches='tight'); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.3, 3.25))
convencoes = ['ACT/360\n59/360','ACT/365F\n59/365','30E/360\n60/360']
fatores = [100000*.14*59/360,100000*.14*59/365,100000*.14*60/360]
bars = ax.bar(convencoes, fatores, color=['#16324A','#087E83','#B18845'], width=.55)
for bar,v in zip(bars,fatores):
    ax.text(bar.get_x()+bar.get_width()/2, v+15, f'R$ {_br_num(v)}',ha='center',fontsize=9)
ax.set(ylim=(0,max(fatores)*1.20), ylabel='Juros do intervalo (R$)',
       title='Mesmo intervalo civil, bases temporais distintas')
ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,pos: _br_num(v,0)))
fig.tight_layout(); fig.savefig(out/'convencoes_dias.pdf', bbox_inches='tight'); plt.close(fig)

# --- Capítulo 5: comparação de convenções para desconto ---
meses=np.linspace(0,6,301)
N=10000
fig,ax=plt.subplots(figsize=(6.2,3.2))
series=[
    (N/(1+.024*meses), 'Racional simples'),
    (N*(1-.024*meses),'Comercial simples'),
    (N/(1+.024)**meses,'Racional composto'),
    (N*(1-.024)**meses,'Comercial composto')]
for y,rotulo in series:
    ax.plot(meses,y,label=rotulo,linewidth=1.9)
ax.set(xlabel='Antecedência (meses)',ylabel='Valor presente (R$)',
       title='Mesmo nominal e mesma taxa numérica: VPs distintos')
ax.grid(alpha=.2)
ax.legend(fontsize=8,loc='lower left')
fig.tight_layout();fig.savefig(out/'descontos_comparacao.pdf',bbox_inches='tight');plt.close(fig)

# --- Capítulo 5: comparação de caixa líquido da antecipação ---
liquido_a=100000/(1.02)**3-900
liquido_b=100000*(1-.018*3)-300
fig,ax=plt.subplots(figsize=(5.8,3.1))
bs=ax.bar(['Proposta A','Proposta B'],[liquido_a,liquido_b],
          color=['#16324A','#087E83'],width=.48)
for b,v in zip(bs,[liquido_a,liquido_b]):
    ax.text(b.get_x()+b.get_width()/2,v+250, f'R$ {_br_num(v)}',ha='center',fontsize=9)
ax.set(ylim=(0,108000),ylabel='Caixa líquido hoje (R$)',
       title='Mesmo nominal de R$ 100 mil; ofertas hipotéticas')
ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,pos: _br_num(v,0)))
fig.tight_layout();fig.savefig(out/'propostas_recebiveis.pdf',bbox_inches='tight');plt.close(fig)

# --- Capítulo 6: receita nominal e real em valores da data-base ---
anos=np.array([0,1,2])
nominais=np.array([100000,108000,116000])
indices=np.array([100,105,112])
reais=nominais*indices[0]/indices
fig,ax=plt.subplots(figsize=(6,3.3))
ax.plot(anos,nominais,marker='o',linewidth=2.2,label='Receita nominal',color='#16324A')
ax.plot(anos,reais,marker='s',linewidth=2.2,label='Receita em reais da base',color='#087E83')
ax.set(xlabel='Ano desde a data-base',ylabel='Receita (R$)',
       title='Crescimento nominal e crescimento real diferem')
ax.set_xticks(anos)
ax.grid(alpha=.2);ax.legend(fontsize=9)
fig.tight_layout();fig.savefig(out/'serie_nominal_real.pdf',bbox_inches='tight');plt.close(fig)
