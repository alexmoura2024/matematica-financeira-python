from math import log

def calcular(vp=None, vf=None, i=None, n=None):
    if sum(x is None for x in (vp, vf, i, n)) != 1:
        raise ValueError("Informe uma unica incognita")
    if vp is None:
        if vf <= 0 or i <= -1 or n < 0: raise ValueError("Dados invalidos")
        return vf / (1+i)**n
    if vf is None:
        if vp <= 0 or i <= -1 or n < 0: raise ValueError("Dados invalidos")
        return vp * (1+i)**n
    if vp <= 0 or vf <= 0: raise ValueError("Capitais invalidos")
    if i is None:
        if n <= 0: raise ValueError("n deve ser positivo")
        return (vf/vp)**(1/n) - 1
    if i <= -1 or i == 0: raise ValueError("Taxa invalida")
    prazo = log(vf/vp) / log(1+i)
    if prazo < 0: raise ValueError("Prazo negativo")
    return prazo

print("VF:", calcular(vp=8000, i=0.20, n=1))
print("VP:", calcular(vf=9600, i=0.20, n=1))
print(f"Taxa (%): {100*calcular(vp=8000, vf=9600, n=1):.2f}")
print("Prazo:", calcular(vp=8000, vf=9600, i=0.20))
