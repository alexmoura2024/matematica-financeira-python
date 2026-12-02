# Codigo 12B: executar na pasta raiz do ZIP.
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from plataforma_financeira.cap12 import (
    auditar_preco, auditar_risco, tabela_cenarios,
    exportar_csv, grafico_cenarios, brl)
fluxos, tempos = [70,70,1070], [1,2,3]
p = auditar_preco(fluxos, tempos, ytm=.11)
r = auditar_risco(fluxos, tempos, .11,
                  choque_bp=100, quantidade=500)
print('Preco:', brl(p['preco_unitario']))
print('Duration mod.:', round(r['duration_modificada_anos'],5))
print('DV01 (500 titulos):', brl(r['dv01_posicao_reais_bp']))
linhas = tabela_cenarios(fluxos, tempos, .11)
exportar_csv(linhas, 'cap12_cenarios.csv')
grafico_cenarios(linhas, 'cap12_cenarios.png')
