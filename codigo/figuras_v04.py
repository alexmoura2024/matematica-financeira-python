"""Figura vetorial do Capítulo 7 (cenário hipotético, Python + matplotlib)."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

if __name__ == '__main__':
    out=Path(__file__).resolve().parents[1]/'figuras'
    out.mkdir(parents=True,exist_ok=True)
    taxas=np.linspace(0,.04,160)
    vp=np.array([1500*12 if i==0 else 1500*(-np.expm1(-12*np.log1p(i)))/i for i in taxas])
    fig,ax=plt.subplots(figsize=(7.2,3.7))
    ax.plot(taxas*100,vp,linewidth=2.2)
    ax.scatter([1],[1500*(-np.expm1(-12*np.log1p(.01)))/.01],zorder=3)
    ax.set(xlabel='Taxa efetiva mensal (%)',ylabel='Valor presente (R$)',title='Doze mensalidades postecipadas de R$ 1.500')
    ax.grid(alpha=.22)
    fig.tight_layout()
    fig.savefig(out/'series_valor_presente.pdf')
    plt.close(fig)
    print(out/'series_valor_presente.pdf')
