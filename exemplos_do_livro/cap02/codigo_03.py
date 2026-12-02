import csv
import matplotlib.pyplot as plt

C, i, n = 40000.0, 0.02, 5
periodos = list(range(n+1))
simples = [C*(1+i*t) for t in periodos]
compostos = [C*(1+i)**t for t in periodos]

with open("capitalizacao.csv", "w", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["periodo", "simples", "composto"])
    w.writerows(zip(periodos, simples, compostos))

plt.plot(periodos, simples, marker="o", label="Simples")
plt.plot(periodos, compostos, marker="s", label="Compostos")
plt.xlabel("Meses"); plt.ylabel("Montante (R$)")
plt.grid(alpha=0.25); plt.legend(); plt.tight_layout()
plt.savefig("capitalizacao.png", dpi=180)
plt.show()
