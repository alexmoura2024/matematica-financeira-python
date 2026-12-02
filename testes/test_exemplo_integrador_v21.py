"""Reproduz literalmente a importação do exemplo do Cap. 16 a partir da raiz."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def test_exemplo_cap16_da_raiz():
    script = """from pathlib import Path
import sys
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
assert meta.origem
assert len(meta.arquivo_sha256) == 64
assert indicadores
print(meta.origem, meta.arquivo_sha256)
"""
    r = subprocess.run([sys.executable,'-c',script],cwd=ROOT,encoding='utf8',capture_output=True,timeout=25)
    assert r.returncode == 0, r.stdout + r.stderr
