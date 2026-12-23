"""Prisma de água salgada (experiência C): dn/dc e Δn(5 %) com o canto de 90° do frasco em ÂNGULO
FIXO e sal acumulado na mesma água (procedimento de 18/12, "Fundamentação Teórica Difusão + Sal").

Uso:  python analisar_prisma.py              (lê fotos/prisma/medicoes.csv e registo.txt)
      python analisar_prisma.py --teste      (medições sintéticas com dn/dc conhecido)
Ver README.txt.

Física (canto A = 90°, frasco fixo, só i₂ muda com o sal):
    sin i₂ = n·cos r₁  e  sin i₁ = n·sin r₁   =>   n = √(sin² i₁ + sin² i₂)
    i₁ = arccos(d / OA)                        (na folha debaixo do frasco)
    D_água = 2·arcsin(PQ / (2·L_PQ))           (P e Q a L_PQ = 1 m do canto, fita métrica)
    i₂,água = D_água + 90° − i₁
    i₂ = i₂,água + arctan(x / R)               (x = distância da marca à marca "0")
    c = m_sal / (m_sal + m_água) × 100 %
Δn = n − n(0 %); reta ponderada Δn = (dn/dc)·c + b. Se o canto calculado fugir mais de 1° de 90°,
usa-se a fórmula geral n = √(sin² i₁ + sin² i₂ + 2 sin i₁ sin i₂ cos A) / sin A com o A calculado.
"""
import os
import sys
import csv
import math
import argparse
import numpy as np
import matplotlib
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import comum as C  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(C.PASTA_FOTOS, 'prisma')
AZUL = '#2a78d6'
DN_DT = 1.0e-4          # |dn/dT| da água perto de 20 °C, por °C


def n_canto(i1, i2, A=math.pi / 2):
    """Índice a partir dos ângulos de entrada e de saída (às normais) num canto de ângulo A."""
    s1, s2 = math.sin(i1), math.sin(i2)
    return math.sqrt(s1 ** 2 + s2 ** 2 + 2 * s1 * s2 * math.cos(A)) / math.sin(A)


def canto_calculado(i1, i2a, n0):
    """Ângulo do canto compatível com n(água) de tabela, i₁ e i₂,água (deve dar 90 ± 1°)."""
    return math.asin(math.sin(i1) / n0) + math.asin(math.sin(i2a) / n0)


def media(reg, chave):
    """Valor do registo, que pode ter várias medições separadas por ';' (ex.: 'PQ_mm = 856; 858')."""
    v = reg.get(chave.lower())
    if v is None or not str(v).strip():
        return None, None
    xs = [float(s.replace(',', '.')) for s in str(v).replace(';', ' ').split()]
    return float(np.mean(xs)), (float(np.std(xs, ddof=1)) if len(xs) > 1 else 0.0)


def ler_medicoes(caminho):
    """CSV com marca; sal_total_g; x_mm ('#' = comentário). Devolve m_sal (g) e x (mm)."""
    with open(caminho, encoding='utf-8-sig') as f:
        linhas = [l for l in f.read().splitlines() if l.strip() and not l.lstrip().startswith('#')]
    out = []
    for row in csv.DictReader(linhas, delimiter=';'):
        row = {k.strip().lower(): (v or '').strip().replace(',', '.') for k, v in row.items() if k}
        if row.get('sal_total_g') and row.get('x_mm'):
            out.append(dict(marca=row.get('marca', ''), m_sal=float(row['sal_total_g']), x=float(row['x_mm'])))
    return out


def geometria(reg):
    """Lê o registo: medidas da montagem e incertezas de entrada.

    i₁: de OA e d (folha debaixo do frasco) ou, se não houver, de i1_graus (± u_i1_graus).
    D_água: de PQ ou, se não houver, calculado com n(água) de tabela e i₁ (sem verificação do canto).
    """
    falta = [k for k in ('R_mm', 'm_agua_g') if media(reg, k)[0] is None]
    tem_d = media(reg, 'd_mm')[0] is not None and media(reg, 'OA_mm')[0] is not None
    if not tem_d and C.num(reg, 'i1_graus') is None:
        falta.append('d_mm e OA_mm (ou i1_graus)')
    if falta:
        raise SystemExit('Faltam no registo.txt do prisma: ' + ', '.join(falta))
    R, sR = media(reg, 'R_mm')
    G = dict(R=R, m_agua=media(reg, 'm_agua_g')[0], L_PQ=C.num(reg, 'l_pq_mm', 1000.0),
             u_R=max(C.num(reg, 'u_r_mm', 2.0), sR), u_x=C.num(reg, 'u_x_mm', 1.0),
             u_m=C.num(reg, 'u_balanca_g', 1.0), u_A=math.radians(C.num(reg, 'u_a_graus', 1.0)))
    Ti, Tf = C.num(reg, 't_inicio_c'), C.num(reg, 't_fim_c')
    Ts = [t for t in (Ti, Tf) if t is not None]
    G['T'] = float(np.mean(Ts)) if Ts else 20.0
    G['dT'] = abs(Tf - Ti) if len(Ts) == 2 else 0.0
    if tem_d:
        OA, _ = media(reg, 'OA_mm')
        d, sd = media(reg, 'd_mm')
        G['i1'] = math.acos(d / OA)
        G['u_i1'] = max(C.num(reg, 'u_d_mm', 1.0), sd) / (OA * math.sin(G['i1']))
        G['i1_origem'] = f'd/OA = {d:.1f}/{OA:.0f} mm'
    else:
        G['i1'] = math.radians(C.num(reg, 'i1_graus'))
        G['u_i1'] = math.radians(C.num(reg, 'u_i1_graus', 5.0))
        G['i1_origem'] = 'estimado (i1_graus)'
    PQ, sPQ = media(reg, 'PQ_mm')
    if PQ is not None:
        G['D0'] = 2 * math.asin(PQ / (2 * G['L_PQ']))
        G['u_D0'] = max(C.num(reg, 'u_pq_mm', 2.0), sPQ) / (G['L_PQ'] * math.cos(G['D0'] / 2))
        G['D0_origem'] = f'PQ = {PQ:.0f} mm'
    else:
        n0 = C.n_agua(G['T'])
        s2 = n0 ** 2 - math.sin(G['i1']) ** 2
        if s2 > 1:
            raise SystemExit(f"Com i₁ = {math.degrees(G['i1']):.1f}° o feixe não sai pela face vizinha "
                             f"(reflexão total): i₁ tem de ser > {math.degrees(math.asin(math.sqrt(n0**2-1))):.1f}°.")
        G['D0'] = G['i1'] + math.asin(math.sqrt(s2)) - math.pi / 2
        G['u_D0'] = 0.0      # o erro de i₁ já entra pelo i₁
        G['D0_origem'] = 'calculado com n(água) de tabela (sem PQ: o canto não é verificado)'
    return G


def delta_n(x, c, G, i1, D0, R, A):
    """Δn = n(marca) − n(0 %) para cada marca, com a geometria dada."""
    i2a = D0 + math.pi / 2 - i1
    n = np.array([n_canto(i1, i2a + math.atan(xi / R), A) for xi in x])
    return n - n[np.argmin(c)]


def analisar(med, reg):
    G = geometria(reg)
    m_sal = np.array([m['m_sal'] for m in med])
    x = np.array([m['x'] for m in med])
    if len(x) < 3:
        raise SystemExit('Precisa de pelo menos 3 marcas com sal_total_g e x_mm.')
    c = 100 * m_sal / (m_sal + G['m_agua'])
    u_c = np.where(m_sal > 0, 100 * G["m_agua"] / (m_sal + G["m_agua"]) ** 2 * G["u_m"], 0.0)  # ±1 g no sal

    i1, D0 = G['i1'], G['D0']
    i2a = D0 + math.pi / 2 - i1
    n0_tab = C.n_agua(G['T'])
    A_calc = canto_calculado(i1, i2a, n0_tab)
    A = A_calc if abs(math.degrees(A_calc) - 90) > 1 else math.pi / 2
    n_med0 = n_canto(i1, i2a, A)
    base = dict(i1=i1, D0=D0, R=G['R'], A=A)

    def dn_com(**kw):
        return delta_n(x, c, G, **{**base, **kw})

    dn = dn_com()
    # incerteza de cada Δn: leitura da marca (±u_x) e, pela reta, a da concentração (±u_c)
    por_mm = np.array([abs(n_canto(i1, i2a + math.atan((xi + .5) / G['R']), A) -
                           n_canto(i1, i2a + math.atan((xi - .5) / G['R']), A)) for xi in x])
    u_dn_x = por_mm * G['u_x']
    r = C.reta_ponderada(c, dn, u_dn_x)
    for _ in range(3):                                                     # variância efetiva
        u_dn = np.hypot(u_dn_x, r['a'] * u_c)
        r = C.reta_ponderada(c, dn, u_dn)
    k, b = r['a'], r['b']
    u_k_aj = math.sqrt(r['cov'][0, 0])

    # sistemáticos: refazer tudo com cada entrada deslocada de ±1σ
    def declive(**kw):
        return C.reta_ponderada(c, dn_com(**kw), u_dn)['a']

    def efeito(nome, v, u):
        return abs(declive(**{nome: v + u}) - declive(**{nome: v - u})) / 2
    u_i1, u_D0 = G['u_i1'], G['u_D0']
    sis = dict(i1=efeito('i1', i1, u_i1), D_agua=efeito('D0', D0, u_D0) if u_D0 > 0 else 0.0, R=efeito('R', G['R'], G['u_R']),
               A=efeito('A', A, G['u_A']),
               T=DN_DT * G['dT'] / c.max())      # deriva de n se T mudou entre o início e o fim
    u_k = math.sqrt(u_k_aj ** 2 + sum(v ** 2 for v in sis.values()))

    c5 = C.num(reg, 'c_b_pct', 5.0)
    u_c5 = C.num(reg, 'u_c_b_pct', 0.02)
    Dn5 = k * c5
    u_Dn5 = math.hypot(u_k * c5, k * u_c5)
    return dict(G=G, c=c, u_c=u_c, x=x, m_sal=m_sal, dn=dn, u_dn=u_dn, ajuste=r, dn_dc=k, u_dn_dc=u_k,
                u_dn_dc_ajuste=u_k_aj, sis=sis, b=b, c5=c5, Dn5=Dn5, u_Dn5=u_Dn5,
                i1=i1, D0=D0, i2a=i2a, A=A, A_calc=A_calc, n0_tab=n0_tab, n_med0=n_med0,
                dn_dc_ref=C.DN_DW_SAL, por_mm=float(np.median(por_mm)),
                marcas=[m['marca'] for m in med])


def imprimir(P):
    G, g = P['G'], math.degrees
    print(f"Água {G['m_agua']:.0f} g, R = {G['R']:.0f} mm, T = {G['T']:.1f} °C (variou {G['dT']:.1f} °C)")
    print(f"i₁ = {g(P['i1']):.2f}° ± {g(G['u_i1']):.1f}° ({G['i1_origem']}); D_água = {g(P['D0']):.2f}° "
          f"({G['D0_origem']}); i₂,água = {g(P['i2a']):.2f}°")
    print(f"n(água) medido = {P['n_med0']:.4f}  (tabela a {G['T']:.1f} °C: {P['n0_tab']:.4f})")
    ok = abs(g(P['A_calc']) - 90) <= 1
    print(f"Canto calculado A = {g(P['A_calc']):.2f}°  ->  " +
          ('dentro de 90 ± 1°: usa-se A = 90°' if ok else 'fora de 90 ± 1°: usa-se a fórmula geral com este A'))
    print(f"1 mm no ecrã ≈ {P['por_mm']:.2e} em n ({len(P['c'])} marcas)")
    for mk, ci, uc, xi, d, u in zip(P['marcas'], P['c'], P['u_c'], P['x'], P['dn'], P['u_dn']):
        print(f"   marca {mk:>3s}: c = {ci:5.2f} ± {uc:.2f} %, x = {xi:5.1f} mm, "
              f"Δn = {d * 1e3:6.3f} ± {u * 1e3:.3f} ×10⁻³")
    r = P['ajuste']
    print(f"dn/dc = {P['dn_dc']:.3e} ± {P['u_dn_dc']:.1e} por %   [χ²/ν = {r['chi2nu']:.2f}, ν = {r['nu']}]")
    print('   ajuste ± {:.1e}; '.format(P['u_dn_dc_ajuste']) +
          '; '.join(f'{k} ± {v:.1e}' for k, v in P['sis'].items()))
    print(f"   referência ≈ {P['dn_dc_ref']:.2e} por %  ->  z = "
          f"{C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref']):+.1f}")
    print(f"   ordenada b = {P['b']:.1e} (devia ser ~0)")
    print(f"Δn(c = {P['c5']:.2f} %) = {P['Dn5']:.5f} ± {P['u_Dn5']:.5f}   -> vai para a experiência B (sal)")


def figura(P, nome_fig):
    """Δn contra c com a reta, e resíduos em σ (regras dos slides de reporting)."""
    r = P['ajuste']
    fig, (ax, ar) = plt.subplots(2, 1, figsize=(6.4, 5.6), sharex=True,
                                 gridspec_kw=dict(height_ratios=[3, 1], hspace=0.06))
    ax.errorbar(P['c'], P['dn'] * 1e3, yerr=P['u_dn'] * 1e3, xerr=P['u_c'], fmt='o', color=AZUL,
                capsize=3, label='marcas (Δn ± u)')
    cc = np.linspace(0, P['c'].max() * 1.05, 50)
    ax.plot(cc, (P['dn_dc'] * cc + P['b']) * 1e3, 'k-', lw=1.3, label='ajuste linear')
    ax.set_ylabel('Δn = n(c) − n(0)  (×10⁻³)')
    ax.grid(alpha=.3)
    ax.legend(fontsize=8, loc='upper left', frameon=False)
    z = C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref'])
    txt = (f"dn/dc = ({P['dn_dc'] * 1e3:.2f} ± {P['u_dn_dc'] * 1e3:.2f})×10⁻³ por %\n"
           f"χ²/ν = {r['chi2nu'] * r['nu']:.1f}/{r['nu']} = {r['chi2nu']:.2f}\n"
           f"referência {P['dn_dc_ref'] * 1e3:.2f}×10⁻³:  z = {z:+.1f}\n"
           f"i₁ = {math.degrees(P['i1']):.1f}°, R = {P['G']['R']:.0f} mm")
    ax.text(0.97, 0.04, txt.replace('.', ','), transform=ax.transAxes, fontsize=9, ha='right', va='bottom',
            bbox=dict(boxstyle='round', fc='white', ec='0.7'))
    res = (P['dn'] - (P['dn_dc'] * P['c'] + P['b'])) / P['u_dn']
    ar.axhline(0, color='k', lw=1)
    ar.plot(P['c'], res, 'o', color=AZUL)
    lim = max(3, 1.2 * np.nanmax(np.abs(res)))
    ar.set_ylim(-lim, lim)
    ar.set_ylabel('resíduo (σ)')
    ar.set_xlabel('concentração c (% em massa)')
    ar.grid(alpha=.3)
    fig.align_ylabels()
    fig.savefig(nome_fig, dpi=200, bbox_inches='tight')
    print(f'Figura: {os.path.basename(nome_fig)}')


def sinteticas(rng, i1_g=72.0):
    """500 g de água, sal de 10 em 10 g até 50 g, R = 1 m, dn/dc = 1,8e-3, leitura ±1 mm."""
    R, OA, L_PQ, k, ma = 1000.0, 300.0, 1000.0, 1.8e-3, 500.0
    n0 = C.n_agua(21)
    i1 = math.radians(i1_g)

    def i2(n):
        return math.asin(math.sqrt(n ** 2 - math.sin(i1) ** 2))
    i2a = i2(n0)
    D0 = i1 + i2a - math.pi / 2
    med = []
    for ms in (0, 10, 20, 30, 40, 50):
        c = 100 * ms / (ms + ma)
        x = R * math.tan(i2(n0 + k * c) - i2a)
        med.append(dict(marca=str(ms), m_sal=float(ms), x=0.0 if ms == 0 else x + rng.normal(0, 1.0)))
    reg = {'r_mm': '1000', 'pq_mm': f'{2 * L_PQ * math.sin(D0 / 2):.1f}', 'oa_mm': f'{OA:.0f}',
           'd_mm': f'{OA * math.cos(i1):.1f}', 'm_agua_g': f'{ma:.0f}', 't_inicio_c': '21', 't_fim_c': '21'}
    return med, reg, k


def main():
    ap = argparse.ArgumentParser(description='Prisma de água salgada (ângulo fixo): dn/dc e Δn(5 %%)')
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
            raise SystemExit(f'Não existe {f} (ver README.txt).')
        P = analisar(ler_medicoes(f), C.ler_registo(os.path.join(args.pasta, 'registo.txt')))
        imprimir(P)
        figura(P, os.path.join(AQUI, 'prisma.png'))
        g = math.degrees
        C.guardar_json(os.path.join(AQUI, 'resultados_prisma.json'), dict(
            metodo='canto de 90° em ângulo fixo, sal acumulado', dn_dc=P['dn_dc'], u_dn_dc=P['u_dn_dc'],
            u_dn_dc_ajuste=P['u_dn_dc_ajuste'], u_dn_dc_sistematicos=P['sis'], dn_dc_ref=P['dn_dc_ref'],
            b=P['b'], c5=P['c5'], Dn5=P['Dn5'], u_Dn5=P['u_Dn5'], R_mm=P['G']['R'],
            i1_graus=g(P['i1']), D_agua_graus=g(P['D0']), i2_agua_graus=g(P['i2a']),
            n_agua_medido=P['n_med0'], A_verif_graus=g(P['A_calc']), A_usado_graus=g(P['A']),
            T=float(P['G']['T']), chi2nu=P['ajuste']['chi2nu']))
        print('Resultados: resultados_prisma.json')
    if not args.nao_mostrar:
        plt.show()


if __name__ == '__main__':
    main()
