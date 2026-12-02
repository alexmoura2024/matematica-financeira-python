taxas = [.004, .008, -.003, .006]  # taxas decimais
fator = 1.0
for pi in taxas:
    fator *= (1 + pi)
print(f'Inflacao acumulada: {(fator - 1)*100:.4f}%')

salario_inicial = 5000
salario_final = 5200
inflacao_anual = .06
salario_real = salario_final / (1 + inflacao_anual)
retorno_real = 1.04 / (1 + inflacao_anual) - 1
brl = f'{salario_real:,.2f}'.replace(',', '#').replace('.', ',').replace('#', '.')
print('Salario real na base: R$ ' + brl)
print(f'Variacao real do salario: {100*retorno_real:.4f}%')
