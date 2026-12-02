# Codigo 9A — copie esta celula no Colab
fluxos = [-195000, 50000, 55000, 60000, 65000, 105000]
tma = 0.12  # 12% efetivos ao ano
def brl(x):
    s = f'{abs(x):,.2f}'.replace(',', '#')
    s = s.replace('.', ',').replace('#', '.')
    return ('-' if x<0 else '') + 'R$ ' + s
parcelas = [fc/(1+tma)**t for t,fc in enumerate(fluxos)]
vpl = sum(parcelas)
for t,(fc,vp) in enumerate(zip(fluxos,parcelas)):
    print(f'Ano {t}: caixa={brl(fc)}; VP={brl(vp)}')
print('VPL:', brl(vpl))
assert abs(vpl-37083.8302237349) < .01
