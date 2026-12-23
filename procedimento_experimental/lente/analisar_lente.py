"""Lente de água (experiência C): Δn(c) da água salgada com um gobelé cilíndrico usado como lente.

Uso:  python analisar_lente.py                  (lê fotos/lente/liquidos.csv, medicoes.csv e registo.txt)
      python analisar_lente.py --teste          (sintéticas, laser fixo: a versão do documento de 18/12)
      python analisar_lente.py --teste-varios-h (sintéticas, laser a deslizar: versão antiga)
Ver README.txt.

VERSÃO DO DOCUMENTO (laser fixo, medicoes.csv com a coluna s_mm): o laser fica fixo a h ≈ 2 cm do
centro do gobelé e o ecrã a Z ≈ 1 m. Marca-se o ponto sem gobelé ("ref") e um ponto por líquido;
s = distância de cada marca à "ref". A água pura (n de tabela) dá h; cada marca dá o seu n pela
expressão exata (traçado de raios, com a parede de vidro); dn/dc pela reta Δn = (dn/dc)·c.

VERSÃO ANTIGA (medicoes.csv com h_mm e X_mm): laser a deslizar de espiga em espiga (8,0 mm) e
várias posições h por líquido; descrita abaixo.

Física: um cilindro de índice n é uma lente cilíndrica (f = nR/(2(n−1)) a partir do eixo). O código
não usa a aproximação paraxial: segue cada raio exatamente (lei de Snell nas paredes), por isso a
aberração para h grande entra no modelo:
    X(h) = X0 + traçado(h − h0; n, R_ef, Z)
A água pura é a calibração: com n(água) de tabela ajusta-se o raio efetivo R_ef (absorve a parede
de vidro e o erro do raio medido). Cada solução dá o seu n; Δn = n − n(água), c = m_sal/(m_sal+m_água).
dn/dc: reta pela origem com a matriz de covariância completa dos Δn (partilham R_ef, h0 e X0).
"""
import os
import sys
import csv
import math
import argparse
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from scipy.optimize import least_squares

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import comum as C  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(C.PASTA_FOTOS, 'lente')
DN_DT = 1.0e-4          # |dn/dT| da água perto de 20 °C, por °C
N_VIDRO = 1.47        # borossilicato (gobelés de laboratório)
CORES = ['#2a78d6', '#e07b39', '#3a9e5c', '#b54bb0', '#c9a227', '#6b6b6b']


# ---------- Traçado de raios ----------
def _refratar(d, nrm, n1, n2):
    """Direção refratada (vetores unitários; nrm aponta para o lado de onde vem a luz). NaN se RTI."""
    cos_i = -np.sum(d * nrm, axis=1)
    r = n1 / n2
    k = 1 - r ** 2 * (1 - cos_i ** 2)
    t = r * d + (r * cos_i - np.sqrt(np.where(k >= 0, k, np.nan)))[:, None] * nrm
    return t


def _ate_circulo(p, d, R, sair):
    """Avança cada raio até ao círculo de raio R (centro na origem): entrada ou saída."""
    b = np.sum(p * d, axis=1)
    disc = b ** 2 - (np.sum(p * p, axis=1) - R ** 2)
    s = np.sqrt(np.where(disc >= 0, disc, np.nan))
    t = -b + s if sair else -b - s
    return p + t[:, None] * d


def tracar(h, n, R, Z, e=0.0, n_vidro=N_VIDRO):
    """Posição no ecrã (plano x = Z) de raios que vêm de x = −∞ à altura lateral h (mm), através de um
    cilindro de raio interior R com líquido de índice n e parede de espessura e (0 = sem parede)."""
    h = np.atleast_1d(np.asarray(h, float))
    p = np.column_stack([np.full_like(h, -10 * (R + e + 1)), h])
    d = np.tile([1.0, 0.0], (len(h), 1))
    camadas = ([(R + e, 1.0, n_vidro), (R, n_vidro, n)] if e > 0 else [(R, 1.0, n)])
    for Rc, n1, n2 in camadas:                                    # entrada
        p = _ate_circulo(p, d, Rc, sair=False)
        d = _refratar(d, p / Rc, n1, n2)
    for Rc, n2, n1 in reversed(camadas):                          # saída (ordem inversa)
        p = _ate_circulo(p, d, Rc, sair=True)
        d = _refratar(d, -p / Rc, n1, n2)
    return p[:, 1] + (Z - p[:, 0]) * d[:, 1] / d[:, 0]


# ---------- Leitura ----------
def _csv(caminho):
    with open(caminho, encoding='utf-8-sig') as f:
        linhas = [l for l in f.read().splitlines() if l.strip() and not l.lstrip().startswith('#')]
    for row in csv.DictReader(linhas, delimiter=';'):
        yield {k.strip().lower(): (v or '').strip().replace(',', '.') for k, v in row.items() if k}


def ler(pasta):
    liq = {}
    for r in _csv(os.path.join(pasta, 'liquidos.csv')):
        if r.get('liquido') and r.get('sal_g') and r.get('agua_g'):
            liq[r['liquido']] = dict(m_sal=float(r['sal_g']), m_agua=float(r['agua_g']))
    med = [dict(liq=r['liquido'], h=float(r['h_mm']), X=float(r['x_mm']))
           for r in _csv(os.path.join(pasta, 'medicoes.csv'))
           if r.get('liquido') in liq and r.get('h_mm') and r.get('x_mm')]
    return liq, med


# ---------- Análise ----------
def analisar(liq, med, reg):
    Z = C.num(reg, 'z_mm')
    R0 = C.num(reg, 'r_copo_mm')
    if Z is None or R0 is None:
        raise SystemExit('Faltam no registo.txt da lente: Z_mm e/ou R_copo_mm.')
    e = C.num(reg, 'parede_mm', 0.0)
    nv = C.num(reg, 'n_vidro', N_VIDRO)
    T = C.num(reg, 't_c', 20.0)
    u = dict(Z=C.num(reg, 'u_z_mm', 3.0), X=C.num(reg, 'u_x_mm', 1.0), h=C.num(reg, 'u_h_mm', 0.1),
             e=C.num(reg, 'u_parede_mm', 0.3), nv=C.num(reg, 'u_n_vidro', 0.03),
             m=C.num(reg, 'u_balanca_g', 1.0), T=C.num(reg, 'u_t_c', 1.0))
    agua = [k for k, v in liq.items() if v['m_sal'] == 0]
    sais = sorted([k for k, v in liq.items() if v['m_sal'] > 0 and any(m['liq'] == k for m in med)],
                  key=lambda k: liq[k]['m_sal'] / (liq[k]['m_sal'] + liq[k]['m_agua']))
    if not agua or not any(m['liq'] == agua[0] for m in med):
        raise SystemExit('É preciso um líquido com sal_g = 0 (água pura) medido: é a calibração.')
    if not sais:
        raise SystemExit('Nenhuma solução salgada com medições.')
    agua = agua[0]
    med = [m for m in med if m['liq'] in [agua] + sais]
    h = np.array([m['h'] for m in med])
    X = np.array([m['X'] for m in med])
    idx = np.array([([agua] + sais).index(m['liq']) for m in med])    # 0 = água
    for k in [agua] + sais:
        if np.sum(idx == ([agua] + sais).index(k)) < 3:
            raise SystemExit(f'O líquido "{k}" precisa de pelo menos 3 posições h.')

    def modelo(p, Zv, nw, e=e, nv=nv):
        Rf, h0, X0 = p[:3]
        ns = np.concatenate([[nw], p[3:]])
        out = np.empty_like(h)
        for j, nj in enumerate(ns):
            s = idx == j
            out[s] = X0 + tracar(h[s] - h0, nj, Rf, Zv, e, nv)
        return out

    def ajustar(Zv, nw, sig, e=e, nv=nv):
        p0 = np.concatenate([[R0, 0.0, float(np.median(X[np.abs(h - np.median(h)) < 1e-6]))
                              if np.any(np.abs(h - np.median(h)) < 1e-6) else 0.0],
                             [nw + C.DN_DW_SAL * 100 * liq[k]['m_sal'] / (liq[k]['m_sal'] + liq[k]['m_agua'])
                              for k in sais]])
        sol = least_squares(lambda p: (X - modelo(p, Zv, nw, e, nv)) / sig, p0, x_scale='jac')
        return sol

    nw = C.n_agua(T)
    sig = np.full_like(X, u['X'])
    for _ in range(3):                                   # variância efetiva: u(h) × |dX/dh|
        sol = ajustar(Z, nw, sig)
        dXdh = (modelo(sol.x + np.r_[0, -0.05, 0, np.zeros(len(sais))], Z, nw) -
                modelo(sol.x + np.r_[0, 0.05, 0, np.zeros(len(sais))], Z, nw)) / 0.1
        sig = np.hypot(u['X'], dXdh * u['h'])
    sol = ajustar(Z, nw, sig)
    J = sol.jac
    nu = len(X) - len(sol.x)
    chi2 = float(np.sum(sol.fun ** 2))
    cov = np.linalg.inv(J.T @ J) * (max(1.0, chi2 / nu) if nu > 0 else 1.0)
    Rf, h0, X0 = sol.x[:3]
    ns = sol.x[3:]
    cov_n = cov[3:, 3:]

    c = np.array([100 * liq[k]['m_sal'] / (liq[k]['m_sal'] + liq[k]['m_agua']) for k in sais])
    u_c = np.array([100 * liq[k]['m_agua'] / (liq[k]['m_sal'] + liq[k]['m_agua']) ** 2 *
                    math.hypot(u['m'], u['m'] * liq[k]['m_sal'] / liq[k]['m_agua']) for k in sais])
    dn = ns - nw

    def declive(dn_, cov_):
        """Reta pela origem Δn = k·c por mínimos quadrados generalizados (covariância completa)."""
        k = float(np.sum(c * dn_ / np.diag(cov_)) / np.sum(c ** 2 / np.diag(cov_)))
        for _ in range(3):
            V = cov_ + np.diag((k * u_c) ** 2)
            Vi = np.linalg.inv(V)
            uk2 = 1 / float(c @ Vi @ c)
            k = uk2 * float(c @ Vi @ dn_)
        r = dn_ - k * c
        chi2k = float(r @ Vi @ r)
        return k, math.sqrt(uk2), chi2k, V

    k, u_k_aj, chi2k, V = declive(dn, cov_n)
    # sistemáticos: refazer o ajuste com cada entrada a ±1σ (Z, T da água, parede e vidro)
    def k_com(Zv=Z, nwv=nw, ev=e, nvv=nv):
        s = ajustar(Zv, nwv, sig, ev, nvv)
        Jv = s.jac
        cv = np.linalg.inv(Jv.T @ Jv)[3:, 3:]
        return declive(s.x[3:] - nwv, cv)[0]
    sis = dict(Z=abs(k_com(Zv=Z + u['Z']) - k_com(Zv=Z - u['Z'])) / 2,
               T=abs(k_com(nwv=nw + DN_DT * u['T']) - k_com(nwv=nw - DN_DT * u['T'])) / 2,
               parede=abs(k_com(ev=e + u['e']) - k_com(ev=max(e - u['e'], 0.0))) / 2,
               n_vidro=abs(k_com(nvv=nv + u['nv']) - k_com(nvv=nv - u['nv'])) / 2 if e > 0 else 0.0)
    u_k = math.sqrt(u_k_aj ** 2 + sum(v ** 2 for v in sis.values()))
    nuk = len(c) - 1
    c5 = C.num(reg, 'c_b_pct', 5.0)
    u_c5 = C.num(reg, 'u_c_b_pct', 0.02)
    return dict(liquidos=[agua] + sais, idx=idx, h=h, X=X, sig=sig, res=sol.fun, modelo=modelo, p=sol.x,
                Z=Z, e=e, nv=nv, T=T, nw=nw, R0=R0, Rf=Rf, u_Rf=math.sqrt(cov[0, 0]), h0=h0, X0=X0,
                chi2=chi2, nu=nu, sais=sais, c=c, u_c=u_c, n=ns, u_n=np.sqrt(np.diag(cov_n)),
                dn=dn, u_dn=np.sqrt(np.diag(V)), dn_dc=k, u_dn_dc=u_k, u_dn_dc_ajuste=u_k_aj, sis=sis,
                chi2k=chi2k, nuk=nuk, dn_dc_ref=C.DN_DW_SAL, c5=c5, Dn5=k * c5,
                u_Dn5=math.hypot(u_k * c5, k * u_c5), f=nw * Rf / (2 * (nw - 1)))


def imprimir(P):
    print(f"Z = {P['Z']:.0f} mm, parede = {P['e']:.1f} mm (n = {P['nv']:.2f}), T = {P['T']:.1f} °C, n(água) de tabela = {P['nw']:.4f}")
    print(f"Calibração com água: R_ef = {P['Rf']:.2f} ± {P['u_Rf']:.2f} mm (medido {P['R0']:.1f} mm), "
          f"f = {P['f']:.1f} mm do eixo; h0 = {P['h0']:+.2f} mm, X0 = {P['X0']:+.1f} mm")
    print(f"Ajuste de X(h): χ²/ν = {P['chi2']:.1f}/{P['nu']} = {P['chi2'] / max(P['nu'], 1):.2f}")
    for k, ci, uc, n, un, d, ud in zip(P['sais'], P['c'], P['u_c'], P['n'], P['u_n'], P['dn'], P['u_dn']):
        print(f"   {k:>8s}: c = {ci:5.2f} ± {uc:.2f} %, n = {n:.5f} ± {un:.5f}, Δn = {d * 1e3:6.3f} ± "
              f"{ud * 1e3:.3f} ×10⁻³  (tabela {P['dn_dc_ref'] * ci * 1e3:.3f})")
    print(f"dn/dc = {P['dn_dc']:.3e} ± {P['u_dn_dc']:.1e} por %   [reta pela origem, χ²/ν = "
          f"{P['chi2k']:.1f}/{P['nuk']}]")
    print('   ajuste ± {:.1e}; '.format(P['u_dn_dc_ajuste']) +
          '; '.join(f'{k} ± {v:.1e}' for k, v in P['sis'].items()))
    print(f"   referência ≈ {P['dn_dc_ref']:.2e} por %  ->  z = "
          f"{C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref']):+.1f}")
    print(f"Δn(c = {P['c5']:.2f} %) = {P['Dn5']:.5f} ± {P['u_Dn5']:.5f}   -> vai para a experiência B (sal)")


def figura(P, nome_fig):
    fig, eixos = plt.subplots(2, 2, figsize=(11, 5.6), sharex='col',
                              gridspec_kw=dict(height_ratios=[3, 1], hspace=0.06, wspace=0.28))
    (ax, bx), (ar, br) = eixos
    hh = np.linspace(P['h'].min() - 2, P['h'].max() + 2, 200)
    for j, nome in enumerate(P['liquidos']):
        s = P['idx'] == j
        cor = CORES[j % len(CORES)]
        nj = P['nw'] if j == 0 else P['n'][j - 1]
        lab = 'água (calibração)' if j == 0 else f"{nome}: c = {P['c'][j - 1]:.1f} %"
        ax.errorbar(P['h'][s], P['X'][s], yerr=P['sig'][s], fmt='o', color=cor, capsize=3, ms=4, label=lab)
        ax.plot(hh, P['X0'] + tracar(hh - P['h0'], nj, P['Rf'], P['Z'], P['e'], P['nv']), '-', color=cor, lw=1)
        ar.plot(P['h'][s], P['res'][s], 'o', color=cor, ms=4)
    ax.set_ylabel('posição no ecrã X (mm)')
    ax.legend(fontsize=8, frameon=False)
    ax.grid(alpha=.3)
    ax.set_title('Pontos no ecrã e traçado de raios ajustado', fontsize=10)
    ar.axhline(0, color='k', lw=1)
    lim = max(3, 1.2 * np.nanmax(np.abs(P['res'])))
    ar.set_ylim(-lim, lim)
    ar.set_ylabel('resíduo (σ)')
    ar.set_xlabel('posição do laser h (mm)')
    ar.grid(alpha=.3)

    bx.errorbar(P['c'], P['dn'] * 1e3, yerr=P['u_dn'] * 1e3, xerr=P['u_c'], fmt='o', color=CORES[0],
                capsize=3, label='soluções (Δn ± u)')
    cc = np.linspace(0, P['c'].max() * 1.08, 50)
    bx.plot(cc, P['dn_dc'] * cc * 1e3, 'k-', lw=1.3, label='reta pela origem')
    bx.plot(cc, P['dn_dc_ref'] * cc * 1e3, '--', color='0.5', lw=1, label='referência')
    bx.set_ylabel('Δn = n(c) − n(água)  (×10⁻³)')
    bx.legend(fontsize=8, loc='upper left', frameon=False)
    bx.grid(alpha=.3)
    bx.set_title('Índice contra a concentração', fontsize=10)
    z = C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref'])
    txt = (f"dn/dc = ({P['dn_dc'] * 1e3:.2f} ± {P['u_dn_dc'] * 1e3:.2f})×10⁻³ por %\n"
           f"χ²/ν = {P['chi2k']:.1f}/{P['nuk']}\n"
           f"referência {P['dn_dc_ref'] * 1e3:.2f}×10⁻³:  z = {z:+.1f}\n"
           f"R_ef = {P['Rf']:.1f} mm, Z = {P['Z']:.0f} mm")
    bx.text(0.97, 0.04, txt, transform=bx.transAxes, fontsize=9, ha='right', va='bottom',
            bbox=dict(boxstyle='round', fc='white', ec='0.7'))
    rb = (P['dn'] - P['dn_dc'] * P['c']) / P['u_dn']
    br.axhline(0, color='k', lw=1)
    br.plot(P['c'], rb, 'o', color=CORES[0])
    lim = max(3, 1.2 * np.nanmax(np.abs(rb)))
    br.set_ylim(-lim, lim)
    br.set_ylabel('resíduo (σ)')
    br.set_xlabel('concentração c (% em massa)')
    br.grid(alpha=.3)
    fig.align_ylabels()
    C.virgulas(fig)
    fig.savefig(nome_fig, dpi=200, bbox_inches='tight')
    print(f'Figura: {os.path.basename(nome_fig)}')


def sinteticas(rng):
    """Gobelé R = 35 mm com parede de 1,8 mm (registada como 2 mm), Z = 0,5 m,
    soluções a 0, 5, 10 e 15 %, h de −24 a +24 mm de 8 em 8 mm, leitura ±1 mm, dn/dc = 1,8e-3."""
    R, e, Z, k, T = 35.0, 1.8, 500.0, 1.8e-3, 21.0
    nw = C.n_agua(T)
    liq, med = {}, []
    for nome, ms, ma in (('agua', 0, 300), ('s5', 15.8, 300), ('s10', 33.3, 300), ('s15', 52.9, 300),
                         ('s20', 75.0, 300)):
        liq[nome] = dict(m_sal=ms, m_agua=ma)
        n = nw + k * 100 * ms / (ms + ma)
        hs = np.arange(-24, 25, 8.0)   # 7 posições, de espiga em espiga
        Xs = 3.0 + tracar(hs - 0.7 + rng.normal(0, 0.1, len(hs)), n, R, Z, e) + rng.normal(0, 1.0, len(hs))
        med += [dict(liq=nome, h=float(a), X=float(b)) for a, b in zip(hs, Xs)]
    reg = {'z_mm': f'{Z:.0f}', 'r_copo_mm': '35', 'parede_mm': '2', 't_c': f'{T}'}
    return liq, med, reg, k


# ---------- Versão do documento (18/12): laser FIXO, um ponto por líquido ----------
def s_ecra(h, n, R, Z, e=0.0, nv=N_VIDRO):
    """Distância s (mm) no ecrã entre a referência (sem gobelé, em X = h) e o ponto com gobelé."""
    return float(h - tracar([h], n, R, Z, e, nv)[0])


def _resolver(f, a, b):
    from scipy.optimize import brentq
    return brentq(f, a, b, xtol=1e-10)


def ler_fixo(pasta):
    """liquidos.csv (liquido;sal_g;agua_g) e medicoes.csv (liquido;s_mm[;serie])."""
    liq = {}
    for r in _csv(os.path.join(pasta, 'liquidos.csv')):
        if r.get('liquido') and r.get('sal_g') and r.get('agua_g'):
            liq[r['liquido']] = dict(m_sal=float(r['sal_g']), m_agua=float(r['agua_g']))
    med = []
    for r in _csv(os.path.join(pasta, 'medicoes.csv')):
        if r.get('liquido') not in liq:
            continue
        if r.get('s_mm'):
            med.append(dict(liq=r['liquido'], s=float(r['s_mm']), serie=r.get('serie', ''), rel=False))
        elif r.get('ds_mm'):        # distância à marca "pura" da mesma série (sem a "ref")
            med.append(dict(liq=r['liquido'], s=float(r['ds_mm']), serie=r.get('serie', ''), rel=True))
    return liq, med


def e_fixo(pasta):
    """True se o medicoes.csv tiver a coluna s_mm (versão com o laser fixo)."""
    f = os.path.join(pasta, 'medicoes.csv')
    if not os.path.exists(f):
        return False
    with open(f, encoding='utf-8-sig') as fh:
        cab = [l for l in fh.read().splitlines() if l.strip() and not l.lstrip().startswith('#')]
    return bool(cab) and ('s_mm' in cab[0].lower() or 'ds_mm' in cab[0].lower())


def analisar_fixo(liq, med, reg):
    """Calibração com água pura (resolve h), depois n de cada marca e reta Δn = (dn/dc)·c."""
    Z, Dext = C.num(reg, 'z_mm'), C.num(reg, 'diametro_ext_mm')
    if Z is None or Dext is None:
        raise SystemExit('Faltam no registo.txt da lente: Z_mm e/ou diametro_ext_mm.')
    e = C.num(reg, 'parede_mm', 0.0)
    nv = C.num(reg, 'n_vidro', N_VIDRO)
    T = C.num(reg, 't_c', 20.0)
    u = dict(Z=C.num(reg, 'u_z_mm', 2.0), D=C.num(reg, 'u_diametro_mm', 0.5), e=C.num(reg, 'u_parede_mm', 0.3),
             nv=C.num(reg, 'u_n_vidro', 0.03), T=C.num(reg, 'u_t_c', 1.0), m=C.num(reg, 'u_balanca_g', 1.0),
             s=C.num(reg, 'u_s_mm', 1.0))
    rel = any(m.get('rel') for m in med)
    h_dado, u_h = C.num(reg, 'h_mm'), C.num(reg, 'u_h_mm', 3.0)
    if rel:
        # Sem a marca "ref": só há distâncias à "pura" de cada série. O h não se calibra; vem do
        # registo (h_mm ± u_h_mm) e a água pura de cada série fica, por definição, em Δn = 0.
        if h_dado is None:
            raise SystemExit('As medições são ds_mm (sem a "ref"): é preciso h_mm no registo.')
        med = [m for m in med if liq[m['liq']]['m_sal'] > 0]
    agua = [m for m in med if liq[m['liq']]['m_sal'] == 0]
    sal = [m for m in med if liq[m['liq']]['m_sal'] > 0]
    if not agua and not rel:
        raise SystemExit('É preciso pelo menos uma marca com água pura (sal_g = 0): é a calibração.')
    if len({m['liq'] for m in sal}) < 2:
        raise SystemExit('São precisas pelo menos 2 soluções salgadas com marcas.')
    s = np.array([m['s'] for m in med])
    c = np.array([100 * liq[m['liq']]['m_sal'] / (liq[m['liq']]['m_sal'] + liq[m['liq']]['m_agua']) for m in med])
    u_c = np.array([100 * liq[m['liq']]['m_agua'] / (liq[m['liq']]['m_sal'] + liq[m['liq']]['m_agua']) ** 2 *
                    u['m'] * math.hypot(1, liq[m['liq']]['m_sal'] / liq[m['liq']]['m_agua'])
                    if liq[m['liq']]['m_sal'] > 0 else 0.0 for m in med])
    # incerteza de leitura: a do registo, ou a dispersão real entre repetições do mesmo líquido, se maior
    grupos = {}
    for m in med:
        grupos.setdefault(m['liq'], []).append(m['s'])
    devs = [x - np.mean(v) for v in grupos.values() if len(v) > 1 for x in v]
    gl = sum(len(v) - 1 for v in grupos.values() if len(v) > 1)
    s_rep = math.sqrt(sum(d ** 2 for d in devs) / gl) if gl > 0 else 0.0
    u_s = max(u['s'], s_rep)
    s_agua = np.array([m['s'] for m in agua]) if agua else np.array([0.0])
    nw0 = C.n_agua(T)

    def calcula(Zv=Z, R=Dext / 2 - e, ev=e, nvv=nv, nw=nw0, sw=float(np.mean(s_agua)), hv=h_dado):
        if rel:
            h = hv
            alvo = s + s_ecra(h, nw, R, Zv, ev, nvv)
        else:
            h = _resolver(lambda hh: s_ecra(hh, nw, R, Zv, ev, nvv) - sw, 0.05 * R, 0.9 * R)
            alvo = s
        n = np.array([_resolver(lambda nn: s_ecra(h, nn, R, Zv, ev, nvv) - si, 1.25, 1.60) for si in alvo])
        dnds = np.array([1 / ((s_ecra(h, ni + 1e-5, R, Zv, ev, nvv) - s_ecra(h, ni - 1e-5, R, Zv, ev, nvv)) / 2e-5)
                         for ni in n])
        dn = n - nw
        k = float(np.sum(c * dn) / np.sum(c ** 2))
        for _ in range(3):                                     # reta pela origem, variância efetiva
            ud = np.hypot(dnds * u_s, k * u_c)
            w = 1 / ud ** 2
            k = float(np.sum(w * c * dn) / np.sum(w * c ** 2))
        uk = 1 / math.sqrt(np.sum(w * c ** 2))
        chi2 = float(np.sum(w * (dn - k * c) ** 2))
        return dict(h=h, n=n, dn=dn, ud=ud, dnds=dnds, k=k, uk=uk, chi2=chi2)

    R0 = Dext / 2 - e
    B = calcula()
    nu = len(s) - 1
    u_k_aj = B['uk'] * math.sqrt(max(1.0, B['chi2'] / nu)) if nu > 0 else B['uk']

    def efeito(**kw):
        (nome, (a, b)), = kw.items()
        return abs(calcula(**{nome: a})['k'] - calcula(**{nome: b})['k']) / 2
    sw = float(np.mean(s_agua))
    sis = dict(h=efeito(hv=(h_dado + u_h, h_dado - u_h))) if rel else \
        dict(agua=efeito(sw=(sw + u_s / math.sqrt(len(s_agua)), sw - u_s / math.sqrt(len(s_agua)))))
    sis.update(dict(
               Z=efeito(Zv=(Z + u['Z'], Z - u['Z'])),
               R=efeito(R=(R0 + math.hypot(u['D'] / 2, u['e']), R0 - math.hypot(u['D'] / 2, u['e']))),
               n_vidro=efeito(nvv=(nv + u['nv'], nv - u['nv'])) if e > 0 else 0.0,
               T=efeito(nw=(nw0 + DN_DT * u['T'], nw0 - DN_DT * u['T']))))
    u_k = math.sqrt(u_k_aj ** 2 + sum(v ** 2 for v in sis.values()))
    c5 = C.num(reg, 'c_b_pct', 5.0)
    u_c5 = C.num(reg, 'u_c_b_pct', 0.02)
    return dict(rel=rel, u_h=u_h, med=med, s=s, c=c, u_c=u_c, u_s=u_s, s_rep=s_rep, Z=Z, R=R0, e=e, nv=nv, T=T, nw=nw0,
                s_agua=s_agua, **B, nu=nu, dn_dc=B['k'], u_dn_dc=u_k, u_dn_dc_ajuste=u_k_aj, sis=sis,
                dn_dc_ref=C.DN_DW_SAL, c5=c5, Dn5=B['k'] * c5, u_Dn5=math.hypot(u_k * c5, B['k'] * u_c5))


def imprimir_fixo(P):
    print(f"Z = {P['Z']:.0f} mm, raio interior R = {P['R']:.1f} mm (parede {P['e']:.1f} mm), "
          f"T = {P['T']:.1f} °C, n(água) = {P['nw']:.4f}")
    if P['rel']:
        print(f"Sem a marca 'ref': h = {P['h']:.1f} ± {P['u_h']:.1f} mm dado no registo; s medido a partir da "
              f"marca de água pura de cada série")
    else:
        print(f"Calibração com água pura: s = {', '.join(f'{x:.1f}' for x in P['s_agua'])} mm -> h = {P['h']:.2f} mm")
    print(f"Leitura: u(s) = {P['u_s']:.2f} mm (registo, ou dispersão entre repetições = {P['s_rep']:.2f} mm); "
          f"1 mm em s ≈ {np.median(P['dnds']):.2e} em n")
    for m, ci, si, ni, d, ud in zip(P['med'], P['c'], P['s'], P['n'], P['dn'], P['ud']):
        print(f"   {m['liq']:>6s}{(' ' + m['serie']) if m['serie'] else '':4s}: c = {ci:5.2f} %, s = {si:6.1f} mm, "
              f"n = {ni:.5f}, Δn = {d * 1e3:6.2f} ± {ud * 1e3:.2f} ×10⁻³")
    print(f"dn/dc = {P['dn_dc']:.3e} ± {P['u_dn_dc']:.1e} por %   [reta pela origem, χ² = {P['chi2']:.1f}/{P['nu']}]")
    print('   ajuste ± {:.1e}; '.format(P['u_dn_dc_ajuste']) +
          '; '.join(f'{k} ± {v:.1e}' for k, v in P['sis'].items()))
    print(f"   referência ≈ {P['dn_dc_ref']:.2e} por %  ->  z = "
          f"{C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref']):+.1f}")
    print(f"Δn(c = {P['c5']:.2f} %) = {P['Dn5']:.5f} ± {P['u_Dn5']:.5f}   -> vai para a experiência B (sal)")


def figura_fixo(P, nome_fig):
    fig, (ax, ar) = plt.subplots(2, 1, figsize=(6.4, 5.6), sharex=True,
                                 gridspec_kw=dict(height_ratios=[3, 1], hspace=0.06))
    series = sorted({m['serie'] for m in P['med']})
    res = (P['dn'] - P['dn_dc'] * P['c']) / P['ud']
    for j, se in enumerate(series):
        sel = np.array([m['serie'] == se for m in P['med']])
        dx = (j - (len(series) - 1) / 2) * 0.25          # pequeno desvio em c só para se verem as barras
        ax.errorbar(P['c'][sel] + dx, P['dn'][sel] * 1e3, yerr=P['ud'][sel] * 1e3, xerr=P['u_c'][sel],
                    fmt='osD^v'[j % 5], color=CORES[j % len(CORES)], capsize=3, ms=5,
                    label=f'série {se}' if se else 'marcas')
        ar.plot(P['c'][sel] + dx, res[sel], 'osD^v'[j % 5], color=CORES[j % len(CORES)], ms=5)
    cc = np.linspace(0, P['c'].max() * 1.05, 50)
    ax.plot(cc, P['dn_dc'] * cc * 1e3, 'k-', lw=1.3, label='ajuste: reta pela origem')
    ax.plot(cc, P['dn_dc_ref'] * cc * 1e3, '--', color='0.5', lw=1, label='referência')
    ax.set_ylabel('Δn = n(c) − n(água)  (×10⁻³)')
    ax.grid(alpha=.3)
    ax.legend(fontsize=9, loc='upper left', frameon=False)
    z = C.z_score(P['dn_dc'], P['u_dn_dc'], P['dn_dc_ref'])
    linhas = [r"$\mathrm{d}n/\mathrm{d}c$ = " + f"({P['dn_dc'] * 1e3:.1f} ± {P['u_dn_dc'] * 1e3:.1f}) × 10⁻³ por %",
              r"$\chi^2/\nu$ = " + f"{P['chi2']:.1f} / {P['nu']} = {P['chi2'] / max(P['nu'], 1):.2f}",
              f"z = {abs(z):.2f}   (referência {P['dn_dc_ref'] * 1e3:.2f} × 10⁻³)"]
    if P['rel']:
        linhas.append(f"h = ({P['h']:.0f} ± {P['u_h']:.0f}) mm,   Z = {P['Z'] / 1000:.1f} m")
    ax.text(0.975, 0.045, '\n'.join(linhas), transform=ax.transAxes, fontsize=9, ha='right', va='bottom',
            multialignment='left', linespacing=1.5,
            bbox=dict(boxstyle='round,pad=0.6', fc='white', ec='0.75', lw=0.8))
    ar.axhline(0, color='k', lw=1)
    lim = max(3, 1.2 * np.nanmax(np.abs(res)))
    ar.set_ylim(-lim, lim)
    ar.set_ylabel('resíduo (σ)')
    ar.set_xlabel('concentração c (% em massa)')
    ar.grid(alpha=.3)
    fig.align_ylabels()
    C.virgulas(fig)
    fig.savefig(nome_fig, dpi=200, bbox_inches='tight')
    print(f'Figura: {os.path.basename(nome_fig)}')


def sinteticas_fixo(rng):
    """Documento de 18/12: gobelé de raio interior 40 mm com parede de 1,8 mm (registada como 2 mm),
    h = 20 mm, Z = 1 m, 500 g de 0/5/10/15/20 %, duas séries e água no fim. Leitura ±1 mm e
    recolocação do gobelé ±0,1 mm (≈ 1,5 mm em s)."""
    Ri, e, h, Z, k, T = 40.0, 1.8, 20.0, 1000.0, 1.8e-3, 21.0
    nw = C.n_agua(T)
    liq = {'0': dict(m_sal=0, m_agua=500), '5': dict(m_sal=25, m_agua=475), '10': dict(m_sal=50, m_agua=450),
           '15': dict(m_sal=75, m_agua=425), '20': dict(m_sal=100, m_agua=400)}
    med = []
    for serie in ('a', 'b'):
        for nome, L in liq.items():
            n = nw + k * 100 * L['m_sal'] / (L['m_sal'] + L['m_agua'])
            med.append(dict(liq=nome, serie=serie, s=s_ecra(h + rng.normal(0, 0.1), n, Ri, Z, e) + rng.normal(0, 1.0)))
    med.append(dict(liq='0', serie='fim', s=s_ecra(h + rng.normal(0, 0.1), nw, Ri, Z, e) + rng.normal(0, 1.0)))
    reg = {'z_mm': '1000', 'diametro_ext_mm': f'{2 * (Ri + e):.1f}', 'parede_mm': '2', 't_c': f'{T}'}
    reg['diametro_ext_mm'] = f'{2 * (Ri + 2.0):.1f}'      # medido com a parede registada (2 mm): R = 40
    return liq, med, reg, k


def main():
    ap = argparse.ArgumentParser(description='Lente de água (gobelé): dn/dc e Δn(5 %%)')
    ap.add_argument('--pasta', default=PASTA, help='pasta com liquidos.csv, medicoes.csv e registo.txt')
    ap.add_argument('--teste', action='store_true', help='medições sintéticas, laser fixo (dn/dc = 1,8e-3 por %%)')
    ap.add_argument('--teste-varios-h', action='store_true', help='medições sintéticas, laser a deslizar')
    ap.add_argument('--nao-mostrar', action='store_true')
    args = ap.parse_args()
    if args.nao_mostrar:
        matplotlib.use('Agg')
    if args.teste:
        liq, med, reg, k = sinteticas_fixo(np.random.default_rng(5))
        P = analisar_fixo(liq, med, reg)
        imprimir_fixo(P)
        print(f"\nTESTE: dn/dc recuperado {P['dn_dc']:.3e} (verdadeiro {k:.3e}), "
              f"z = {C.z_score(P['dn_dc'], P['u_dn_dc'], k):+.1f}")
        figura_fixo(P, os.path.join(AQUI, 'lente_teste.png'))
    elif args.teste_varios_h:
        liq, med, reg, k = sinteticas(np.random.default_rng(5))
        P = analisar(liq, med, reg)
        imprimir(P)
        print(f"\nTESTE: dn/dc recuperado {P['dn_dc']:.3e} (verdadeiro {k:.3e}), "
              f"z = {C.z_score(P['dn_dc'], P['u_dn_dc'], k):+.1f}")
        figura(P, os.path.join(AQUI, 'lente_teste.png'))
    elif e_fixo(args.pasta):
        liq, med = ler_fixo(args.pasta)
        P = analisar_fixo(liq, med, C.ler_registo(os.path.join(args.pasta, 'registo.txt')))
        imprimir_fixo(P)
        figura_fixo(P, os.path.join(AQUI, 'lente.png'))
        C.guardar_json(os.path.join(AQUI, 'resultados_lente.json'), dict(
            metodo='gobelé como lente cilíndrica, laser fixo, soluções preparadas à parte', dn_dc=P['dn_dc'],
            u_dn_dc=P['u_dn_dc'], u_dn_dc_ajuste=P['u_dn_dc_ajuste'], u_dn_dc_sistematicos=P['sis'],
            dn_dc_ref=P['dn_dc_ref'], c5=P['c5'], Dn5=P['Dn5'], u_Dn5=P['u_Dn5'], h_mm=P['h'],
            R_mm=P['R'], Z_mm=P['Z'], T=P['T'], u_s_mm=P['u_s'], chi2=P['chi2'], nu=P['nu'],
            marcas=[dict(liquido=m['liq'], serie=m['serie'], c=float(ci), s=float(si), n=float(ni),
                         dn=float(d), u_dn=float(ud))
                    for m, ci, si, ni, d, ud in zip(P['med'], P['c'], P['s'], P['n'], P['dn'], P['ud'])]))
        print('Resultados: resultados_lente.json')
    else:
        for f in ('liquidos.csv', 'medicoes.csv'):
            if not os.path.exists(os.path.join(args.pasta, f)):
                raise SystemExit(f'Não existe {os.path.join(args.pasta, f)} (ver README.txt).')
        liq, med = ler(args.pasta)
        P = analisar(liq, med, C.ler_registo(os.path.join(args.pasta, 'registo.txt')))
        imprimir(P)
        figura(P, os.path.join(AQUI, 'lente.png'))
        C.guardar_json(os.path.join(AQUI, 'resultados_lente.json'), dict(
            metodo='gobelé como lente cilíndrica, soluções preparadas à parte', dn_dc=P['dn_dc'],
            u_dn_dc=P['u_dn_dc'], u_dn_dc_ajuste=P['u_dn_dc_ajuste'], u_dn_dc_sistematicos=P['sis'],
            dn_dc_ref=P['dn_dc_ref'], c5=P['c5'], Dn5=P['Dn5'], u_Dn5=P['u_Dn5'],
            R_ef_mm=P['Rf'], u_R_ef_mm=P['u_Rf'], R_copo_mm=P['R0'], Z_mm=P['Z'], T=P['T'],
            solucoes=[dict(nome=k, c=float(ci), n=float(n), u_n=float(un), dn=float(d), u_dn=float(ud))
                      for k, ci, n, un, d, ud in zip(P['sais'], P['c'], P['n'], P['u_n'], P['dn'], P['u_dn'])],
            chi2nu_Xh=P['chi2'] / max(P['nu'], 1), chi2_reta=P['chi2k'], nu_reta=P['nuk']))
        print('Resultados: resultados_lente.json')
    if not args.nao_mostrar:
        plt.show()


if __name__ == '__main__':
    main()
