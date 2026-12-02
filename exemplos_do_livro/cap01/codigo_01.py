taxa = 0.12            # 12% efetivos ao ano
recebimento = 11500.0
vp_futuro = recebimento / (1 + taxa)
vp_hoje = 10000.0
vantagem = vp_futuro - vp_hoje
print(f"Valor presente: R$ {vp_futuro:.2f}")
print(f"Vantagem: R$ {vantagem:.2f}")
