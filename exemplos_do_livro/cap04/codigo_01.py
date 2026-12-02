from datetime import date
inicio, fim = date(2026, 1, 31), date(2026, 3, 31)
dias = (fim - inicio).days
conv = (360*(fim.year-inicio.year)
        + 30*(fim.month-inicio.month)
        + min(fim.day, 30)-min(inicio.day, 30))
C, taxa = 100000.0, 0.14  # 14% simples ao ano
for nome, tau in [("ACT/360", dias/360),
                  ("ACT/365F", dias/365),
                  ("30E/360", conv/360)]:
    montante = C*(1 + taxa*tau)
    brl = f"{montante:,.2f}".replace(",", "X")
    brl = brl.replace(".", ",").replace("X", ".")
    print(nome, "R$", brl)
