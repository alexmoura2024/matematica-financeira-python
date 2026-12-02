"""Linha de comando do projeto final: python -m plataforma_financeira.cli16.

Uso offline, exclusivamente com dados SINTÉTICOS. Não realiza consultas de mercado.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from .cap16 import relatorio_integrado, exportar_dossie_json, exportar_resumo_csv


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description='Dossiê didático offline — NÃO é cotação/CET')
    parser.add_argument('--csv',type=Path,default=Path('dados/macro_hipotetico.csv'),help='CSV SINTÉTICO mensal')
    parser.add_argument('--saida',type=Path,default=Path('resultados_integrador'),help='Diretório de saída')
    args=parser.parse_args(argv)
    dados=relatorio_integrado(args.csv)
    args.saida.mkdir(parents=True,exist_ok=True)
    a=exportar_dossie_json(dados,args.saida/'auditoria.json')
    b=exportar_resumo_csv(dados,args.saida/'indicadores.csv')
    print('DADOS SINTÉTICOS — não são observações de mercado')
    print('SHA-256:',dados['projetos']['dados']['hash_sha256'])
    print('Auditoria:',a.resolve())
    print('Resumo:',b.resolve())
    return 0


if __name__=='__main__':
    raise SystemExit(main())
