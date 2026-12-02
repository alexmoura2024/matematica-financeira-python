import csv
from datetime import date
import matplotlib.pyplot as plt

datas = [date(2026,1,5), date(2026,1,6),
         date(2026,1,8)]  # 07/01: feriado ficticio
DI = [0.110, 0.111, 0.112]  # anuais decimais
C, p, saldo = 100000.0, 1.10, 100000.0
linhas = []
for dia, taxa in zip(datas, DI):
    saldo *= 1 + p*((1+taxa)**(1/252)-1)
    linhas.append([dia.isoformat(), taxa, saldo])
with open("di_cap04.csv", "w", newline="") as arq:
    w = csv.writer(arq, delimiter=";")
    w.writerow(["data", "di_anual", "saldo_reais"])
    w.writerows(linhas)
plt.plot([1,2,3], [r[2] for r in linhas], marker="o")
plt.xlabel("Dia util")
plt.ylabel("Saldo (R$)")
plt.tight_layout()
plt.savefig("di_cap04.png", dpi=180)
plt.show()
print(f"Fator acumulado: {saldo/C:.9f}")
