"""Gera 3 figuras vetoriais do cap.12 sem consultas online."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from codigo.titulos_curva import preco_plano,variacao_aproximada,duration_convexidade

OUT=Path(__file__).resolve().parents[1]/'figuras'
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                     'axes.spines.right':False,'pdf.fonttype':42,'savefig.bbox':'tight'})
AZUL='#16324A'; TEAL='#087E83'; GOLD='#B18845'

def curva_spot_forward():
    t=np.arange(1,8,dtype=float)
    s=np.array([.09,.10,.11,.115,.118,.120,.121])
    f=np.array([s[0]]+[((1+s[j])**t[j]/(1+s[j-1])**t[j-1])**(1/(t[j]-t[j-1]))-1 for j in range(1,len(t))])
    fig,ax=plt.subplots(figsize=(7.5,3.5))
    ax.plot(t,100*s,marker='o',lw=2,color=AZUL,label='Taxa spot anual')
    ax.plot(t,100*f,marker='s',lw=2,ls='--',color=TEAL,label='Forward anual por intervalo')
    ax.set(xlabel='Maturidade (anos)', ylabel='Taxa efetiva (% a.a.)',xlim=(.7,7.2))
    ax.grid(alpha=.18); ax.legend(frameon=False,loc='upper left')
    fig.savefig(OUT/'curva_spot_forward.pdf'); plt.close(fig)

def curva_preco_convexidade():
    c=[70,70,1070]; t=[1,2,3]; y0=.11
    ys=np.linspace(.06,.17,120)
    p0=preco_plano(c,t,y0)
    exact=np.array([preco_plano(c,t,y) for y in ys])
    linear=np.array([p0*(1+variacao_aproximada(c,t,y0,y-y0,1)) for y in ys])
    quadratic=np.array([p0*(1+variacao_aproximada(c,t,y0,y-y0,2)) for y in ys])
    fig,ax=plt.subplots(figsize=(7.5,3.5))
    ax.plot(100*ys,exact,color=AZUL,lw=2.5,label='Preço exato')
    ax.plot(100*ys,linear,color=GOLD,ls='--',label='Aproximação linear (duration)')
    ax.plot(100*ys,quadratic,color=TEAL,ls=':',lw=2.8,label='Duration + convexidade')
    ax.scatter([11],[p0],color=AZUL,zorder=3)
    ax.set(xlabel='Taxa efetiva anual exigida (%)',ylabel='Preço (R$ por título)')
    ax.grid(alpha=.18); ax.legend(frameon=False,fontsize=8)
    fig.savefig(OUT/'curva_preco_convexidade.pdf');plt.close(fig)

def curva_risco_prazo():
    ys=.11
    maturities=np.arange(1,11)
    dm=maturities/(1+ys)
    dp=1000/(1+ys)**maturities
    dv01=dp*dm*.0001
    fig,ax=plt.subplots(figsize=(7.5,3.5))
    ax.bar(maturities,dv01,color=TEAL,alpha=.86,width=.65)
    ax.set(xlabel='Vencimento do zero-cupom (anos)',ylabel='DV01 (R$ por título, por bp)')
    ax.set_xticks(maturities)
    ax.grid(axis='y',alpha=.18)
    fig.savefig(OUT/'curva_risco_prazo.pdf');plt.close(fig)

if __name__=='__main__':
    curva_spot_forward();curva_preco_convexidade();curva_risco_prazo()
    print('Figuras geradas em',OUT)
