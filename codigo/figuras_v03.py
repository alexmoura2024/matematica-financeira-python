"""Gráficos adicionais dos Capítulos 5 e 6 (cenários 100% hipotéticos)."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parents[1]/'figuras'
P.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})

def figure_discount():
    n=np.linspace(0,12,241)
    N=10000.; i=.024
    curves={
        'Racional simples': N/(1+i*n),
        'Comercial simples': N*(1-i*n),
        'Racional composto': N/(1+i)**n,
        'Comercial composto': N*(1-i)**n,
    }
    fig,ax=plt.subplots(figsize=(7.0,3.55))
    for name,y in curves.items():
        ax.plot(n,y,linewidth=1.9,label=name)
    ax.set(xlabel='Prazo (meses de 30 dias, hipótese didática)',ylabel='Valor presente (R$)',title='Desconto de recebível: quatro modalidades')
    ax.grid(alpha=.2);ax.legend(loc='upper right',fontsize=8,ncol=2)
    fig.tight_layout();fig.savefig(P/'descontos_comparacao.pdf');plt.close(fig)

def figure_case():
    vals=[100000/1.02**3-900,100000*(1-.018*3)-300]
    fig,ax=plt.subplots(figsize=(6.7,3.3))
    xx=np.arange(2)
    bars=ax.bar(xx,vals,width=.55,color=['#16324A','#087E83'])
    ax.set_xticks(xx,['Proposta A','Proposta B']);ax.set_ylabel('Caixa líquido na contratação (R$)')
    ax.set_ylim(0,110000);ax.set_title('Antecipação de recebível nominal de R$ 100.000')
    for b,v in zip(bars,vals):ax.text(b.get_x()+b.get_width()/2,v+2600,f'R$ {v:,.2f}'.replace(',','@').replace('.',',').replace('@','.'),ha='center',fontsize=9)
    fig.tight_layout();fig.savefig(P/'propostas_recebiveis.pdf');plt.close(fig)

def figure_real():
    dates=[0,1,2]; nominal=np.array([100000,108000,116000],dtype=float)
    idx=np.array([100,105,112],dtype=float)
    real=nominal*idx[0]/idx
    fig,ax=plt.subplots(figsize=(7.,3.65))
    ax.plot(dates,nominal/1000,'o-',linewidth=2,label='Receita nominal')
    ax.plot(dates,real/1000,'s--',linewidth=2,label='Receita em reais da data-base')
    ax.set(xlabel='Ano do cenário',ylabel='R$ mil',title='Uma receita nominal pode crescer mais que a receita real')
    ax.set_xticks(dates);ax.set_ylim(98,119);ax.grid(alpha=.22);ax.legend(loc='upper left')
    fig.tight_layout();fig.savefig(P/'serie_nominal_real.pdf');plt.close(fig)
if __name__=='__main__':
    figure_discount();figure_case();figure_real(); print('Gráficos V03 gerados')
