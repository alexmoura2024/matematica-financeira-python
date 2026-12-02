# Codigo 10B: execute na raiz do pacote cumulativo
import matplotlib.pyplot as plt
from plataforma_financeira.cap10 import (
    auditar_tir, auditar_tirm, curva_vpl,
    exportar_csv, grafico_tir)
fluxos = [-100,230,-132]  # em milhares de R$
analise = auditar_tir(fluxos,tma=.15)
for raiz in analise['raizes']:
    print(f"Raiz: {raiz['taxa']:.2%}")
print('VPL a 15%:',analise['vpl_tma'],'mil')
print('TIRM:',auditar_tirm(fluxos,.08,.12)['tirm'])
exportar_csv(curva_vpl(fluxos,[0,.10,.15,.20,.30]),
             'cap10_taxas.csv')
fig,_ = grafico_tir(fluxos,0,.30,'cap10_tir.png')
plt.close(fig)
