# Codigo 14B: execute na pasta raiz do ZIP cumulativo.
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from plataforma_financeira.cap14 import (
    auditar_cauda_historica, auditar_backtest,
    auditar_risco_normal, auditar_cenarios,
    exportar_csv, grafico_risco)
cauda=auditar_cauda_historica(range(1,21),.90,unidade='mil R$')
print('VaR historico:',cauda['var'],'ES:',cauda['es'])
back=auditar_backtest([3,5,7,2],[4,4,7,1],.95)
print('Excecoes:',back['excecoes'],'de',back['observacoes'])
cen=auditar_cenarios([-30,10,50],[.2,.5,.3])
print('VPL esperado:',cen['vpl_esperado'],'mil R$')
linhas=auditar_risco_normal(.0005,.02,500000,[.95,.99])
exportar_csv(linhas,'cap14_risco.csv')
grafico_risco(linhas,'cap14_risco.png')
print('CSV e PNG exportados; valores hipoteticos.')
