"""Regenera as figuras vetoriais do Capítulo 8, sem dados externos.
Executar na raiz do projeto: python codigo/figuras_v05.py
"""
from pathlib import Path
import matplotlib.pyplot as plt
from codigo.amortizacao import cronograma

out = Path('figuras')
out.mkdir(exist_ok=True)
principal, taxa, n = 120_000, .01, 24
sac = cronograma(principal, taxa, n, sistema='SAC')
price = cronograma(principal, taxa, n, sistema='PRICE')

fig, ax = plt.subplots(figsize=(7.3, 3.6))
for nome, dados, marker in [('Price',price,'o'),('SAC',sac,'s')]:
    ax.plot([0]+[x['periodo'] for x in dados],
            [principal]+[x['saldo_final'] for x in dados],
            marker=marker, markersize=2.4, label=nome)
ax.set(title='Saldo devedor: R$ 120.000, 24 meses, 1% a.m.',
       xlabel='Mês', ylabel='Saldo (R$)')
ax.grid(alpha=.2)
ax.legend()
fig.tight_layout()
fig.savefig(out/'amortizacao_comparacao.pdf')
plt.close(fig)

fig, ax = plt.subplots(figsize=(7.3, 3.4))
for nome, dados, marker in [('Price',price,'o'),('SAC',sac,'s')]:
    ax.plot([x['periodo'] for x in dados],
            [x['prestacao'] for x in dados],
            marker=marker, markersize=2.4, label=nome)
ax.set(title='Prestação ordinária: R$ 120.000, 24 meses, 1% a.m.',
       xlabel='Mês', ylabel='Prestação (R$)')
ax.grid(alpha=.2)
ax.legend()
fig.tight_layout()
fig.savefig(out/'prestacoes_comparacao.pdf')
plt.close(fig)
print('Figuras do Capítulo 8 atualizadas.')
