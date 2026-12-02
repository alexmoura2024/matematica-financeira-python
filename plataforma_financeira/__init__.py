"""Módulos incrementais da Plataforma de Matemática Financeira (livro)."""
from .cap01 import (FluxoCaixa, valor_futuro, valor_presente, taxa_implicita,
                    prazo_implicito, valor_presente_liquido, desenhar_fluxo,
                    exportar_fluxos_csv)

__all__ = ['FluxoCaixa', 'valor_futuro', 'valor_presente', 'taxa_implicita',
           'prazo_implicito', 'valor_presente_liquido', 'desenhar_fluxo',
           'exportar_fluxos_csv']

# Módulo 2 (sem substituir o solucionador de VF/VP/i/n do Capítulo 1).
from .cap02 import (montante as montante_regime,
                    comparar as comparar_regimes,
                    tabela_capitalizacao, taxa_implicita as taxa_regime_implicita,
                    taxa_efetiva_anual, exportar_tabela_csv,
                    grafico_comparativo)
__all__ += ['montante_regime', 'comparar_regimes', 'tabela_capitalizacao',
            'taxa_regime_implicita', 'taxa_efetiva_anual', 'exportar_tabela_csv',
            'grafico_comparativo']

# Módulo 3: conversões, taxas nominais/efetivas e comparação de propostas.
from .cap03 import (equivalente as taxa_equivalente, proporcional as taxa_proporcional,
    nominal_anual_para_efetiva, efetiva_para_nominal_anual,
    continua_para_efetiva, efetiva_anual_para_continua, prazo_fracionario,
    custo_pagamento_unico, comparar_investimentos, exportar_comparacao_csv, grafico_frequencia)
__all__ += ['taxa_equivalente','taxa_proporcional','nominal_anual_para_efetiva',
    'efetiva_para_nominal_anual','continua_para_efetiva','efetiva_anual_para_continua',
    'prazo_fracionario','custo_pagamento_unico','comparar_investimentos',
    'exportar_comparacao_csv','grafico_frequencia']

# Módulo 4: datas, contagem contratual e Taxa DI (simulações didáticas).
from .cap04 import (dias_corridos as dias_corridos_financeiros,
    dias_30e_360, dias_uteis as dias_uteis_financeiros,
    fracao_ano as fracao_ano_financeira, montante_calendario,
    montante_252, fator_di as fator_di_didatico,
    acumular_serie_di, exportar_csv as exportar_serie_di_csv, grafico_convencoes)
__all__ += ['dias_corridos_financeiros','dias_30e_360','dias_uteis_financeiros',
    'fracao_ano_financeira','montante_calendario','montante_252',
    'fator_di_didatico','acumular_serie_di','exportar_serie_di_csv', 'grafico_convencoes']

# Módulo 5: descontos, recebíveis e comparação condicional de propostas.
from .cap05 import (valor_atual as vp_desconto, simular_antecipacao,
    comparar_propostas as comparar_recebiveis, valor_presente_carteira,
    taxa_anual_fluxos, exportar_comparacao_csv, grafico_propostas)
__all__ += ["vp_desconto", "simular_antecipacao", "comparar_recebiveis",
    "valor_presente_carteira", "taxa_anual_fluxos",
    "exportar_comparacao_csv", "grafico_propostas"]

# Módulo 7 — rendas, prestações, carência, taxa implícita e exportação.
from .cap07 import (fator_vp as fator_vp_renda, fator_vf as fator_vf_renda,
    calendario_uniforme, avaliar_fluxos as avaliar_renda,
    vp_uniforme as vp_renda, prestacao as calcular_prestacao,
    vp_crescente as vp_renda_crescente, vp_perpetuidade,
    taxa_implicita_uniforme as taxa_implicita_renda, resumo_uniforme,
    exportar_csv as exportar_renda_csv, grafico_cronograma)
__all__ += ['fator_vp_renda','fator_vf_renda','calendario_uniforme',
    'avaliar_renda','vp_renda','calcular_prestacao','vp_renda_crescente',
    'vp_perpetuidade','taxa_implicita_renda','resumo_uniforme',
    'exportar_renda_csv','grafico_cronograma']

# Módulo 8 — cronogramas auditáveis SAC, Price, extras e custo implícito.
from .cap08 import (simular as simular_financiamento, auditar_cronograma,
                    comparar_cenarios as comparar_financiamentos,
                    exportar_csv as exportar_financiamentos_csv,
                    grafico_comparativo as grafico_financiamentos)
__all__ += ['simular_financiamento','auditar_cronograma','comparar_financiamentos',
            'exportar_financiamentos_csv','grafico_financiamentos']

# Módulo 9 — VPL com reconciliação de motores, cenários e fluxos incrementais.
from .cap09 import (auditar_vpl, auditar_taxas_variaveis, comparar_projetos,
    analisar_sensibilidade, cenarios_ponderados, comparar_vae,
    exportar_csv as exportar_vpl_csv, grafico_vpl, brl as brl_vpl)
__all__ += ['auditar_vpl','auditar_taxas_variaveis','comparar_projetos',
    'analisar_sensibilidade','cenarios_ponderados','comparar_vae',
    'exportar_vpl_csv','grafico_vpl','brl_vpl']

# Módulo 10 — raízes candidatas, TIRM, datas irregulares e decisão por VPL.
from .cap10 import (auditar_tir, bissecao_verificada, comparar_projetos_tir,
    auditar_tirm, auditar_tir_datas, curva_vpl as curva_tir_vpl,
    exportar_csv as exportar_tir_csv, grafico_tir)
__all__ += ['auditar_tir','bissecao_verificada','comparar_projetos_tir',
    'auditar_tirm','auditar_tir_datas','curva_tir_vpl','exportar_tir_csv','grafico_tir']

# Módulo 11 — renda fixa, indexadores, preços e auditoria de unidades/SGS.
from .cap11 import (prefixado as simular_prefixado_rf, di as simular_di_rf,
    ipca_mais as simular_ipca_mais_rf, comparar_126du as comparar_rf_126du,
    exportar_csv as exportar_rf_csv, grafico_cenarios as grafico_rf,
    importar_cache_sgs_auditado)
__all__ += ['simular_prefixado_rf','simular_di_rf','simular_ipca_mais_rf',
    'comparar_rf_126du','exportar_rf_csv','grafico_rf','importar_cache_sgs_auditado']

# Módulo 12 — precificação por YTM/spot, bootstrap, forward, duration, DV01.
from .cap12 import (auditar_preco as auditar_preco_titulo, auditar_forward,
    bootstrap_instrumentos, resolver_ytm, auditar_risco as auditar_risco_titulo,
    choque_spot_por_vertice, tabela_cenarios as cenarios_titulo,
    exportar_csv as exportar_titulos_csv, grafico_cenarios as grafico_titulos)
__all__ += ['auditar_preco_titulo', 'auditar_forward', 'bootstrap_instrumentos',
    'resolver_ytm', 'auditar_risco_titulo', 'choque_spot_por_vertice',
    'cenarios_titulo', 'exportar_titulos_csv', 'grafico_titulos']

# Módulo 13 — Valuation hipotético e auditável (dividendos, FCFF, FCFE, WACC).
from .cap13 import (auditar_gordon, auditar_duas_fases, auditar_fcff,
    auditar_fcfe, auditar_wacc, auditar_empresa, auditar_equity_fcfe,
    matriz_sensibilidade, verificar_coerencia, exportar_csv as exportar_valuation_csv,
    grafico_sensibilidade as grafico_valuation)
__all__ += ['auditar_gordon','auditar_duas_fases','auditar_fcff','auditar_fcfe',
    'auditar_wacc','auditar_empresa','auditar_equity_fcfe','matriz_sensibilidade',
    'verificar_coerencia','exportar_valuation_csv','grafico_valuation']

# Módulo 14 — risco financeiro, distribuições de perdas e cenários (hipóteses didáticas).
from .cap14 import (auditar_retornos as auditar_retornos_risco,
    auditar_carteira as auditar_carteira_risco, estresse_correlacao,
    auditar_cauda_historica, auditar_risco_normal, comparar_metodos,
    auditar_backtest, auditar_cenarios as auditar_cenarios_risco,
    sensibilidade_projeto as sensibilidade_projeto_risco,
    exportar_csv as exportar_risco_csv, grafico_risco)
__all__ += ['auditar_retornos_risco','auditar_carteira_risco',
    'estresse_correlacao','auditar_cauda_historica','auditar_risco_normal',
    'comparar_metodos','auditar_backtest','auditar_cenarios_risco',
    'sensibilidade_projeto_risco','exportar_risco_csv','grafico_risco']

# Módulo 15 — Monte Carlo, IC condicional e controle de reprodutibilidade.
from .cap15 import (relatorio_projeto as relatorio_mc_projeto, estudo_convergencia as estudo_mc_convergencia,
    sensibilidade_correlacao as sensibilidade_mc_correlacao, relatorio_gbm as relatorio_mc_gbm,
    comparar_antiteticas as comparar_mc_antiteticas, exportar_csv as exportar_mc_csv,
    grafico_convergencia as grafico_mc_convergencia)
__all__ += ['relatorio_mc_projeto','estudo_mc_convergencia','sensibilidade_mc_correlacao',
    'relatorio_mc_gbm','comparar_mc_antiteticas','exportar_mc_csv','grafico_mc_convergencia']

# Módulo 16 — dossiê integrador com rastreabilidade de dados sintéticos.
from .cap16 import (auditar_credito as auditar_credito_integrador,
    auditar_investimento as auditar_investimento_integrador,
    auditar_renda_fixa as auditar_renda_fixa_integrador,
    auditar_empresa as auditar_empresa_integrador,
    auditar_csv_sintetico, relatorio_integrado,
    exportar_dossie_json, exportar_resumo_csv)
__all__ += ['auditar_credito_integrador','auditar_investimento_integrador',
    'auditar_renda_fixa_integrador','auditar_empresa_integrador',
    'auditar_csv_sintetico','relatorio_integrado','exportar_dossie_json',
    'exportar_resumo_csv']
