# Matemática Financeira Aplicada com Python

Material complementar do livro — revisão editorial R43 — auditoria transversal.

## Como utilizar

Consulte os scripts Python diretamente no GitHub, baixe o repositório em ZIP pelo menu Code ou abra os notebooks no Google Colab. Execute as células na ordem indicada. Notebooks que importam arquivos locais exigem que o pacote esteja disponível na pasta de trabalho. No Colab, antes das demais células, execute uma célula com os comandos abaixo (em uma sessão nova):

```python
!git clone https://github.com/alexmoura2024/matematica-financeira-python.git
%cd matematica-financeira-python
```

Se já tiver baixado o ZIP pelo GitHub, extraia-o e entre na pasta interna que contém `codigo/` e `plataforma_financeira/`. Não obtenha pacotes de outras fontes. Instale dependências somente quando necessário. Esses comandos de preparação dependem de acesso à internet; a execução local pode ser feita sem Colab.

Os links abaixo permitem consultar os códigos e abrir os notebooks no Google Colab.

## Projetos por capítulo

| Capítulo | Códigos do livro | Notebook do módulo |
|---|---|---|
| 01 | [Scripts Python](exemplos_do_livro/cap01/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab01_plataforma_fluxo_calculadora.ipynb) |
| 02 | [Scripts Python](exemplos_do_livro/cap02/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab02_plataforma_regimes.ipynb) |
| 03 | [Scripts Python](exemplos_do_livro/cap03/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab03_plataforma_taxas.ipynb) |
| 04 | [Scripts Python](exemplos_do_livro/cap04/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab04_plataforma_calendarios_di.ipynb) |
| 05 | [Scripts Python](exemplos_do_livro/cap05/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab05_plataforma_descontos.ipynb) |
| 06 | [Scripts Python](exemplos_do_livro/cap06/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab06_plataforma_inflacao.ipynb) |
| 07 | [Scripts Python](exemplos_do_livro/cap07/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab07_plataforma_rendas.ipynb) |
| 08 | [Scripts Python](exemplos_do_livro/cap08/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab08_amortizacao.ipynb) |
| 09 | [Scripts Python](exemplos_do_livro/cap09/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab09_plataforma_vpl.ipynb) |
| 10 | [Scripts Python](exemplos_do_livro/cap10/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab10_plataforma_tir.ipynb) |
| 11 | [Scripts Python](exemplos_do_livro/cap11/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab11_plataforma_renda_fixa.ipynb) |
| 12 | [Scripts Python](exemplos_do_livro/cap12/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab12_plataforma_titulos.ipynb) |
| 13 | [Scripts Python](exemplos_do_livro/cap13/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab13_plataforma_valuation.ipynb) |
| 14 | [Scripts Python](exemplos_do_livro/cap14/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab14_plataforma_risco.ipynb) |
| 15 | [Scripts Python](exemplos_do_livro/cap15/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab15_plataforma_monte_carlo.ipynb) |
| 16 | [Scripts Python](exemplos_do_livro/cap16/) | [Abrir no Colab](https://colab.research.google.com/github/alexmoura2024/matematica-financeira-python/blob/main/laboratorios/lab16_plataforma_integrada.ipynb) |

## Outros recursos

- [Notebooks complementares](laboratorios/) — use os arquivos sem sufixo `EXECUTADO`; as 13 cópias com esse sufixo são registros históricos, não versões vigentes.
- [Biblioteca de funções](codigo/)
- [Plataforma financeira](plataforma_financeira/)
- [Dados de exemplo](dados/)
- [Testes computacionais](testes/)

## Execução local

Na raiz do repositório:

```bash
python -m pip install -r requirements.txt
PYTHONPATH=.:codigo python -m pytest testes
```

Os exemplos têm finalidade educacional e não constituem recomendações financeiras.

## Estado da revisão

A revisão sequencial dos 16 capítulos foi concluída na R42. Na R43, a suíte local do projeto LaTeX passou em 1.256 testes, dos quais dois verificam exclusivamente o manuscrito; esses dois não integram este repositório. Os 39 scripts impressos foram confrontados com os blobs publicados. Há 43 notebooks vigentes e 13 cópias históricas com sufixo `EXECUTADO`. A execução real no Colab, os ramos online de aquisição de dados e a homologação editorial comercial ainda não foram certificados. Caches sem natureza declarada são aceitos por compatibilidade, não como prova de autenticidade.

## Direitos autorais

Licença de distribuição e reutilização a definir pelo titular dos direitos. A disponibilização pública não implica autorização irrestrita de redistribuição.

## Erratas

Consulte [erratas](ERRATAS.md).
