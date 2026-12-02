# Codigo 8B: rode na pasta raiz do pacote de códigos do livro
from plataforma_financeira.cap08 import (
    simular, comparar_cenarios, exportar_csv,
    grafico_comparativo, brl)
import matplotlib.pyplot as plt

z = simular(120000, .01, 24, sistema='PRICE',
            extras={6: 15000}, estrategia='reduzir_prazo')
print('Juros apos extra:', brl(z['juros']))
print('Meses ate quitar:', z['numero_prestacoes'])
print('Auditoria aprovada:', z['auditoria']['aprovado'])
exportar_csv(z['linhas'], 'cap08_cronograma.csv')
c = comparar_cenarios(120000, .01, 24, extras={6: 15000})
exportar_csv(c, 'cap08_cenarios.csv')
fig, _ = grafico_comparativo(c, 'cap08_comparacao.png')
plt.close(fig)
