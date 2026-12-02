# Codigo 16A: quatro projetos, premissas HIPOTETICAS.
# Execute na raiz da pasta do projeto descompactado.
from pathlib import Path
if not Path('plataforma_financeira').is_dir():
    raise FileNotFoundError('Abra a raiz do projeto')
import sys
sys.path.insert(0, str(Path.cwd()))
from plataforma_financeira import (
    auditar_credito_integrador,
    auditar_investimento_integrador,
    auditar_renda_fixa_integrador,
    auditar_empresa_integrador,
)
a = auditar_credito_integrador()
b = auditar_investimento_integrador()
c = auditar_renda_fixa_integrador()
d = auditar_empresa_integrador()
print('Price - juros R$:', round(a['cenarios']['PRICE']['juros_totais'], 2))
print('Projeto - VPL R$:', round(b['vpl'], 2))
print('Inflacao de quatro meses (%):', round(100*c['inflacao_periodo'], 4))
print('Empresa - R$/acao:', round(d['valor_por_acao_reais'], 2))
