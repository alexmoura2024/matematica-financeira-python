import csv
import matplotlib.pyplot as plt

C, i_mensal, i_anual = 50000, 0.011, 0.135
ma = C * (1 + i_mensal)**12
mb = C * (1 + i_anual)
with open("taxas_cap03.csv", "w", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["alternativa", "montante_reais"])
    w.writerows([["Mensal", ma], ["Anual", mb]])

plt.bar(["1,1% a.m.", "13,5% a.a."], [ma, mb])
plt.ylabel("Montante (R$)")
plt.title("Mesmo capital e horizonte de 12 meses")
plt.tight_layout()
plt.savefig("taxas_cap03.png", dpi=180)
plt.show()
dif = f"{ma-mb:,.2f}"
dif = dif.replace(",", "X").replace(".", ",").replace("X", ".")
print("Vantagem da alternativa mensal: R$ " + dif)
