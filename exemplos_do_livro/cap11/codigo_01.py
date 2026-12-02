# Codigo 11A: completo e autonomo para Google Colab.
# Cenario SIMULADO; taxas anuais efetivas em decimal.
capital, ia, n, p = 10000.0, 0.12, 21, 1.05
incremento = (1 + ia)**(1/252) - 1
f_100 = (1 + incremento)**n
f_105 = (1 + p*incremento)**n
for rotulo, fator in [('100% DI', f_100), ('105% DI', f_105)]:
    ganho = capital * (fator - 1)
    print(f'{rotulo}: rendimento {ganho:.2f}; fator {fator:.9f}')
# Taxas iguais na base 252, diferente percentual de DI.
assert f_105 > f_100
