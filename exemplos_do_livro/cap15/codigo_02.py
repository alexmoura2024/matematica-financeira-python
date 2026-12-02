# Codigo 15A: VPL com receita/custo correlacionados; dados ficticios.
import numpy as np
rng = np.random.default_rng(2026)
n = 10000
cov = [[15000**2, .25*15000*8000],
       [.25*15000*8000, 8000**2]]
rc = rng.multivariate_normal([90000,42000],cov,size=(n,3))
caixa = rc[:,:,0] - rc[:,:,1]
desc = 1.1**np.arange(1,4)
vpl = -100000 + (caixa/desc).sum(axis=1)
analitico = -100000 + (90000-42000)*(1/desc).sum()
ep = vpl.std(ddof=1)/np.sqrt(n)
print(f'VPL medio: R$ {vpl.mean():,.2f}')
print(f'Benchmark: R$ {analitico:,.2f}')
print(f'EP da media: R$ {ep:,.2f}')
print(f'P(VPL negativo): {(vpl<0).mean():.2%}')
print(f'IC95% aprox.: [{vpl.mean()-1.96*ep:.2f}; {vpl.mean()+1.96*ep:.2f}]')
print('IC cobre apenas incerteza da simulacao, nao do modelo.')
