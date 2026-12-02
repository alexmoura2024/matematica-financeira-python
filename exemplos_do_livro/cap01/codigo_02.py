def vf(capital, taxa, periodos):
    return capital * (1 + taxa)**periodos

taxa = 0.12                  # numero decimal = 12 por cento
print(f"VF: R$ {vf(10000, taxa, 1):.2f}")
print(f"Taxa usada: {taxa:.1%}")
# O operador % em uma conta Python significa resto da divisao.
# No grafico de taxas: eixo_x_percentual = 100 * taxas
