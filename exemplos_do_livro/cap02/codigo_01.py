capital = 40000.0
i = 0.02       # taxa por mes
n = 5         # meses
simples = capital * (1 + i*n)
composto = capital * (1 + i)**n
print(f"Simples: {simples:.2f}")
print(f"Composto: {composto:.2f}")
