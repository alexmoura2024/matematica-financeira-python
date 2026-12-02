C = 40000.0           # capital em reais
i = 0.02              # taxa mensal decimal (2%)
n = 5                 # numero de meses

def brl(valor):
    txt = f"{valor:,.2f}"
    txt = txt.replace(",", "X").replace(".", ",")
    return "R$ " + txt.replace("X", ".")

VF_simples = C * (1 + i*n)
VF_composto = C * (1 + i)**n
juros_simples = VF_simples - C
juros_compostos = VF_composto - C

print("Montante simples:", brl(VF_simples))
print("Montante composto:", brl(VF_composto))
print("Juros simples:", brl(juros_simples))
print("Juros compostos:", brl(juros_compostos))
print("Diferenca:", brl(VF_composto-VF_simples))
