# Codigo 11B: requer o ZIP da plataforma extraido.
# Executar na pasta raiz do pacote do livro.
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from plataforma_financeira.cap11 import (
    comparar_126du, exportar_csv, grafico_cenarios, brl)
linhas = comparar_126du(capital=10000, du_intervalo=126,
                       taxa_prefixada_aa=.12, di_anual_aa=.12,
                       percentual_di=1.05,
                       inflacoes_periodo=(.02, .05))
for x in linhas:
    print(x['produto'], brl(x['valor_final_bruto']),
          f"real={x['retorno_real_periodo']:.3%}")
exportar_csv(linhas, 'cap11_cenarios.csv')
grafico_cenarios(linhas, 'cap11_cenarios.png')
