"""Módulo 11 — comparador didático e auditável de renda fixa.

As taxas financeiras são frações decimais, salvo séries SGS de CDI diário
explicitamente identificadas como PONTOS PERCENTUAIS POR DIA. Todos os
cenários deste módulo são hipotéticos; nenhuma saída é uma cotação, ordem de
compra, marcação oficial ou cálculo tributário/garantia regulamentar.

Os motores originais de 'codigo.renda_fixa' e os módulos 4, 6, 9 são
reutilizados (sem criar implementação financeira concorrente).
"""
from __future__ import annotations
from collections.abc import Mapping, Sequence
import csv
import json
import math
from pathlib import Path
from datetime import datetime, timezone
from codigo.renda_fixa import (
    taxa_periodo_du, preco_zero_cupom, fator_di_anual,
    fator_di_percentuais_diarios, taxa_nominal_ipca_mais,
    taxa_real_exata, valor_liquido_aliquota_exemplo,
)
from codigo.dados_renda_fixa import SERIES, consultar
from .cap06 import inflacao_acumulada


def numero(x, nome: str) -> float:
    if isinstance(x, bool):
        raise ValueError(f'{nome}: booleano inválido')
    try:
        z = float(x)
    except (TypeError, ValueError, OverflowError) as e:
        raise ValueError(f'{nome}: deve ser número') from e
    if not math.isfinite(z):
        raise ValueError(f'{nome}: número não finito')
    return z


def taxa(x, nome='taxa') -> float:
    x = numero(x,nome)
    if x <= -1:
        raise ValueError(f'{nome}: deve ser > -100%')
    return x


def du(valor):
    if isinstance(valor, bool) or not isinstance(valor,int) or valor < 0:
        raise ValueError('Prazo deve ser inteiro não negativo em dias úteis')
    return valor


def dinheiro(x,nome='capital',zero=False):
    v=numero(x,nome)
    if v < 0 or (not zero and v == 0):
        raise ValueError(f'{nome}: valor deve ser positivo')
    return v


def aliquota_simulada(x):
    a=numero(x,'alíquota hipotética')
    if not 0 <= a <= 1:
        raise ValueError('Alíquota hipotética fora de [0,1]')
    return a


def brl(x):
    return 'R$ ' + f'{numero(x,"valor"):,.2f}'.replace(',','|').replace('.',',').replace('|','.')


def prefixado(*,capital:float,taxa_aa:float,prazo_du:int,
              dias_decorridos:int|None=None,taxa_mercado_aa:float|None=None,
              imposto_hipotetico:float=0.,tarifa:float=0.) -> dict:
    """Compra no valor de referência capital e venda teórica após dias_decorridos.

    Valor de face é produzido pela remuneração CONTRATUAL até o vencimento.
    Na venda, preço residual é VP do MESMO pagamento futuro à taxa de
    mercado fornecida. Sem prêmio, spread, custos e tributos reais.
    """
    c=dinheiro(capital)
    i=taxa(taxa_aa,'taxa anual contratual')
    n=du(prazo_du)
    t=n if dias_decorridos is None else du(dias_decorridos)
    if t>n:raise ValueError('Venda depois do vencimento')
    if t<n and taxa_mercado_aa is None:
        raise ValueError('Venda antecipada exige taxa de mercado explícita')
    y=i if taxa_mercado_aa is None else taxa(taxa_mercado_aa,'taxa mercado')
    a=aliquota_simulada(imposto_hipotetico)
    f=dinheiro(tarifa,'tarifa hipotética',zero=True)
    valor_face=c*(1+taxa_periodo_du(i,n))
    venda=preco_zero_cupom(valor_face,y,n-t)
    bruto=venda-c
    liquido=valor_liquido_aliquota_exemplo(c,bruto/c,a)-f
    return {'tipo':'prefixado_zero_cupom_didatico','cenario':'HIPOTETICO',
       'capital':c,'taxa_contratual_aa':i,'taxa_mercado_aa':y,
       'prazo_du':n,'dias_decorridos':t,'valor_face':valor_face,
       'preco_saida_bruto':venda,'caixa_saida_liquido':liquido,
       'rendimento_bruto':bruto,'ganho_liquido':liquido-c,
       'retorno_liquido_periodo':liquido/c-1,
       'premissas':'zero cupom, base 252, taxa efetiva anual; imposto e tarifa apenas didáticos'}


def di(*,capital:float,taxas:Sequence[float],percentual_di:float=1.,
       unidade:str='anual_decimal', imposto_hipotetico:float=0., tarifa:float=0.) -> dict:
    """Produto diário de fatores com unidade declarada e trilha auditável."""
    c=dinheiro(capital)
    p=numero(percentual_di,'múltiplo do DI')
    if p<0:raise ValueError('Múltiplo de DI negativo')
    a=aliquota_simulada(imposto_hipotetico)
    f=dinheiro(tarifa,'tarifa hipotética',zero=True)
    if unidade not in ('anual_decimal','sgs12_percentual_diario'):
        raise ValueError('Unidade inválida: escolha anual_decimal ou sgs12_percentual_diario')
    seq=list(taxas)
    if not seq: raise ValueError('Informe ao menos um dia útil de DI')
    fator=1.0
    linhas=[]
    for t,tx in enumerate(seq,1):
        val=numero(tx,'Taxa DI')
        if unidade=='anual_decimal':
            taxa(val,'Taxa DI anual')
            incremento=math.expm1(math.log1p(val)/252)
        else:
            incremento=val/100.0 # SGS12 expresso em porcentagem diária
        f_d=1+p*incremento
        if not math.isfinite(f_d) or f_d<=0: raise ValueError('Fator DI diário inválido')
        fator*=f_d
        if not math.isfinite(fator):raise ValueError('Acúmulo numérico inválido')
        linhas.append({'du':t,'taxa_entrada':val,'unidade':unidade,
            'incremento_referencia':incremento,'multiplo_di':p,
            'fator_diario':f_d,'fator_acumulado':fator,'saldo_bruto':c*fator})
    # Reconciliação com implementação histórica; tolerância explícita.
    historico=(fator_di_anual(seq,p) if unidade=='anual_decimal'
               else fator_di_percentuais_diarios(seq,p))
    if not math.isclose(fator,historico,rel_tol=1e-10,abs_tol=1e-12):
        raise ArithmeticError('Fator divergente do motor original')
    bruto=c*historico
    liquido=valor_liquido_aliquota_exemplo(c,historico-1,a)-f
    return {'tipo':'di_indexado_didatico','cenario':'HIPOTETICO',
        'capital':c,'du':len(seq),'unidade':unidade,'multiplo_di':p,
        'fator':historico,'valor_final_bruto':bruto,'valor_final_liquido':liquido,
        'rendimento_bruto':bruto-c,'retorno_liquido_periodo':liquido/c-1,
        'trilha':linhas,'premissas':'fator por dia útil, dados fornecidos; tributos didáticos'}


def ipca_mais(*,capital:float,inflacoes_mensais:Sequence[float],
               taxa_real_mensal:float,imposto_hipotetico:float=0.,tarifa:float=0.) ->dict:
    """Simula fatores mensais efetivos sem defasagem ou regras de VNA oficiais."""
    c=dinheiro(capital)
    reais=taxa(taxa_real_mensal,'taxa real mensal')
    inflacoes=list(inflacoes_mensais)
    if not inflacoes:raise ValueError('Série mensal vazia')
    a=aliquota_simulada(imposto_hipotetico)
    f=dinheiro(tarifa,'tarifa hipotética',zero=True)
    fatores=[]
    for x in inflacoes:
        pi=taxa(x,'inflação mensal')
        fatores.append(1+taxa_nominal_ipca_mais(pi,reais))
    fator=math.prod(fatores)
    pi_acum=inflacao_acumulada(inflacoes) # reuso do módulo 6
    esperado=(1+pi_acum)*((1+reais)**len(inflacoes))
    if not math.isclose(fator,esperado,rel_tol=1e-10,abs_tol=1e-12):
        raise ArithmeticError('Acúmulo IPCA+ não reconciliado')
    final_bruto=c*fator
    final_liquido=valor_liquido_aliquota_exemplo(c,fator-1,a)-f
    return {'tipo':'ipca_mais_didatico','cenario':'HIPOTETICO',
        'capital':c,'meses':len(inflacoes),'inflacao_acumulada':pi_acum,
        'taxa_real_mensal':reais,'fator':fator,'valor_final_bruto':final_bruto,
        'valor_final_liquido':final_liquido,'retorno_real_liquido_periodo':
        taxa_real_exata(final_liquido/c-1,pi_acum),
        'premissas':'sem defasagem IPCA, VNA, cupons, custos e regras de emissão; simplificação didática'}


def comparar_126du(*,capital:float=10_000.,taxa_prefixada_aa:float=.12,
                    di_anual_aa:float=.12,percentual_di:float=1.05,
                    du_intervalo:int=126,inflacoes_periodo:Sequence[float]=(.02,.05)) ->list[dict]:
    """Compara fluxos de dois produtos didáticos com mesmo período/base."""
    n=du(du_intervalo)
    if n==0:raise ValueError('Comparação requer pelo menos 1 dia útil')
    c=dinheiro(capital)
    pref=prefixado(capital=c,taxa_aa=taxa_prefixada_aa,prazo_du=n)
    referencia=di(capital=c,taxas=[di_anual_aa]*n,percentual_di=percentual_di)
    linhas=[]
    for pi0 in inflacoes_periodo:
        pi=taxa(pi0,'inflação no período')
        for nome,valor in (('Prefixado',pref['caixa_saida_liquido']),
                           (f'{percentual_di:.0%} do DI',referencia['valor_final_liquido'])):
            retorno_nom=valor/c-1
            linhas.append({'produto':nome,'cenario':'HIPOTETICO','capital':c,
                'du':n,'inflacao_periodo':pi,'valor_final_bruto':valor,
                'retorno_nominal_periodo':retorno_nom,
                'retorno_real_periodo':taxa_real_exata(retorno_nom,pi)})
    return linhas


def exportar_csv(linhas:Sequence[Mapping],destino:str|Path)->Path:
    if not linhas: raise ValueError('Nada para exportar')
    caminho=Path(destino)
    caminho.parent.mkdir(parents=True,exist_ok=True)
    campos=list(linhas[0].keys())
    if any(set(x)!=set(campos) for x in linhas):raise ValueError('Colunas inconsistentes')
    with caminho.open('w',newline='',encoding='utf-8-sig') as arq:
        w=csv.DictWriter(arq,fieldnames=campos,delimiter=';')
        w.writeheader();w.writerows(linhas)
    return caminho


def grafico_cenarios(linhas:Sequence[Mapping],destino:str|Path):
    """Gráfico estático de cenários já calculados, sem conexão externa."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    labels=[f"{x['produto']} | inflação {x['inflacao_periodo']:.0%}" for x in linhas]
    valores=[100*x['retorno_real_periodo'] for x in linhas]
    fig,ax=plt.subplots(figsize=(9,4.4))
    ax.bar(range(len(labels)),valores)
    ax.axhline(0,color='gray',lw=.8)
    ax.set_xticks(range(len(labels)),labels,rotation=15,ha='right')
    ax.set_ylabel('Retorno real no período (%)')
    ax.set_title('Cenários hipotéticos — não são cotações')
    fig.tight_layout();p=Path(destino);p.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(p,dpi=160);plt.close(fig)
    return p


def importar_cache_sgs_auditado(nome:str,inicio:str,fim:str,cache_dir:str|Path):
    """Só aceita cache oficial COM metadados; nunca substitui por simulado.

    Consultas on-line permanecem no conector histórico, com opt-in explícito.
    """
    if nome not in SERIES:raise ValueError('Série SGS desconhecida')
    inicio_dt=datetime.strptime(inicio,'%d/%m/%Y').date()
    fim_dt=datetime.strptime(fim,'%d/%m/%Y').date()
    if inicio_dt>fim_dt:raise ValueError('Período invertido')
    p=Path(cache_dir)
    stem=f"sgs_{SERIES[nome]['codigo']}_{inicio.replace('/','-')}_{fim.replace('/','-')}"
    meta_path=p/f'{stem}.json'
    if not meta_path.is_file() or not (p/f'{stem}.csv').is_file():
        raise FileNotFoundError('Cache SGS e metadados de coleta são obrigatórios')
    meta=json.loads(meta_path.read_text(encoding='utf-8'))
    expected=SERIES[nome]
    # R19-DATA-001: o host correto não basta; o identificador SGS deve coincidir.
    expected_url=f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{expected['codigo']}/dados"
    # R19-DATA-002: exigir carimbo ISO 8601 timezone-aware UTC (não texto arbitrário).
    coletado=meta.get('coletado_em_utc')
    try:
        instante=datetime.fromisoformat(coletado) if isinstance(coletado,str) else None
    except ValueError:
        instante=None
    coleta_utc_valida=(instante is not None and instante.tzinfo is not None
        and instante.utcoffset() is not None
        and instante.utcoffset().total_seconds()==0)
    # R19-DATA-003: não aceitar previsão ou dado sintético como série observada.
    # Preservar compatibilidade de caches históricos sem campo natureza: ausência
    # NÃO constitui prova de autenticidade, somente classificação não declarada.
    natureza=meta.get('natureza')
    natureza_valida=(natureza is None or natureza in ('OBSERVADO','PUBLICO_OBSERVADO'))
    if (meta.get('fonte')!='Banco Central do Brasil, SGS' or
        meta.get('codigo')!=expected['codigo'] or
        meta.get('unidade')!=expected['unidade'] or
        meta.get('inicio')!=inicio or meta.get('fim')!=fim or
        not coleta_utc_valida or meta.get('url_base')!=expected_url or
        not natureza_valida):
        raise ValueError('Metadados SGS inválidos, ausentes ou incompatíveis')
    dados=consultar(nome,inicio,fim,modo_online=False,cache_dir=p)
    if dados.empty:raise ValueError('Cache SGS vazio')
    import pandas as pd
    datas=pd.to_datetime(dados['data'],errors='raise')
    if datas.isna().any() or datas.duplicated().any():
        raise ValueError('Datas inválidas/duplicadas no cache')
    if datas.dt.date.min()<inicio_dt or datas.dt.date.max()>fim_dt:
        raise ValueError('Cache contém datas fora do período declarado')
    if 'taxa_pct' not in dados.columns:raise ValueError('Campo taxa_pct ausente')
    vals=[numero(x,'taxa_pct SGS') for x in dados['taxa_pct']]
    if any(v<=-100 for v in vals):raise ValueError('Percentual diário inválido')
    return dados,meta
