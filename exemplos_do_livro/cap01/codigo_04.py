import matplotlib.pyplot as plt

fluxos = [(0, -8000), (1, 9600)]
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.axhline(0, color="black")
escala = max(abs(v) for _, v in fluxos)
for t, valor in fluxos:
    y = valor / escala
    ax.annotate("", xy=(t, y), xytext=(t, 0),
                arrowprops=dict(arrowstyle="-|>", lw=2))
    numero = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    sinal = "+ " if valor > 0 else "- " if valor < 0 else ""
    ax.text(t, y + (0.09 if valor > 0 else -0.15),
            f"{sinal}R$ {numero}", ha="center")
ax.set_xticks([t for t, _ in fluxos]); ax.set_yticks([])
ax.set_ylim(-1.45, 1.45); ax.set_xlabel("Periodos")
ax.set_title("Fluxo de caixa do investidor")
plt.savefig("fluxo_cap01.png", dpi=180, bbox_inches="tight")
plt.show()
