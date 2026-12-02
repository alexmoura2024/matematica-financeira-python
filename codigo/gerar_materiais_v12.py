"""Gera 3 figuras vetoriais e 2 notebooks offline do Capítulo 15."""
from pathlib import Path
import sys, json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from codigo import monte_carlo as mc
FIG=ROOT/'figuras';FIG.mkdir(exist_ok=True)
LAB=ROOT/'laboratorios';LAB.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':9.2,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':120,'pdf.fonttype':42})

# Figura 1: comparação da média amostral e IC normal estimado.
rng=mc.novo_gerador(1501)
x=rng.normal(loc=14,scale=28,size=15000)
Ns=np.unique(np.geomspace(20,len(x),70,dtype=int))
means=np.array([x[:n].mean() for n in Ns]); ses=np.array([x[:n].std(ddof=1)/np.sqrt(n) for n in Ns])
fig,ax=plt.subplots(figsize=(6.4,3.05))
ax.plot(Ns,means,label='Média simulada')
ax.fill_between(Ns,means-1.96*ses,means+1.96*ses,alpha=.2,label='±1,96 erros-padrão')
ax.axhline(14,ls='--',lw=1,label='Média teórica = 14 mil')
ax.set(xscale='log',xlabel='Número de simulações (escala log)',ylabel='VPL médio (mil R$)',title='Convergência numérica sob premissas fixas')
ax.legend(fontsize=7.6,loc='upper right');fig.tight_layout();fig.savefig(FIG/'mc_convergencia.pdf');plt.close(fig)

# Figura 2: histograma e curva analítica do VPL, sombreado negativo
ref=mc.momentos_analiticos_projeto(); y=mc.projeto_produtivo(30000,semente=1502)['vpl']/1000
fig,ax=plt.subplots(figsize=(6.4,3.2))
ax.hist(y,bins=56,density=True,alpha=.42,label='Monte Carlo, 30.000 cenários')
x=np.linspace(-65,105,480);mu=ref['media']/1000;sd=ref['desvio']/1000
pdf=np.exp(-.5*((x-mu)/sd)**2)/(sd*np.sqrt(2*np.pi))
ax.plot(x,pdf,lw=1.7,label='Normal analítica')
ax.fill_between(x,pdf,where=x<0,alpha=.2,label='VPL negativo')
ax.axvline(0,ls='--',lw=1)
ax.set(xlabel='VPL (mil R$)',ylabel='Densidade aproximada',title='Investimento produtivo: distribuição de VPL')
ax.xaxis.set_major_formatter(FuncFormatter(lambda v,pos: f'{v:g}'.replace('.',',')))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,pos: f'{v:g}'.replace('.',',')))
ax.legend(fontsize=7.6);fig.tight_layout();fig.savefig(FIG/'mc_vpl_distribuicao.pdf');plt.close(fig)

# Figura 3: trajetórias ilustrativas não previsões
p=mc.precos_gbm(100,.08,.20,1,120,8,1503)
fig,ax=plt.subplots(figsize=(6.4,3.1)); tt=np.linspace(0,1,121)
for row in p:ax.plot(tt,row,lw=1,alpha=.82)
ax.axhline(100,ls=':',lw=1)
ax.set(xlabel='Horizonte (anos)',ylabel='Preço simulado (R$)',title='Oito trajetórias hipotéticas sob MBG')
ax.xaxis.set_major_formatter(FuncFormatter(lambda v,pos: f'{v:g}'.replace('.',',')))
fig.tight_layout();fig.savefig(FIG/'mc_trajetorias_preco.pdf');plt.close(fig)


def M(text):return {'cell_type':'markdown','metadata':{},'source':text.splitlines(keepends=True)}
def C(code):return {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(keepends=True)}
def notebook(name,cells):
    p=LAB/name
    cells[0]['source'] += '\n\nFonte única dos códigos: [repositório oficial](https://github.com/alexmoura2024/matematica-financeira-python).'.splitlines(keepends=True)
    obj={'cells':cells,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}},'nbformat':4,'nbformat_minor':5}
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
    print('notebook',p.name,len(cells))

notebook('lab24_monte_carlo_fundamentos.ipynb',[
M('''# Laboratório 24 — Fundamentos de Monte Carlo

**Objetivos:** semente e reprodutibilidade; média e erro-padrão; intervalo de Wilson; preços MBG; variáveis antitéticas.

**Todas as taxas são frações por período.** Os dados são artificiais, sem acesso a fontes externas. A incerteza apresentada é **condicional às hipóteses**.
'''),
C('''import numpy as np
import matplotlib.pyplot as plt
from statistics import NormalDist
from math import sqrt, exp
print('NumPy:', np.__version__)
seed = 2026
rng = np.random.default_rng(seed)
assert np.array_equal(np.random.default_rng(seed).normal(size=10), np.random.default_rng(seed).normal(size=10))
print('Semente reprodutível no ambiente atual:', seed)
'''),
M('''## 1. Convergência e erro-padrão da média

Uma média simulada converge para a média **do modelo**, não necessariamente da economia real. O erro-padrão depende do número de réplicas independentes.
'''),
C('''x = rng.normal(loc=14, scale=28, size=50_000)  # mil R$, hipótese sintética
Ns = [100, 500, 5_000, 50_000]
for n in Ns:
    media=x[:n].mean(); ep=x[:n].std(ddof=1)/np.sqrt(n)
    print(f'N={n:6d}: média={media:7.3f} mil R$; EP={ep:6.3f}; IC normal aproximado=({media-1.96*ep:7.3f},{media+1.96*ep:7.3f})')
fig,ax=plt.subplots(figsize=(8,3.5))
Ngrid=np.unique(np.geomspace(50, len(x), 120, dtype=int))
ax.plot(Ngrid,[x[:n].mean() for n in Ngrid]);ax.axhline(14,ls='--')
ax.set(xscale='log',xlabel='N',ylabel='Média (mil R$)',title='Convergência numérica')
plt.show()
'''),
M('''## 2. Probabilidade e intervalo de Wilson

A proporção de cenários com VPL negativo estima a probabilidade definida pelo modelo. Mesmo se zero ocorrências fossem vistas, a probabilidade verdadeira sob o modelo não seria necessariamente zero.
'''),
C('''def wilson(eventos, z=1.959963984540054):
    n=len(eventos);p=np.mean(eventos)
    d=1+z*z/n
    c=(p+z*z/(2*n))/d
    h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return p, max(0,c-h),min(1,c+h)
for n in [100, 1_000, 10_000]:
    p,lo,hi=wilson((x[:n]<0))
    print(f'N={n:5d}: P(VPL<0)={p:.2%}; Wilson 95%=({lo:.2%},{hi:.2%})')
'''),
M('''## 3. Preços sob movimento browniano geométrico (MBG)

O MBG é **uma hipótese**. Preços sintéticos não são projeções de mercado. O parâmetro μ é o drift da dinâmica dS/S, não o retorno simples esperado.
'''),
C('''s0=100.;mu=.08;sigma=.20;passos=120;traj=12;dt=1/passos
rng=np.random.default_rng(2030)
Z=rng.standard_normal((traj,passos))
logpassos=(mu-.5*sigma**2)*dt+sigma*np.sqrt(dt)*Z
S=s0*np.exp(np.column_stack([np.zeros(traj),np.cumsum(logpassos,axis=1)]))
print('Média teórica após um ano:', s0*np.exp(mu), '; mediana:',s0*np.exp(mu-.5*sigma**2))
fig,ax=plt.subplots(figsize=(8,3.5));ax.plot(np.linspace(0,1,passos+1),S.T)
ax.set(xlabel='Anos',ylabel='Preço (R$)',title='Trajetórias hipotéticas')
plt.show()
'''),
M('''## 4. Variáveis antitéticas

Para g(Z)=exp(0,3Z), o benchmark exato é exp(0,3²/2). Um par (Z,-Z) deve ser tratado como uma unidade amostral independente.
'''),
C('''N=20_000
z=np.random.default_rng(400).standard_normal(N)
valor_teorico=np.exp(.3**2/2)
convencional=np.exp(.3*z)
antitetico=.5*(np.exp(.3*z)+np.exp(-.3*z))
print('Referência analítica:',valor_teorico)
print('MC convencional:',convencional.mean(),'EP',convencional.std(ddof=1)/np.sqrt(N))
print('MC antitético: ',antitetico.mean(),'EP',antitetico.std(ddof=1)/np.sqrt(N))
assert abs(antitetico.mean()-valor_teorico)<.003
'''),
M('''## Relatório de interpretação

Registre as versões, a semente, a unidade dos valores, o número de simulações, as hipóteses e o erro-padrão. Explique por que aumentar N não elimina risco de especificação nem a incerteza dos parâmetros.
''')])

notebook('lab25_vpl_estocastico.ipynb',[
M('''# Laboratório 25 — Monte Carlo do VPL em investimento produtivo

**Exemplo sintético:** investimento inicial de R$ 100.000, horizonte de três anos, TMA efetiva de 10% a.a. Receita e custo em R$ por ano. Não há inflação explícita, impostos nem valor residual nesta versão didática.

Cada ano tem receita e custo normalmente distribuídos e correlacionados; pares de anos distintos são **independentes** por hipótese. Nenhum dado real é utilizado.
'''),
C('''import numpy as np
import matplotlib.pyplot as plt
from statistics import NormalDist
print('NumPy:',np.__version__)
I0=100_000.; k=.10; anos=3
mu=np.array([90_000.,42_000.])
sd_R=15_000.;sd_C=8_000.;rho=.25
cov=np.array([[sd_R**2,rho*sd_R*sd_C],[rho*sd_R*sd_C,sd_C**2]])
assert np.all(np.linalg.eigvalsh(cov)>=-1e-10)
print('Matriz covariância em R$²:',cov)
'''),
M('''## 1. Benchmark fechado

A independência intertemporal permite somar variâncias descontadas. Sob normalidade, a probabilidade de VPL negativo pode ser obtida pela CDF da normal.
'''),
C('''d=(1+k)**(-np.arange(1,anos+1))
mu_vpl=-I0+(mu[0]-mu[1])*d.sum()
sd_fluxo=np.sqrt(sd_R**2+sd_C**2-2*rho*sd_R*sd_C)
sd_vpl=sd_fluxo*np.sqrt(np.sum(d*d))
p0=NormalDist(mu=mu_vpl,sigma=sd_vpl).cdf(0)
print(f'E[VPL]=R$ {mu_vpl:,.2f}; DP(VPL)=R$ {sd_vpl:,.2f}; P(VPL<0)={p0:.3%}')
assert abs(mu_vpl-19368.895567)<.01
assert abs(p0-.1870631866)<1e-7
'''),
M('''## 2. Simulação de 500, 5.000 e 50.000 cenários

A matriz das simulações tem forma (cenários, anos, receita/custo). A função abaixo reinicializa o gerador com a mesma semente para cada tamanho; as amostras não são independentes entre tamanhos.
'''),
C('''def simular(N, seed=2026, rho=.25):
    C=np.array([[sd_R**2,rho*sd_R*sd_C],[rho*sd_R*sd_C,sd_C**2]])
    assert np.linalg.eigvalsh(C).min()>-1e-10
    rng=np.random.default_rng(seed)
    pares=rng.multivariate_normal(mu,C,size=(N,anos),check_valid='raise')
    caixa=pares[:,:,0]-pares[:,:,1]
    return -I0+caixa@d

def wilson(booleanos,z=1.959963984540054):
    N=len(booleanos);ph=np.mean(booleanos);den=1+z*z/N
    ctr=(ph+z*z/(2*N))/den
    amp=z*np.sqrt(ph*(1-ph)/N+z*z/(4*N*N))/den
    return ph,max(0,ctr-amp),min(1,ctr+amp)

for N in [500, 5_000, 50_000]:
    v=simular(N,seed=2026)
    ep=v.std(ddof=1)/np.sqrt(N)
    ph,lo,hi=wilson(v<0)
    print(f'N={N:6d}; média=R$ {v.mean():,.2f}; EP=R$ {ep:,.2f}; P(VPL<0)={ph:.2%}; Wilson=({lo:.2%}, {hi:.2%})')
'''),
M('''## 3. Distribuição simulada versus referência analítica

A incerteza representada na distribuição dos VPLs é muito maior que o erro de Monte Carlo da média.
'''),
C('''v=simular(50_000)
fig,ax=plt.subplots(figsize=(8,3.6))
ax.hist(v/1000,bins=55,density=True,alpha=.5)
x=np.linspace(v.min()/1000,v.max()/1000,600)
mu_m=mu_vpl/1000;sd_m=sd_vpl/1000
ax.plot(x,np.exp(-.5*((x-mu_m)/sd_m)**2)/(sd_m*np.sqrt(2*np.pi)),lw=2)
ax.axvline(0,ls='--');ax.set(xlabel='VPL (mil R$)',ylabel='Densidade',title='50.000 VPLs simulados (dados sintéticos)')
plt.show()
assert abs(v.mean()-mu_vpl)<450
assert abs((v<0).mean()-p0)<.015
'''),
M('''## 4. Efeitos da correlação sobre a margem do projeto

Com desvios marginais constantes, correlação positiva entre R e C reduz a variância de R−C. Isto não significa que correlações positivas sempre reduzam risco em outras aplicações.
'''),
C('''for ro in [-.5,.0,.25,.8]:
    x=simular(30_000,seed=300+int((ro+1)*100),rho=ro)
    print(f'rho={ro:+.2f} | DP(VPL)=R$ {x.std(ddof=1):,.0f} | P(VPL<0)={(x<0).mean():.2%}')
'''),
M('''## 5. Quantis, perdas e a pergunta econômica

Para projetos, a chance de VPL negativo não equivale ao VaR de uma carteira negociada. Se for útil definir perda monetária L = −VPL, explique também que L negativa significa criação de valor.
'''),
C('''perdas=-v
def risco_empirico(perdas, alfa):
    x=np.sort(np.asarray(perdas,dtype=float))
    grade=np.arange(1,len(x)+1,dtype=float)/len(x)
    var=x[np.searchsorted(grade,alfa,side='left')]
    massa=len(x)*(1-alfa)
    pesos=np.clip(massa-np.arange(len(x)),0.,1.)/massa
    return float(var),float(np.dot(x[::-1],pesos))
assert np.allclose(risco_empirico(range(1,11),.8),(8.,9.5))
assert risco_empirico([1,2,3],np.nextafter(1.,0.))[1]==3.
var95,es95=risco_empirico(perdas,.95)
print(f'VaR95 para L=-VPL: R$ {var95:,.2f}; ES95: R$ {es95:,.2f}')
print(f'P(VPL<0)={(v<0).mean():.2%}; VPL mediano=R$ {np.median(v):,.2f}')
'''),
M('''## Relatório final e ressalvas

Compare com a solução analítica. Documente a hipótese de normalidade, a independência entre anos, a correlação dentro do ano, os valores hipotéticos, a taxa e a semente. Explique por que fluxo líquido, risco de falência, inflação, tributação e custos de financiamento podem alterar a decisão econômica. Monte Carlo não substitui diligência sobre os dados.
''')])
