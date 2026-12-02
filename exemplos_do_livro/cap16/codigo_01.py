from pathlib import Path
import sys

# Execute este exemplo na raiz do projeto descompactado.
raiz = Path.cwd()
if not (raiz / 'codigo' / 'projetos_integradores.py').exists():
    raise FileNotFoundError('Execute a partir da raiz do projeto')
sys.path.insert(0, str(raiz / 'codigo'))
from projetos_integradores import (
    ler_csv_macro_hipotetico, montar_relatorio_cenario
)
base = raiz / 'dados' / 'macro_hipotetico.csv'
tabela, meta = ler_csv_macro_hipotetico(base)
indicadores = montar_relatorio_cenario(tabela)
print(meta.origem, meta.arquivo_sha256)
print(indicadores)
