import numpy as np
rng = np.random.default_rng(2026)
receitas = rng.normal(loc=90000, scale=15000, size=1000)
print(receitas.mean(), receitas.std(ddof=1))
