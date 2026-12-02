"""Capítulo 16 — auditoria integrada de decisões financeiras didáticas.

Os exemplos, curvas e taxas são inteiramente hipotéticos. A saída não é
CET regulamentar, cotação ou recomendação. Percentuais / unidades explícitos.
Os motores históricos são preservados; checagens são independentes sempre
que possível. Todas as funções operam offline.
"""
from __future__ import annotations
import csv
import hashlib
import json
import math
from pathlib import Path
from collections.abc import Mapping
from codigo import amortizacao, vpl_investimentos


def _float(x, nome: str, limite=None) -> float:
    if isinstance(x, bool):
        raise ValueError(f'{nome}: valor lógico inválido')
    try: y = float(x)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f'{nome}: exige número finito') from None
    if not math.isfinite(y) or (limite is not None and y < limite):
        raise ValueError(f'{nome}: valor inválido')
    return y


def _importar_motor():
    """Resolve imports absolutos legados do módulo histórico sem copiar fórmulas."""
    import sys
    from pathlib import Path
    dir_codigo = str(Path(__file__).resolve().parents[1] / 'codigo')
    if dir_codigo not in sys.path:
        sys.path.insert(0, dir_codigo)
    from codigo import projetos_integradores
    return projetos_integradores


def auditar_credito(principal=120_000., taxa_mensal=.015, meses=12, tarifa=2_400.) -> dict:
    motor = _importar_motor()
    for chave, val in [('principal',principal),('taxa_mensal',taxa_mensal),('tarifa',tarifa)]:
        _float(val,chave)
    if isinstance(meses, bool) or not isinstance(meses,int) or not 1 <= meses <= 600:
        raise ValueError('meses deve ser inteiro entre 1 e 600')
    r = motor.comparar_credito(principal,taxa_mensal,meses,tarifa)
    saida = {}
    for sistema, z in r.items():
        tabs = z['tabela']
        if len(tabs) != meses: raise AssertionError('quantidade de períodos divergente')
        pagamentos = [float(l['desembolso']) for l in tabs]
        i = float(taxa_mensal)
        saldo = float(principal)
        for t,l in enumerate(tabs,1):
            juros = saldo*i
            if abs(juros-l['juros'])>1e-6 or abs(l['saldo_inicial']-saldo)>1e-6:
                raise AssertionError(f'juros/saldo divergentes no mês {t}')
            if abs(l['juros'] + l['amortizacao'] - l['desembolso'])>1e-6:
                raise AssertionError(f'prestação não reconcilia no mês {t}')
            saldo=l['saldo_final']
        if abs(saldo)>1e-5: raise AssertionError('saldo residual')
        custo=float(z['taxa_implicita_mensal'])
        reconstrucao=sum(p/(1+custo)**t for t,p in enumerate(pagamentos,1))
        if abs(reconstrucao-z['recebido_liquido'])>1e-4:
            raise AssertionError('VP do fluxo líquido não reconcilia')
        saida[sistema]={
            'principal':float(principal),'recebido_liquido':z['recebido_liquido'],
            'primeira_parcela':pagamentos[0],'ultima_parcela':pagamentos[-1],
            'juros_totais':z['resumo']['juros'],
            'custo_implicito_mensal':custo,
            'custo_implicito_anual':math.expm1(12*math.log1p(custo)),
            'vp_parcelas_ao_custo':reconstrucao,
            'quantidade_prestacoes':meses,
            'alerta':'Custo matemático ilustrativo; não substitui CET regulatório',
        }
    return {'cenarios':saida,'diferenca_juros_price_menos_sac':saida['PRICE']['juros_totais']-saida['SAC']['juros_totais'],
            'unidade_taxa':'decimal por mês, parcelas mensais postecipadas',
            'classificacao':'HIPOTETICO'}


def auditar_investimento(investimento=150_000.,giro=20_000.,operacionais=(55_000.,65_000.,80_000.),
                        residual=25_000.,tma=.12,choque_fluxos=.10,tma_alternativa=.14,
                        recuperacao_giro=None) -> dict:
    motor=_importar_motor()
    parametros={x:_float(v,x) for x,v in dict(investimento=investimento,giro=giro,
       residual=residual,tma=tma,choque_fluxos=choque_fluxos,tma_alternativa=tma_alternativa).items()}
    try: ops=[_float(v,'operacional') for v in operacionais]
    except (TypeError,ValueError) as err: raise ValueError('fluxos operacionais inválidos') from err
    if not ops or len(ops)>100: raise ValueError('necessários de 1 a 100 fluxos anuais')
    if not 0<=parametros['choque_fluxos']<=1 or parametros['tma']<=-1 or parametros['tma_alternativa']<=-1:
        raise ValueError('choque em [0,1] e taxas acima de -100%')
    recuperacao=float(giro) if recuperacao_giro is None else _float(recuperacao_giro,'recuperacao_giro',0)
    if parametros['investimento']<0 or parametros['giro']<0 or parametros['residual']<0 or recuperacao>parametros['giro']:
        raise ValueError('investimento/giro/residual não negativos; recuperação limitada ao giro')
    fluxos=[-float(investimento)-float(giro),*ops]
    fluxos[-1]+=float(residual)+recuperacao
    # Motor histórico para reconciliação do cenário com recuperação integral.
    if recuperacao==float(giro):
        z=motor.avaliar_projeto(investimento,giro,ops,residual,tma)
        if max(abs(a-b) for a,b in zip(fluxos,z['fluxos']))>1e-7:
            raise AssertionError('fluxos e motor histórico divergiram')
    def npv(x,r): return math.fsum(v/(1+r)**t for t,v in enumerate(x))
    base=npv(fluxos,float(tma))
    choque=[fluxos[0], *(x*(1-float(choque_fluxos)) for x in ops)]
    choque[-1]+=float(residual)+recuperacao
    return {'fluxos_incrementais':fluxos,'vpl':base,'tma_aa_decimal':float(tma),
            'vpl_tma_alternativa':npv(fluxos,float(tma_alternativa)),
            'tma_alternativa_aa_decimal':float(tma_alternativa),
            'vpl_choque_operacional':npv(choque,float(tma)),
            'fluxos_choque':choque,'choque_operacional_fracao':float(choque_fluxos),
            'recuperacao_giro':recuperacao,'classificacao':'HIPOTETICO',
            'alerta':'VPL positivo não assegura liquidez ou viabilidade operacional'}


def auditar_renda_fixa(inflacao_mensal_pct=(.4,.5,-.1,.3),retorno_nominal_periodo=.02,
                        valor_face=1_000.,prazo_anos=2.,taxas_spot=(.12,.13)) -> dict:
    motor=_importar_motor()
    try: ts=[_float(x,'inflacao_mensal_pct') for x in inflacao_mensal_pct]
    except (TypeError,ValueError) as err: raise ValueError('série de inflação inválida') from err
    try: rs=[_float(x,'taxa_spot') for x in taxas_spot]
    except (TypeError,ValueError) as err: raise ValueError('taxas spot inválidas') from err
    if len(rs)!=2 or not ts: raise ValueError('informe inflação e duas taxas spot')
    infla=motor.inflacao_acumulada(ts)
    nominal=_float(retorno_nominal_periodo,'retorno_nominal_periodo')
    rf=motor.retorno_real(nominal,infla)
    p=[motor.preco_zero_cupom(valor_face,r,prazo_anos) for r in rs]
    return {'inflacao_periodo':infla,'inflacao_soma_simples_pct':sum(ts),
            'retorno_nominal_periodo':nominal,'retorno_real_periodo':rf,
            'precos':p,'variacao_preco':p[1]-p[0],
            'prazo_anos':float(prazo_anos),'taxas_spot_aa_decimal':rs,
            'nota':'DI anual observado no mês não é retorno mensal realizado',
            'classificacao':'HIPOTETICO'}


def auditar_empresa(fluxos_mil_reais=(50.,54.,58.),wacc=.105,g=.035,
                     divida_liquida_mil=120.,acoes=10_000.) -> dict:
    motor=_importar_motor()
    fs=[_float(x,'FCFF') for x in fluxos_mil_reais]
    if not fs: raise ValueError('FCFF não pode ser vazio')
    w=_float(wacc,'WACC');gr=_float(g,'g')
    if w<=gr or w<=-1 or gr<=-1:raise ValueError('Exige WACC>g>-100%')
    r=motor.avaliar_fcff(fs,w,gr,divida_liquida_mil,acoes)
    vt=fs[-1]*(1+gr)/(w-gr)
    vpt=vt/(1+w)**len(fs)
    pv=math.fsum(f/(1+w)**i for i,f in enumerate(fs,1))
    if abs(pv+vpt-r['valor_firma_mil_reais'])>1e-8:
        raise AssertionError('valor da firma divergente')
    return {**r,'valor_presente_fluxos_mil':pv,'valor_presente_terminal_mil':vpt,
            'valor_terminal_tn_mil':vt,'divida_liquida_mil':float(divida_liquida_mil),
            'acoes_unidades':float(acoes),'classificacao':'HIPOTETICO',
            'alerta':'valor estimado não é cotação ou recomendação'}


def auditar_csv_sintetico(arquivo: str | Path) -> dict:
    motor=_importar_motor()
    arquivo=Path(arquivo)
    tabela,meta=motor.ler_csv_macro_hipotetico(arquivo)
    if not 'SINTÉTICA' in meta.origem:raise AssertionError('origem não indica cenário sintético')
    datas=list(tabela['mes'])
    from datetime import date
    for a,b in zip(datas,datas[1:]):
        aa,mm=map(int,a.split('-'));bb,nn=map(int,b.split('-'))
        if (bb*12+nn)-(aa*12+mm)!=1:
            raise ValueError('Meses ausentes ou série não contígua')
    indicadores=motor.montar_relatorio_cenario(tabela)
    return {'origem':meta.origem,'serie':'macro_hipotetico','hash_sha256':meta.arquivo_sha256,
        'periodo_inicio':datas[0],'periodo_fim':datas[-1],
        'qtd_meses':len(tabela),'unidade_ipca':'% por mês',
        'unidade_di':'% efetiva anual hipotética por mês — NÃO acumulável diretamente',
        **indicadores,'alerta':'NÃO são observações oficiais de mercado'}


def relatorio_integrado(arquivo_csv: str | Path) -> dict:
    """Dossiê reproduzível offline, cinco projetos + verificações e limites."""
    a=auditar_credito();b=auditar_investimento();c=auditar_renda_fixa()
    d=auditar_empresa();e=auditar_csv_sintetico(arquivo_csv)
    return {'versao':'V2.3-R18','natureza':'EXEMPLOS HIPOTETICOS — SEM COTACOES REAIS',
      'projetos':{'credito':a,'investimento':b,'renda_fixa':c,'empresa':d,'dados':e},
      'controle':{'cinco_projetos':True,'fontes_identificadas':True,
          'dados_sinteticos_rotulados':True,'decisao':'condicional, depende de hipóteses, liquidez e risco',
          'pendencias':['validacao juridica/CET se uso real','fontes de mercado se uso real',
                        'teste de estresse fora do modelo','revisao humana das decisoes']}}


def exportar_dossie_json(dossie: Mapping, arquivo: str | Path) -> Path:
    if not isinstance(dossie, Mapping) or 'projetos' not in dossie:
        raise ValueError('Dossiê precisa conter projetos')
    arq=Path(arquivo);arq.parent.mkdir(parents=True,exist_ok=True)
    arq.write_text(json.dumps(dossie,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    return arq


def exportar_resumo_csv(dossie: Mapping, arquivo: str | Path) -> Path:
    if not isinstance(dossie, Mapping) or 'projetos' not in dossie:
        raise ValueError('Dossiê precisa conter projetos')
    p=dossie['projetos']
    linhas=[('credito','caixa_liquido',p['credito']['cenarios']['PRICE']['recebido_liquido'],'R$'),
        ('credito','juros_price',p['credito']['cenarios']['PRICE']['juros_totais'],'R$'),
        ('credito','juros_sac',p['credito']['cenarios']['SAC']['juros_totais'],'R$'),
        ('investimento','vpl',p['investimento']['vpl'],'R$'),
        ('renda_fixa','inflacao_acumulada',p['renda_fixa']['inflacao_periodo'],'fração em 4 meses'),
        ('empresa','valor_por_acao',p['empresa']['valor_por_acao_reais'],'R$/ação'),
        ('dados','ipca_sintetico_acumulado',p['dados']['ipca_acumulado'],f"fração em {p['dados']['qtd_meses']} mês(es)")]
    arq=Path(arquivo);arq.parent.mkdir(parents=True,exist_ok=True)
    with arq.open('w',newline='',encoding='utf-8-sig') as f:
        wr=csv.writer(f,delimiter=';');wr.writerow(['projeto','indicador','valor','unidade','natureza'])
        wr.writerows((*li,'SINTETICA' if li[0]=='dados' else 'HIPOTETICO') for li in linhas)
    return arq
