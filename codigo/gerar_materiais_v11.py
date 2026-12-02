from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import nbformat
root=Path(__file__).resolve().parents[1]
fig=root/'figuras'; labs=root/'laboratorios'
for name in ['risco_correlacao_carteira','risco_var_es_cauda','risco_vpl_cenarios']:
    (fig/(name+'.pdf')).unlink(missing_ok=True)
# Figura 1
rho=np.linspace(-1,1,400)
w1,w2,s1,s2=.6,.4,.2,.3
sigma=np.sqrt(w1*w1*s1*s1+w2*w2*s2*s2+2*w1*w2*rho*s1*s2)
f,ax=plt.subplots(figsize=(7.1,3.65))
ax.plot(rho,100*sigma,linewidth=2)
ax.scatter([.2],[100*np.sqrt(.03456)],s=38,zorder=4)
ax.annotate('Exemplo: 18,59%',(.2,18.59),xytext=(.28,14),arrowprops={'arrowstyle':'->'},fontsize=9)
ax.set(xlabel='Correlação entre os dois ativos',ylabel='Volatilidade anual (%)',xlim=(-1,1),title='Diversificação e dependência')
ax.grid(alpha=.25)
f.tight_layout(); f.savefig(fig/'risco_correlacao_carteira.pdf');plt.close(f)
# Figura 2: normal loss density in THOUSANDS
from statistics import NormalDist
z=np.linspace(-45,75,600); mu=-.25; sig=10
pdf=np.exp(-.5*((z-mu)/sig)**2)/(sig*np.sqrt(2*np.pi))
var=16.1985362695; es=20.3771280751
f,ax=plt.subplots(figsize=(7.1,3.6));ax.plot(z,pdf,lw=2)
mask=z>=var;ax.fill_between(z[mask],pdf[mask],alpha=.25)
ax.axvline(var,ls='--',lw=1.7);ax.axvline(es,ls=':',lw=1.7)
ax.annotate('VaR 95%',(var,.018),xytext=(3,.032),arrowprops={'arrowstyle':'->'},fontsize=9)
ax.annotate('ES 95%',(es,.004),xytext=(33,.013),arrowprops={'arrowstyle':'->'},fontsize=9)
ax.set(title='Distribuição normal de perdas (hipótese didática)',xlabel='Perda diária (R$ mil)',ylabel='Densidade')
ax.grid(alpha=.2);f.tight_layout();f.savefig(fig/'risco_var_es_cauda.pdf');plt.close(f)
# Figura 3
r=np.linspace(30,80,240);vpl=-100+(r-10)/1.10+(r-10)/1.10**2
f,ax=plt.subplots(figsize=(7.1,3.55));ax.plot(r,vpl,lw=2);ax.axhline(0,lw=1,ls='--')
for revenue in (48,60,70):
    v=-100+(revenue-10)/1.1+(revenue-10)/1.1**2
    ax.scatter([revenue],[v],s=35)
    ax.annotate(f'{v:.1f}',(revenue,v),xytext=(revenue+1,v+3),fontsize=9)
ax.set(title='Investimento produtivo: VPL e receita anual',xlabel='Receita anual (R$ mil)',ylabel='VPL (R$ mil)');ax.grid(alpha=.2)
f.tight_layout();f.savefig(fig/'risco_vpl_cenarios.pdf');plt.close(f)


def notebook(title,desc,cells):
    b=nbformat.v4.new_notebook()
    b['metadata']={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'},'colab':{'provenance':[]}}
    b['cells']=[nbformat.v4.new_markdown_cell('# '+title+'\n\n'+desc+'\n\nFonte única dos códigos: [repositório oficial](https://github.com/alexmoura2024/matematica-financeira-python).')]
    for kind,content in cells:
        if kind=='md':b['cells'].append(nbformat.v4.new_markdown_cell(content))
        else:b['cells'].append(nbformat.v4.new_code_cell(content))
    return b

lab22=notebook('Laboratório 22 — Retornos, volatilidade e diversificação',
'Dados inteiramente **hipotéticos**. As taxas estão em frações por período; não há consultas à internet. ',[
('md','## 1. Retornos simples e volatilidade amostral\nReconstituímos as definições com `ddof=1`.'),
('code', '''import numpy as np
import matplotlib.pyplot as plt
precos=np.array([100.,110.,99.])
retornos=precos[1:]/precos[:-1]-1
print('Retornos:',retornos,' | acumulado:', np.prod(1+retornos)-1)
assert np.allclose(retornos,[.1,-.1])
ret=np.array([.01,-.02,.03,0.])
media=ret.mean();vol=ret.std(ddof=1)
print(f'Média={media:.4%}, volatilidade amostral={vol:.4%}')
assert np.isclose(vol,np.sqrt(.0013/3))'''),
('md','## 2. Carteira com dois ativos\nA correlação é uma hipótese, não um parâmetro constante na natureza.'),
('code','''w=np.array([.6,.4]);sigma_a=.2;sigma_b=.3;rho=.2
cov=np.array([[sigma_a**2,rho*sigma_a*sigma_b],[rho*sigma_a*sigma_b,sigma_b**2]])
volp=np.sqrt(w@cov@w)
print('Matriz de covariâncias:',cov,'\\nVolatilidade da carteira:',f'{volp:.4%}')
assert np.isclose(volp,.185903200617956)
rhos=np.linspace(-1,1,401)
vp=np.sqrt(w[0]**2*sigma_a**2+w[1]**2*sigma_b**2+2*w[0]*w[1]*sigma_a*sigma_b*rhos)
plt.figure(figsize=(7,4));plt.plot(rhos,vp*100);plt.scatter([rho],[volp*100]);plt.xlabel('Correlação');plt.ylabel('Volatilidade anual (%)');plt.title('Diversificação: correlação e risco');plt.grid(alpha=.2);plt.show()'''),
('md','## 3. Estimativa com retornos multivariados\nNão use dados de diferentes períodos sem alinhá-los por data.'),
('code','''dados_hipoteticos=np.array([[.02,.03],[-.01,0],[.03,-.02],[0,.01],[-.02,.04],[.015,-.01]])
s=np.cov(dados_hipoteticos,rowvar=False,ddof=1)
print('Covariâncias amostrais:',s)
print('Volatilidade do conjunto (mesma unidade dos dados):',np.sqrt(w@s@w))
assert np.all(np.linalg.eigvalsh(s)>=-1e-12)'''),
('md','**Interpretação:** explique a redução do risco associada à correlação. Por que perdas conjuntas durante crises podem superar o que se esperaria pela correlação amostral?')
]);
lab23=notebook('Laboratório 23 — VaR, ES, backtesting e risco de projetos',
'**Conjunto sintético e completamente offline.** Perdas positivas = prejuízos; perdas negativas = ganhos. Os exemplos não implementam exigências prudenciais.',[
('md','## 1. Risco paramétrico sob normalidade'),
('code','''import math
from statistics import NormalDist
import numpy as np
import matplotlib.pyplot as plt
V0=500_000.;mu=.0005;sigma=.02
normal=NormalDist()
def normal_var_es(alpha):
    z=normal.inv_cdf(alpha)
    phi=math.exp(-.5*z*z)/math.sqrt(2*math.pi)
    return V0*(-mu+z*sigma), V0*(-mu+sigma*phi/(1-alpha))
for a in (.95,.99):
    var,es=normal_var_es(a)
    print(f'Confiança {a:.0%}: VaR = R$ {var:,.2f}, ES = R$ {es:,.2f}')
    assert es>=var
assert abs(normal_var_es(.95)[0]-16198.5362695)<.01'''),
('md','## 2. Cauda histórica e quantis discretos\nO ES empírico pondera uma observação parcial quando a massa da cauda não é inteira.'),
('code','''def var_empirico(perdas,alpha):
    x=np.sort(np.asarray(perdas,dtype=float))
    return x[np.searchsorted(np.arange(1,len(x)+1,dtype=float)/len(x),alpha,side="left")]
def es_empirico(perdas,alpha):
    x=np.sort(np.asarray(perdas,dtype=float))[::-1]
    m=len(x)*(1-alpha)
    pesos=np.clip(m-np.arange(len(x)),0,1)/m
    return float(np.dot(x,pesos))
perdas=np.arange(1,21,dtype=float)*1000
print('VaR 90%',var_empirico(perdas,.9),'ES 90%',es_empirico(perdas,.9))
assert var_empirico(perdas,.9)==18000
assert np.isclose(es_empirico(perdas,.9),19500)
perdas2=np.arange(1,11)
assert np.isclose(es_empirico(perdas2,.85), (10+.5*9)/1.5)
assert var_empirico(range(1,51),.14)==7
assert es_empirico([1,2,3],np.nextafter(1.,0.))==3'''),
('md','## 3. Comparação visual normal: perda diária em milhares de reais'),
('code','''z=np.linspace(-45000,75000,700);mu_l=-V0*mu;sig_l=V0*sigma
pdf=np.exp(-.5*((z-mu_l)/sig_l)**2)/(sig_l*math.sqrt(2*math.pi))
var95,es95=normal_var_es(.95)
plt.figure(figsize=(7,4));plt.plot(z/1000,1000*pdf)
plt.fill_between(z[z>=var95]/1000,1000*pdf[z>=var95],alpha=.22)
plt.axvline(var95/1000,ls='--',label=f'VaR 95%: {var95/1000:.1f} mil')
plt.axvline(es95/1000,ls=':',label=f'ES 95%: {es95/1000:.1f} mil')
plt.xlabel('Perda diária (R$ mil)');plt.ylabel('Densidade por R$ mil');plt.title('Cauda hipotética normal');plt.legend();plt.show()'''),
('md','## 4. Verificação simplificada de exceções\nPrevisões devem ser feitas antes de observar a perda. Quatro registros não validam um modelo.'),
('code','''observado=np.array([3.,5.,7.,2.]);previsto=np.array([4.,4.,7.,1.])
exc=observado>previsto
print('Exceções:',exc,'| taxa:',exc.mean())
assert exc.sum()==2'''),
('md','## 5. VPL sob cenários de receita'),
('code','''def vpl(investimento,receitas,custos,taxa):
    return -investimento+sum((r-c)/(1+taxa)**(t+1) for t,(r,c) in enumerate(zip(receitas,custos)))
for receita in (48.,60.,70.):
    print(f'Receita = R$ {receita:.0f} mil/ano | VPL = R$ {vpl(100,[receita]*2,[10]*2,.1):.2f} mil')
cenarios=np.array([-30.,10.,50.]);probabilidades=np.array([.2,.5,.3])
media=probabilidades@cenarios
std=np.sqrt(probabilidades@((cenarios-media)**2))
print('VPL médio probabilístico:',media,'| desvio populacional:',std,'| P(VPL<0):',probabilidades[cenarios<0].sum())
assert np.isclose(media,14) and np.isclose(std,28)'''),
('md','**Autoavaliação:** compare os dois níveis de confiança do VaR e ES, descreva um risco não capturado pela hipótese normal e explique por que uma média de VPL positiva não basta para aprovar o investimento.')
]);
for n,b in [(22,lab22),(23,lab23)]:
    path=labs/('lab22_retornos_carteiras.ipynb' if n==22 else 'lab23_var_es_cenarios.ipynb')
    nbformat.write(b,path)
    print(path.name,len(b.cells),'cells')
