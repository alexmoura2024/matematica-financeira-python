# Codigo 14A — autoexecutavel em Python/Colab; dados ficticios.
from statistics import mean, stdev, NormalDist
from math import exp, sqrt, pi
retornos = [.01, -.02, .03, 0.0]  # mensal, em fracoes
print(f'Media mensal: {100*mean(retornos):.4f}%')
print(f'Desvio amostral mensal: {100*stdev(retornos):.4f}%')
V0, mu, sigma = 500000, .0005, .02  # horizonte: um dia
for a in (.95,.99):
    z = NormalDist().inv_cdf(a)
    phi = exp(-z*z/2)/sqrt(2*pi)
    var = V0*(-mu+sigma*z)
    es = V0*(-mu+sigma*phi/(1-a))
    print(f'{a:.0%}: VaR=R$ {var:.2f}; ES=R$ {es:.2f}')
print('Sob normalidade hipotetica; nao sao perdas maximas.')
