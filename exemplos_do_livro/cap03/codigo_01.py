from math import exp, log

taxa_efetiva_anual = 0.15
mensal = (1 + taxa_efetiva_anual)**(1/12) - 1
nominal_anual = 0.18
anual_de_nominal = (1 + nominal_anual/12)**12 - 1
print(f"Mensal equivalente: {100*mensal:.4f}%")
print(f"Anual efetiva: {100*anual_de_nominal:.4f}%")
print(f"Continua eq. a 12% efetivos: {100*log(1.12):.4f}%")
