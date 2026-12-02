# Codigo 16B: dossie auditavel em CSV e JSON.
# Execute na raiz do projeto; nao ha coleta online.
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from plataforma_financeira import (
    relatorio_integrado, exportar_dossie_json,
    exportar_resumo_csv,
)
fonte = Path('dados/macro_hipotetico.csv')
if not fonte.is_file():
    raise FileNotFoundError('CSV sintetico nao encontrado')
dossie = relatorio_integrado(fonte)
saida = Path('resultados_cap16')
saida.mkdir(exist_ok=True)
exportar_dossie_json(dossie, saida/'auditoria.json')
exportar_resumo_csv(dossie, saida/'indicadores.csv')
print('Origem:', dossie['projetos']['dados']['origem'])
print('Hash:', dossie['projetos']['dados']['hash_sha256'])
print('Gerados: auditoria.json e indicadores.csv')
