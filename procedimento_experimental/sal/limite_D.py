"""Limite superior de D (NaCl) a partir da linha partida.

Critério (aproximado; supõe que a linha atravessa a interface): a linha só é contínua se
    σ² > σc² = Z·L·Δn / √(2πe),   com σ² = 2D(t + t0)
Se está partida desde o início até ao instante t, e como t0 ≥ 0:   D < σc² / (2t)

Só entram as medições partidas em todas as fotos. Uma linha que começa inteira e parte depois não
segue este critério (σ só aumenta com o tempo), por isso não serve para o limite.

Lê:    ../../fotos/sal/linha_partida.csv e ../lente/resultados_lente.json (Δn a 5 %)
Gera:  resultados_limite_D.json
Uso:   python limite_D.py
"""
import os
import sys
import csv
import json
import math

if hasattr(sys.stdout, 'reconfigure'):      # consola do Windows: aceitar Δ, κ, σ
    sys.stdout.reconfigure(encoding='utf-8')

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(AQUI, '..', '..', 'fotos', 'sal', 'linha_partida.csv')
LENTE = os.path.join(AQUI, '..', 'lente', 'resultados_lente.json')

Z, U_Z = 1000.0, 2.0        # mm
L, U_L = 10.0, 0.1          # mm, cuvete
D_ESPERADO = 1.3e-9         # m²/s, NaCl a 19,5 °C (corrigido de 25 °C)


def main():
    with open(DADOS, encoding='utf-8') as f:
        linhas = list(csv.DictReader((x for x in f if not x.startswith('#')), delimiter=';'))
    medicoes = {}
    for r in linhas:
        medicoes.setdefault(r['medicao'], []).append((float(r['t_min']), r['estado']))
    usadas = {}
    for m, v in medicoes.items():
        partidas = [t for t, e in v if e == 'partida']
        if len(partidas) == len(v):
            usadas[m] = max(partidas)
            print(f'Medição {m}: partida em todas as fotos, até {max(partidas):.0f} min -> usada')
        else:
            print(f'Medição {m}: partida só a {", ".join(f"{t:.0f}" for t in partidas)} min -> não usada')
    if not usadas:
        raise SystemExit('Nenhuma medição esteve sempre partida: não há limite.')
    with open(LENTE, encoding='utf-8') as f:
        lente = json.load(f)
    dn, u_dn = lente['Dn5'], lente['u_Dn5']

    sc2 = Z * L * dn / math.sqrt(2 * math.pi * math.e)                  # mm²
    rel = math.sqrt((U_Z / Z) ** 2 + (U_L / L) ** 2 + (u_dn / dn) ** 2)
    t = max(usadas.values()) * 60                                       # s
    lim = sc2 * 1e-6 / (2 * t)                                          # m²/s
    print(f'Δn(5 %) = ({dn * 1e3:.1f} ± {u_dn * 1e3:.1f}) × 10⁻³')
    print(f'σc² = {sc2:.1f} ± {sc2 * rel:.1f} mm²')
    print(f'D < ({lim * 1e9:.1f} ± {lim * rel * 1e9:.1f}) × 10⁻⁹ m²/s   (esperado {D_ESPERADO * 1e9:.1f} × 10⁻⁹)')
    print('Tempo para a linha voltar a ser contínua, t_c = σc²/(2D):')
    for D in (1e-8, 5e-9, 3e-9, D_ESPERADO, 1e-9):
        print(f'   D = {D:.1e} m²/s  ->  {sc2 * 1e-6 / (2 * D) / 60:4.0f} min')
    with open(os.path.join(AQUI, 'resultados_limite_D.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(D_lim=lim, u_D_lim=lim * rel, sigma_c2_mm2=sc2, u_sigma_c2_mm2=sc2 * rel, t_s=t,
                       medicoes_usadas=sorted(usadas), D_esperado=D_ESPERADO), f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
