"""Prisma de água salgada (experiência C, aula de 16/12): dn/dc e Δn(5 %) pelo desvio mínimo no canto
de 90° da cuvete.

Uso:  python analisar_prisma.py              (lê fotos/prisma/medicoes.csv e registo.txt)
      python analisar_prisma.py --teste      (medições sintéticas com dn/dc conhecido)
Ver LEIA-ME.txt.

Física: num prisma de ângulo A em desvio mínimo D,  n = sin((A + D)/2) / sin(A/2).
Com A = 90°:  n = √2 · sin((90° + D)/2).
Cada marca está a x da marca "0-1" (água pura, passagem 1), num ecrã perpendicular ao feixe a R:
    D(c) = D_água + atan(x/R)
Δn(c) = n(c) − n(0 %); reta Δn = (dn/dc)·c + b com os 21 pontos (7 concentrações × 3 passagens).
O b absorve um desvio da marca "0-1"; o Δn entre as camadas da experiência B é (dn/dc)·c(5 %).
"""
import os
import sys
import csv
import math
import argparse
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from scipy.optimize import brentq

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import comum as C  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(C.PASTA_FOTOS, 'prisma')
AZUL, LARANJA, VERDE, CINZA = '#2a78d6', '#eb6834', '#2e9e5b', '#777'
CORES = (AZUL, LARANJA, VERDE)


def n_prisma(D, A):
    return math.sin((A + D) / 2) / math.sin(A / 2)


def angulo_do_canto(n0, D0):
    """Ângulo A do prisma que dá o desvio mínimo D0 com o índice n0 (verificação: ≈ 90°)."""
    return brentq(lambda A: n_prisma(D0, A) - n0, math.radians(60), math.radians(120))


def ler_medicoes(caminho):
    """CSV com c_nominal; m_sal_g; m_agua_g; x1_mm; x2_mm; x3_mm; T_C ('#' = comentário).
    Devolve as linhas com a concentração real (%) e os x de cada passagem (NaN se vazio)."""
    with open(caminho, encoding='utf-8-sig') as f:
        linhas = [l for l in f.read().splitlines() if l.strip() and not l.lstrip().startswith('#')]
    sep = ';' if ';' in linhas[0] else ','
    out = []
    for row in csv.DictReader(linhas, delimiter=sep):
        row = {k.strip().lower(): (v or '').strip().replace(',', '.') for k, v in row.items() if k}
        val = lambda k: float(row[k]) if row.get(k) else float('nan')
        ms, ma = val('m_sal_g'), val('m_agua_g')
        c = 100 * ms / (ms + ma) if ms == ms and ma == ma else val('c_nominal')
        out.append(dict(c_nom=val('c_nominal'), c=c, m_sal=ms, m_agua=ma,
                        x=[val('x1_mm'), val('x2_mm'), val('x3_mm')], T=val('t_c')))
    return out


def analisar(med, reg):
    R = C.num(reg, 'r_mm')
    D0_g = C.num(reg, 'd_agua_graus')
    if R is None or D0_g is None:
        raise SystemExit('Faltam R_mm e/ou D_agua_graus no registo.txt do prisma.')
    u_R = C.num(reg, 'u_r_mm', 2.0)
    u_D0 = math.radians(C.num(reg, 'u_d_agua_graus', 1.0))
    A = math.radians(C.num(reg, 'a_graus', 90.0))
    u_A = math.radians(C.num(reg, 'u_a_graus', 1.0))
    u_x = C.num(reg, 'u_x_mm', 1.0)
    D0 = math.radians(D0_g)

    def dn_de(x, D0=D0, A=A, R=R):
        return n_prisma(D0 + math.atan(x / R), A) - n_prisma(D0, A)

    c, dn, pas, xs = [], [], [], []
    for m in med:
        for k, x in enumerate(m['x']):
            if x == x and m['c'] == m['c']:
                c.append(m['c'])
                dn.append(dn_de(x))
                pas.append(k + 1)
                xs.append(x)
    c, dn, pas, xs = map(np.array, (c, dn, pas, xs))
    if len(c) < 3:
        raise SystemExit('Precisa de pelo menos 3 marcas com x e concentração.')
    # incerteza de cada Δn pela leitura da marca (±u_x)
    sens = np.array([(dn_de(x + 0.5) - dn_de(x - 0.5)) for x in xs])       # Δn por mm
    u_dn = np.abs(sens) * u_x
    r = C.reta_ponderada(c, dn, u_dn)
    k, b = r['a'], r['b']
    u_k_aj = math.sqrt(r['cov'][0, 0])

    # sistemáticos: D_água (transferidor), ângulo do canto A e R; mudam a escala de todos os Δn
    def declive(**kw):
        d = np.array([dn_de(x, **kw) for x in xs])
        return C.reta_ponderada(c, d, u_dn)['a']
    u_k_D0 = abs(declive(D0=D0 + u_D0) - declive(D0=D0 - u_D0)) / 2
    u_k_A = abs(declive(A=A + u_A) - declive(A=A - u_A)) / 2
    u_k_R = abs(declive(R=R + u_R) - declive(R=R - u_R)) / 2
    u_k = math.sqrt(u_k_aj ** 2 + u_k_D0 ** 2 + u_k_A ** 2 + u_k_R ** 2)

    # cada passagem à parte (deteta mudanças de temperatura durante a manhã)
    por_pass = {}
    for p in sorted(set(pas)):
        s = pas == p
        if s.sum() >= 3:
            rp = C.reta_ponderada(c[s], dn[s], u_dn[s])
            por_pass[int(p)] = (rp['a'], math.sqrt(rp['cov'][0, 0]), rp['b'])

    # Δn(5 %): o da solução da experiência B (concentração real da linha de 5 %)
    c5 = C.num(reg, 'c_b_pct')
    if c5 is None:
        cand = [m['c'] for m in med if abs(m['c_nom'] - 5) < 0.01 and m['c'] == m['c']]
        c5 = cand[0] if cand else 5.0
    u_c5 = C.num(reg, 'u_c_b_pct', 0.02)
    Dn5 = k * c5
    u_Dn5 = math.hypot(u_k * c5, k * u_c5)
    # verificação direta: média das marcas de 5 % menos a das de 0 %
    s5, s0 = np.abs(c - c5) < 0.3, c < 0.05
    direto = float(dn[s5].mean() - dn[s0].mean()) if s5.any() and s0.any() else None

    # verificação do canto: com n(água, T) de tabela, que ângulo A dá o D_água medido?
    T = np.nanmean([m['T'] for m in med]) if any(m['T'] == m['T'] for m in med) else 20.0
    n0 = C.n_agua(T)
    A_verif = angulo_do_canto(n0, D0)
    D0_esperado = 2 * math.asin(n0 * math.sin(A / 2)) - A
    return dict(R=R, D0=D0, A=A, c=c, dn=dn, u_dn=u_dn, pas=pas, xs=xs, ajuste=r,
                dn_dc=k, u_dn_dc=u_k, u_dn_dc_ajuste=u_k_aj, u_dn_dc_Dagua=u_k_D0, u_dn_dc_A=u_k_A,
                u_dn_dc_R=u_k_R, b=b, por_passagem=por_pass, c5=c5, Dn5=Dn5, u_Dn5=u_Dn5, Dn5_direto=direto,
                T=float(T), n0=n0, A_verif=A_verif, D0_esperado=D0_esperado,
                dn_dc_ref=C.DN_DW_SAL, por_mm=float(np.median(np.abs(sens))))


def imprimir(P):
    print(f"R = {P['R']:.0f} mm, D_água = {math.degrees(P['D0']):.2f}°, A = {math.degrees(P['A']):.1f}°  "
          f"({len(P['c'])} marcas; 1 mm no ecrã ≈ {P['por_mm']:.2e} em n)")
    r = P['ajuste']
    print(f"dn/dc = {P['dn_dc']:.3e} ± {P['u_dn_dc']:.1e} por %   [χ²/ν = {r['chi2nu']:.2f}]")
    print(f"   ajuste ± {P['u_dn_dc_ajuste']:.1e}; D_água ± {P['u_dn_dc_Dagua']:.1e}; ângulo A ± "
          f"{P['u_dn_dc_A']:.1e}; R ± {P['u_dn_dc_R']:.1e}")
    print(f"   referência ≈ {P['dn_dc_ref']:.2e} por %  ->  z = "
          f"{C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref']):+.1f}")
    print(f"   ordenada b = {P['b']:.1e} (desvio da marca 0-1; devia ser ~0)")
    for p, (a, ua, b) in P['por_passagem'].items():
        print(f"   passagem {p}: dn/dc = {a:.3e} ± {ua:.1e}, b = {b:+.1e}")
    print(f"Δn(c = {P['c5']:.2f} %) = {P['Dn5']:.5f} ± {P['u_Dn5']:.5f}   -> vai para a experiência B (sal)")
    if P['Dn5_direto'] is not None:
        print(f"   verificação direta (marcas de 5 % menos marcas de 0 %): {P['Dn5_direto']:.5f}")
    print(f"Canto: com n(água, {P['T']:.1f} °C) = {P['n0']:.4f}, o D_água medido dá A = "
          f"{math.degrees(P['A_verif']):.2f}° (tem de dar 90 ± 1°; com A = 90° esperava-se D_água = "
          f"{math.degrees(P['D0_esperado']):.2f}°)")


def figura(P, nome_fig):
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.3))
    a = ax[0]
    for p, cor in zip(sorted(set(P['pas'])), CORES):
        s = P['pas'] == p
        a.errorbar(P['c'][s] + 0.05 * (p - 2), P['dn'][s] * 1e3, yerr=P['u_dn'][s] * 1e3, fmt='o', ms=4,
                   color=cor, label=f'passagem {p}')
    cc = np.linspace(0, P['c'].max() * 1.05, 50)
    a.plot(cc, (P['dn_dc'] * cc + P['b']) * 1e3, color=CINZA,
           label=f"dn/dc = {P['dn_dc'] * 1e3:.3f} × 10⁻³ por %")
    a.set_xlabel('concentração c (% em massa, pesada)')
    a.set_ylabel('Δn = n(c) − n(0)  (×10⁻³)')
    a.set_title('(a) prisma de 90°, desvio mínimo')
    a.legend(fontsize=8)
    a = ax[1]
    res = P['dn'] - (P['dn_dc'] * P['c'] + P['b'])
    for p, cor in zip(sorted(set(P['pas'])), CORES):
        s = P['pas'] == p
        a.errorbar(P['c'][s] + 0.05 * (p - 2), res[s] * 1e4, yerr=P['u_dn'][s] * 1e4, fmt='o', ms=4, color=cor)
    a.axhline(0, color=CINZA, lw=0.8)
    a.set_xlabel('c (%)')
    a.set_ylabel('resíduo (×10⁻⁴)')
    a.set_title('(b) resíduos: as 3 passagens têm de se sobrepor')
    fig.tight_layout()
    C.virgulas(fig)
    fig.savefig(nome_fig, dpi=150)
    print(f'Figura: {os.path.basename(nome_fig)}')


def sinteticas(rng):
    """7 concentrações × 3 passagens, R = 1 m, D_água = 51°, dn/dc = 1,8e-3, leitura ±1 mm."""
    R, A, k = 1000.0, math.radians(90), 1.8e-3
    n0 = C.n_agua(21)
    D0 = 2 * math.asin(n0 * math.sin(A / 2)) - A
    med = []
    for cn, ms in ((0, 0), (2, 1), (4, 2), (5, 5), (6, 3), (8, 4), (10, 5)):
        ma = 100 - ms if cn == 5 else 50 - ms
        cr = 100 * ms / (ms + ma)
        D = 2 * math.asin((n0 + k * cr) * math.sin(A / 2)) - A
        x = R * math.tan(D - D0)
        xs = [x + rng.normal(0, 1.0) for _ in range(3)]
        if cn == 0:
            xs[0] = 0.0
        med.append(dict(c_nom=cn, c=cr, m_sal=ms, m_agua=ma, x=xs, T=21.0))
    reg = {'r_mm': '1000', 'd_agua_graus': f'{math.degrees(D0):.2f}'}
    return med, reg, k


def main():
    ap = argparse.ArgumentParser(description='Prisma de água salgada: dn/dc e Δn(5 %)')
    ap.add_argument('--pasta', default=PASTA, help='pasta com medicoes.csv e registo.txt')
    ap.add_argument('--teste', action='store_true', help='medições sintéticas (dn/dc = 1,8e-3 por %%)')
    ap.add_argument('--nao-mostrar', action='store_true')
    args = ap.parse_args()
    if args.nao_mostrar:
        matplotlib.use('Agg')
    if args.teste:
        med, reg, k = sinteticas(np.random.default_rng(3))
        P = analisar(med, reg)
        imprimir(P)
        print(f"\nTESTE: dn/dc recuperado {P['dn_dc']:.3e} (verdadeiro {k:.3e}), "
              f"z = {C.z_score(P['dn_dc'], P['u_dn_dc'], k):+.1f}")
        figura(P, os.path.join(AQUI, 'prisma_teste.png'))
    else:
        f = os.path.join(args.pasta, 'medicoes.csv')
        if not os.path.exists(f):
            raise SystemExit(f'Não existe {f} (ver LEIA-ME.txt).')
        med = ler_medicoes(f)
        P = analisar(med, C.ler_registo(os.path.join(args.pasta, 'registo.txt')))
        imprimir(P)
        figura(P, os.path.join(AQUI, 'prisma.png'))
        C.guardar_json(os.path.join(AQUI, 'resultados_prisma.json'), dict(
            dn_dc=P['dn_dc'], u_dn_dc=P['u_dn_dc'], dn_dc_ref=P['dn_dc_ref'], b=P['b'],
            c5=P['c5'], Dn5=P['Dn5'], u_Dn5=P['u_Dn5'], Dn5_direto=P['Dn5_direto'],
            R_mm=P['R'], D_agua_graus=math.degrees(P['D0']), A_verif_graus=math.degrees(P['A_verif']),
            T=P['T'], chi2nu=P['ajuste']['chi2nu'],
            por_passagem={str(k): dict(dn_dc=a, u=u, b=b) for k, (a, u, b) in P['por_passagem'].items()}))
        print('Resultados: resultados_prisma.json')
    if not args.nao_mostrar:
        plt.show()


if __name__ == '__main__':
    main()
