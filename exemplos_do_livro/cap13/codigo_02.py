# Codigo 13B: executar na pasta raiz do pacote.
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from plataforma_financeira.cap13 import (
    auditar_empresa, matriz_sensibilidade,
    exportar_csv, grafico_sensibilidade, brl)
fcff = [80, 90, 100]  # milhoes de reais
base = auditar_empresa(fcff,.12,.03,caixa=50,
                       divida=200,acoes=100)
print('Valor da firma:', brl(base['valor_firma']))
print('Valor por acao:', brl(base['valor_acao']))
print('Terminal:', f"{base['participacao_terminal']:.1%}")
linhas = matriz_sensibilidade(fcff,[.10,.12,.14],
                              [.02,.04],50,200,100)
exportar_csv(linhas,'cap13_cenarios.csv')
grafico_sensibilidade(linhas,'cap13_cenarios.png')
