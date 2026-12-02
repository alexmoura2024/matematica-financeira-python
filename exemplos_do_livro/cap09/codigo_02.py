# Codigo 9B — execute na raiz do pacote de códigos do livro
from plataforma_financeira.cap09 import (
    auditar_vpl, exportar_csv, grafico_vpl, brl)
import matplotlib.pyplot as plt

fluxos = [-195000,50000,55000,60000,65000,105000]
resultado = auditar_vpl(fluxos, .12)
print('VPL auditado:', brl(resultado['vpl']))
print('Conferido:', resultado['verificacoes']['aprovado'])
exportar_csv(resultado['linhas'], 'cap09_auditoria.csv')
fig, _ = grafico_vpl(fluxos,.12,'cap09_fluxos.png')
plt.close(fig)
