"""Módulo 12 — curva spot, títulos com cupons e sensibilidade auditável.

Todas as taxas em FRAÇÃO efetiva anual, prazos em anos, montantes em moeda
hipotética. Retorna preços TEÓRICOS de pagamentos fixos, nunca PU oficial,
curva de mercado observada, cotação negociável ou recomendação.
Reutiliza o motor original codigo.titulos_curva do livro (mantido intacto).
"""
from __future__ import annotations
import csv
import math
from pathlib import Path
from collections.abc import Mapping, Sequence
from codigo import titulos_curva as motor


def _numero(v, label):
    if isinstance(v,bool):raise ValueError(f'{label}: booleano inválido')
    try:x=float(v)
    except (TypeError, ValueError, OverflowError) as e:raise ValueError(f'{label}: número inválido') from e
    if not math.isfinite(x):raise ValueError(f'{label}: não finito')
    return x


def _taxa(v,label='taxa'):
    x=_numero(v,label)
    if x<=-1:raise ValueError(f'{label}: deve ser > -100%')
    return x


def _fluxos(valores,tempos):
    if isinstance(valores,(str,bytes)) or isinstance(tempos,(str,bytes)):raise ValueError('Fluxos e prazos devem ser sequências')
    try: c=tuple(_numero(x,'fluxo') for x in valores); t=tuple(_numero(x,'prazo') for x in tempos)
    except TypeError as e:raise ValueError('Fluxos e prazos devem ser iteráveis') from e
    if len(c)!=len(t) or not c or any(x<0 for x in c) or not any(x>0 for x in c):raise ValueError('Fluxos não negativos e algum positivo; tamanhos iguais')
    if any(x<=0 for x in t) or any(t[i]<=t[i-1] for i in range(1,len(t))):raise ValueError('Prazos positivos e estritamente crescentes')
    return c,t


def brl(x):
    return 'R$ '+f'{_numero(x,"valor"):,.2f}'.replace(',','|').replace('.',',').replace('|','.')


def auditar_preco(valores,tempos,*,ytm=None,spots=None,quantidade=1):
    """Linha a linha: fator desconto, VP, pesos de VP, soma reconciliada com motor.
    Taxa spot deve existir no vencimento de cada fluxo; zero-cupom é caso limite.
    """
    c,t=_fluxos(valores,tempos)
    if (ytm is None)==(spots is None):raise ValueError('Informe ytm OU spots, nunca ambos')
    q=_numero(quantidade,'quantidade')
    if q<=0:raise ValueError('Quantidade positiva requerida')
    if ytm is not None:
        y=_taxa(ytm,'YTM'); s=(y,)*len(t); modo='YTM_PLANA'
        total_motor=motor.preco_plano(c,t,y)
    else:
        try:s=tuple(_taxa(x,'spot') for x in spots)
        except TypeError as e:raise ValueError('Spots devem ser sequencia') from e
        if len(s)!=len(t):raise ValueError('Uma spot por fluxo')
        modo='CURVA_SPOT';total_motor=motor.preco_spot(c,t,s)
    linhas=[]
    for k,(cf,tk,sk) in enumerate(zip(c,t,s),1):
        fator=motor.fator_desconto(sk,tk)
        vp=cf*fator
        if not math.isfinite(vp):raise ValueError('PV overflow')
        linhas.append({'parcela':k,'tempo_anos':tk,'fluxo':cf,'taxa_spot_aa_decimal':sk,
            'fator_desconto':fator,'valor_presente':vp})
    total=math.fsum(z['valor_presente'] for z in linhas)
    if not math.isclose(total,total_motor,abs_tol=1e-7*max(1,abs(total)),rel_tol=1e-11):
        raise ArithmeticError('Divergência de preços dos motores')
    for z in linhas:z['participacao_vp']=z['valor_presente']/total
    return {'cenario':'HIPOTETICO','modo':modo,'unidade_taxa':'fração efetiva ao ano',
        'tempo':'anos compatíveis com as taxas','quantidade':q,'preco_unitario':total,
        'preco_posicao':q*total,'fluxos_auditados':linhas,'premissas':'fluxos fixos, sem crédito, custos, impostos, opções e spread salvo se modelados explicitamente'}


def auditar_forward(spot_inicio,spot_fim,inicio,fim):
    a=_taxa(spot_inicio,'spot inicial');b=_taxa(spot_fim,'spot final')
    t0=_numero(inicio,'inicio');t1=_numero(fim,'fim')
    if t0<0 or t1<=t0:raise ValueError('Horizontes inválidos')
    f=motor.taxa_forward(a,b,t0,t1)
    d0=motor.fator_desconto(a,t0);d1=motor.fator_desconto(b,t1)
    refeito=d0*(1+f)**(-(t1-t0))
    if not math.isclose(refeito,d1,rel_tol=1e-10,abs_tol=1e-12):raise ArithmeticError('Identidade forward não reconcilia')
    return {'cenario':'HIPOTETICO','forward_aa_decimal':f,'d_inicial':d0,'d_final':d1,
        'd_final_reconstituido':refeito,'residuo':refeito-d1,'advertencia':'forward implícita, não previsão de Selic futura'}


def bootstrap_instrumentos(instrumentos):
    """Bootstrap sequencial em tempos de pagamento compartilhados e conhecidos.
    Cada instrumento: {'tempo': t, 'preco': p, 'fluxos': [(t1,C1),...,(t,F+C)]}.
    Não infere interpolação de prazos ausentes; pressupõe risco e convenção homogêneos.
    """
    try:inst=list(instrumentos)
    except TypeError as e:raise ValueError('Instrumentos devem ser iteráveis') from e
    if not inst:raise ValueError('Informe pelo menos um instrumento')
    fatores={};linhas=[]
    for indice,obj in enumerate(inst,1):
        if not isinstance(obj,Mapping):raise ValueError('Instrumento deve ser dict')
        tm=_numero(obj.get('tempo'),'vencimento'); p=_numero(obj.get('preco'),'preço')
        if tm<=0 or p<=0 or tm in fatores:raise ValueError('Vencimento positivo, único; preço positivo')
        seq=obj.get('fluxos')
        if not isinstance(seq,(list,tuple)) or not seq:raise ValueError('Fluxos devem ser lista não vazia')
        cf=[];tv=[]
        for item in seq:
            if not isinstance(item,(list,tuple)) or len(item)!=2:raise ValueError('Fluxo deve ser (tempo,valor)')
            tv.append(_numero(item[0],'prazo'));cf.append(_numero(item[1],'valor'))
        valores,tempos=_fluxos(cf,tv)
        if not math.isclose(tempos[-1],tm,abs_tol=1e-12):raise ValueError('Último fluxo precisa vencer no prazo do instrumento')
        if valores[-1]<=0:raise ValueError('Pagamento final positivo requerido')
        pv_conhecido=0.
        for tau,valor in zip(tempos[:-1],valores[:-1]):
            if tau not in fatores:raise ValueError(f'Falta preço de zero-cupom no prazo {tau}; sem interpolação arbitrária')
            pv_conhecido+=valor*fatores[tau]
        residual=p-pv_conhecido
        if residual<=0:raise ValueError('Preço residual não positivo; não existe fator de desconto admissível')
        d=residual/valores[-1]
        s=d**(-1/tm)-1
        if not math.isfinite(s) or s<=-1:raise ValueError('Taxa inferida inválida')
        fatores[tm]=d
        reconstituido=pv_conhecido+valores[-1]*d
        linhas.append({'ordem':indice,'vencimento_anos':tm,'preco_observado_hipotetico':p,
            'fator_desconto':d,'spot_aa_decimal':s,'preco_reconstituido':reconstituido,
            'residuo':reconstituido-p})
    return {'cenario':'HIPOTETICO','instrumentos':linhas,'fatores':fatores,
        'advertencia':'sem curva de mercado real, crédito, bid-ask, opções, feriados ou interpolação de vértices ausentes'}


def resolver_ytm(valores,tempos,preco,*,tol=1e-11,iteracoes=260):
    """YTM única para recebimentos positivos; raízes de fluxos negativos não cobertas."""
    c,t=_fluxos(valores,tempos); p=_numero(preco,'preço')
    if p<=0:raise ValueError('Preço positivo')
    tol=_numero(tol,'tolerância');
    if tol<=0 or isinstance(iteracoes,bool) or not isinstance(iteracoes,int) or iteracoes<10:raise ValueError('tolerância e iterações inválidas')
    lo=-0.999;hi=1.
    for _ in range(55):
        if motor.preco_plano(c,t,hi)<p:break
        hi=2*(hi+1)-1
    else:raise ValueError('Não foi possível achar limite superior')
    if motor.preco_plano(c,t,lo)<p:raise ValueError('Preço maior que o suportado pelo intervalo de taxa > -99,9%')
    for k in range(iteracoes):
        mid=(hi+lo)/2
        atual=motor.preco_plano(c,t,mid)
        if abs(atual-p)<=tol*max(1,p) or (hi-lo)<tol*max(1,abs(mid)):
            return {'ytm_aa_decimal':mid,'preco_alvo':p,'preco_reconstituido':atual,'residuo':atual-p,'iteracoes':k+1}
        if atual>p:lo=mid
        else:hi=mid
    raise ArithmeticError('YTM não convergiu')


def auditar_risco(valores,tempos,ytm,*,choque_bp=100,quantidade=1):
    c,t=_fluxos(valores,tempos);y=_taxa(ytm,'YTM'); q=_numero(quantidade,'quantidade')
    if q<=0:raise ValueError('Quantidade positiva')
    bp=_numero(choque_bp,'choque_bp'); delta=bp/10000
    if y+delta<=-1:raise ValueError('Choque rompe domínio da taxa')
    p=motor.preco_plano(c,t,y)
    dm,mod,conv=motor.duration_convexidade(c,t,y)
    novo=motor.preco_plano(c,t,y+delta)
    exact=novo/p-1
    linear=-mod*delta;quad=linear+.5*conv*delta**2
    return {'cenario':'HIPOTETICO','preco_unitario':p,'preco_reavaliado':novo,
        'duration_macaulay_anos':dm,'duration_modificada_anos':mod,
        'convexidade_anos2':conv,'dv01_unitario_reais_bp':motor.dv01(c,t,y),
        'dv01_posicao_reais_bp':q*motor.dv01(c,t,y),'choque_bp':bp,
        'variacao_exata':exact,'variacao_linear':linear,'variacao_quadratica':quad,
        'erro_linear_abs':abs(linear-exact),'erro_quadratico_abs':abs(quad-exact),
        'premissas':'YTM efetiva anual, mudança uniforme, fluxos fixos, sem opcionalidade'}


def choque_spot_por_vertice(valores,tempos,spots,*,vertice,choque_bp):
    c,t=_fluxos(valores,tempos)
    if isinstance(spots,(str,bytes)):raise ValueError('Spots inválidas')
    try:s=[_taxa(a,'spot') for a in spots]
    except TypeError as e:raise ValueError('Spots inválidas') from e
    if len(s)!=len(t):raise ValueError('Uma spot por fluxo')
    indice=next((i for i,tau in enumerate(t) if math.isclose(tau,_numero(vertice,'vértice'),abs_tol=1e-12)),None)
    if indice is None:raise ValueError('O vértice não está nos vencimentos: não fazemos interpolação')
    bp=_numero(choque_bp,'choque_bp'); alt=s.copy();alt[indice]+=bp/10000
    if alt[indice]<=-1:raise ValueError('Choque de spot inválido')
    base=auditar_preco(c,t,spots=s); novo=auditar_preco(c,t,spots=alt)
    return {'cenario':'HIPOTETICO','vertice_anos':t[indice],'choque_bp':bp,
        'preco_base':base['preco_unitario'],'preco_choque':novo['preco_unitario'],
        'impacto_monetario_por_unidade':novo['preco_unitario']-base['preco_unitario'],
        'premissas':'mudança em um vértice, outros mantidos; sem interpolação'}


def tabela_cenarios(valores,tempos,ytm,*,choques_bp=(-200,-100,0,100,200)):
    c,t=_fluxos(valores,tempos); y=_taxa(ytm,'YTM')
    return [{**auditar_risco(c,t,y,choque_bp=ch),'cenario_label':f'{ch:+g} bp'} for ch in choques_bp]


def exportar_csv(linhas,caminho):
    seq=list(linhas)
    if not seq or not all(isinstance(z,Mapping) for z in seq):raise ValueError('Registros inválidos')
    campos=list(dict.fromkeys(k for z in seq for k in z.keys()))
    p=Path(caminho);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=campos);w.writeheader();w.writerows(seq)
    return p


def grafico_cenarios(linhas,caminho):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    seq=list(linhas)
    if not seq or any('choque_bp' not in x or 'preco_reavaliado' not in x for x in seq):raise ValueError('Cenários inválidos')
    fig,ax=plt.subplots(figsize=(7,4))
    ax.plot([x['choque_bp'] for x in seq],[x['preco_reavaliado'] for x in seq],marker='o')
    ax.set(xlabel='Choque paralelo na YTM (pontos-base)',ylabel='Preço teórico por título (R$)',title='Renda fixa: preço e curva de juros (hipotético)')
    ax.grid(alpha=.2)
    p=Path(caminho);p.parent.mkdir(parents=True,exist_ok=True)
    fig.tight_layout();fig.savefig(p,dpi=155);plt.close(fig)
    return p
