from codigo.amortizacao import cronograma, resumo

price = cronograma(120_000, 0.01, 24, sistema="PRICE")
sac = cronograma(120_000, 0.01, 24, sistema="SAC")
print(resumo(price))
print(resumo(sac))

com_extra = cronograma(
    120_000, 0.01, 24, sistema="PRICE",
    extras={6: 15_000}, estrategia="reduzir_prazo"
)
print(resumo(com_extra))
