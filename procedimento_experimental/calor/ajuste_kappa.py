"""κ a partir das fotos tiradas à mão a 9/12 (medições 1 e 2), medidas pela grelha do papel.

Medição 2 (resultado principal): em cada foto, δ = quanto a ponta de baixo da linha desce em
relação à referência (água misturada). Ajuste da equação (10) com κ, t0 e d livres:
    δ(t) = Z·L·Δn / √(4πκ(t + t0)) · exp(−d² / 4κ(t + t0))
Medição 1 (verificação): a linha só fica completa ao fim de algum tempo; dá o intervalo desse
tempo e a estimativa de ordem de grandeza de κ.

Antes: .\\converter_fotos.ps1 (HEIC/DNG -> fotos/calor/png/ + horas.csv).
Uso:   python ajuste_kappa.py
Gera:  calor_medicao2_ajuste.png, calor_medicao1_tracos.png, resultados_calor_fotos.json
"""
import os
import sys
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit, minimize_scalar
from scipy.ndimage import uniform_filter1d

import grelha

if hasattr(sys.stdout, 'reconfigure'):      # consola do Windows: aceitar Δ, κ, σ
    sys.stdout.reconfigure(encoding='utf-8')

AQUI = os.path.dirname(os.path.abspath(__file__))
FOTOS = os.path.join(AQUI, '..', '..', 'fotos', 'calor')
PNG = os.path.join(FOTOS, 'png')

# Referência: água já misturada (IMG_6892, 13:31:55), tirada de longe -> linhas de 5 mm
REFERENCIA = os.path.join(FOTOS, 'referencia_mistura_IMG_6892.jpeg')
REF_GRELHA = dict(pmin=35, pmax=70, mm_por_periodo=5)

# Montagem (registo es1_frasco): Z medido do centro do frasco
Z, U_Z = 1000 - 97 / 2 + 97 / (2 * 1.333), 2.0      # Z_ef (mm)
L, U_L = 97.0, 0.5                                  # mm
DN, U_DN = 4.6e-3, 0.46e-3                          # n(18 °C) − n(53 °C), tabela; ±10 % (arrefecimento)
K_TAB = 1.43e-7                                     # m²/s, água a ~20–35 °C

# Fotos excluídas do ajuste, com o motivo
EXCLUIR = {'t5_medicao2': 'δ volta a subir (7,9 -> 9,7 mm); a difusão só deixa o pico descer'}
JANELAS = (None, 20, 25, 30)    # alinhamentos testados: ponta de cima, ou ajuste vertical em u < 20/25/30 mm
U_RUIDO = 1.0                   # mm, ruído do método da grelha (traços repetidos diferem ~0,5–0,8 mm rms)


def horas():
    out = {}
    with open(os.path.join(PNG, 'horas.csv'), encoding='utf-8-sig') as f:
        next(f)
        for linha in f:
            n, h = linha.strip().split(';')
            hh, mm, ss = map(int, h.split(':'))
            out[n] = hh * 3600 + mm * 60 + ss
    return out


def medicao(n_med, H):
    """Fotos da medição n_med ordenadas, com t (s) desde a foto t0 (ou 'to')."""
    nomes = sorted((n for n in H if n.endswith(f'_medicao{n_med}')), key=lambda n: H[n])
    zero = [n for n in nomes if n.split('_')[0] in ('t0', 'to')][0]
    return [(n, H[n] - H[zero]) for n in nomes]


def tracos(lista):
    out = {}
    for n, t in lista:
        tr = grelha.tracar(os.path.join(PNG, n + '.png'))
        out[n] = dict(t=t, u=tr['u'], v=tr['v'], px_mm=tr['px_por_mm'])
        print(f'  {n:14s} t = {t/60:5.1f} min   {np.ptp(tr["u"]):5.1f} × {np.ptp(tr["v"]):4.1f} mm   '
              f'{tr["px_por_mm"].min():.0f}–{tr["px_por_mm"].max():.0f} px/mm')
    return out


def delta(tr, ref):
    """δ máximo da ponta de baixo em relação à referência, para cada alinhamento vertical."""
    ur, vr = ref['u'] - ref['u'][0], ref['v'] - ref['v'][0]
    o = np.argsort(ur)
    ur, vr = ur[o], uniform_filter1d(vr[o], 7)
    u, v = tr['u'] - tr['u'][0], tr['v'] - tr['v'][0]
    res = []
    for uc in JANELAS:
        dv = 0.0
        if uc is not None:
            k = u < uc
            dv = minimize_scalar(lambda q: np.mean((v[k] + q - np.interp(u[k], ur, vr)) ** 2)).x
        res.append(np.max(v + dv - np.interp(u, ur, vr)))
    return np.array(res)


def modelo(t, k7, t0, d, Z=Z, L=L, Dn=DN):
    """Equação (10); k7 = κ em 10⁻⁷ m²/s, t e t0 em s, d e δ em mm."""
    s2 = 2 * k7 * 0.1 * (t + t0)
    return Z * L * Dn / np.sqrt(2 * np.pi * s2) * np.exp(-d ** 2 / (2 * s2))


def ajustar(t, d, u, **kw):
    p, C = curve_fit(lambda t, k, t0, dd: modelo(t, k, t0, dd, **kw), t, d, p0=[1.4, 300, 9],
                     sigma=u, absolute_sigma=True, bounds=([0.01, 0, 0], [20, 1e4, 60]))
    return p, C


def medicao2(H, ref):
    print('\nMEDIÇÃO 2')
    tr = tracos(medicao(2, H))
    nomes = list(tr)
    t = np.array([tr[n]['t'] for n in nomes], float)
    D = np.array([delta(tr[n], ref) for n in nomes])
    d, u = D.mean(1), np.hypot(U_RUIDO, D.std(1, ddof=1))
    usa = np.array([n not in EXCLUIR for n in nomes])
    for n, ti, di, ui in zip(nomes, t, d, u):
        print(f'  {n:14s} t = {ti/60:5.1f} min   δ = {di:5.1f} ± {ui:.1f} mm' +
              (f'   EXCLUÍDA: {EXCLUIR[n]}' if n in EXCLUIR else ''))
    p, C = ajustar(t[usa], d[usa], u[usa])
    up = np.sqrt(np.diag(C))
    sis = {nome: abs(ajustar(t[usa], d[usa], u[usa], **kw)[0][0] - p[0])
           for nome, kw in (('Dn', dict(Dn=DN + U_DN)), ('Z', dict(Z=Z + U_Z)), ('L', dict(L=L + U_L)))}
    uk = np.sqrt(up[0] ** 2 + sum(v ** 2 for v in sis.values()))
    chi2 = float(np.sum(((d[usa] - modelo(t[usa], *p)) / u[usa]) ** 2))
    nu = int(usa.sum() - 3)
    z = abs(p[0] * 1e-7 - K_TAB) / (uk * 1e-7)
    p0, C0 = curve_fit(lambda t, k, t0: modelo(t, k, t0, 0), t[usa], d[usa], p0=[1, 1000],
                       sigma=u[usa], absolute_sigma=True)
    print(f'  κ = ({p[0]:.2f} ± {uk:.2f}) × 10⁻⁷ m²/s  [ajuste ± {up[0]:.2f}; ' +
          ', '.join(f'{k} ± {v:.2f}' for k, v in sis.items()) + ']')
    print(f'  d = {p[2]:.1f} ± {up[2]:.1f} mm, t0 = {p[1]:.0f} ± {up[1]:.0f} s, χ²/ν = {chi2:.2f}/{nu}, '
          f'z (tabela) = {z:.2f}')
    print(f'  caso-limite d = 0 (6b): κ = ({p0[0]:.2f} ± {np.sqrt(C0[0, 0]):.2f}) × 10⁻⁷ m²/s')

    # figura: unidades, barras de erro, modelo, resíduos em σ, resultado ± σ, χ²/ν, z
    tm = t / 60
    tt = np.linspace(0, tm.max() + 1.5, 300)
    fig, (ax, ar) = plt.subplots(2, 1, figsize=(6.4, 5.6), sharex=True,
                                 gridspec_kw=dict(height_ratios=[3, 1], hspace=0.06))
    ax.errorbar(tm[usa], d[usa], yerr=u[usa], fmt='o', color='tab:blue', capsize=3, label='medição 2 (δ ± u(δ))')
    if (~usa).any():
        ax.errorbar(tm[~usa], d[~usa], yerr=u[~usa], fmt='s', mfc='white', color='tab:gray', capsize=3,
                    label='excluído')
    ax.plot(tt, modelo(tt * 60, *p), 'k-', lw=1.5, label='modelo, Eq. (6), d livre')
    ax.plot(tt, modelo(tt * 60, *p0, 0), 'k--', lw=1, alpha=.6, label='caso-limite d = 0, Eq. (7)')
    ax.set_ylabel('desvio δ (mm)')
    ax.set_ylim(4, 15)
    ax.grid(alpha=.3)
    ax.legend(fontsize=8, loc='upper right', frameon=False)
    txt = (f'κ = ({p[0]:.1f} ± {uk:.1f})×10⁻⁷ m²/s\n'
           f'd = {p[2]:.1f} ± {up[2]:.1f} mm,  t₀ = {p[1]/60:.0f} ± {up[1]/60:.0f} min\n'
           f'χ²/ν = {chi2:.1f}/{nu} = {chi2/nu:.2f}\n'
           f'tabela 1.43×10⁻⁷:  z = {z:.2f}').replace('.', ',')
    ax.text(0.03, 0.04, txt, transform=ax.transAxes, fontsize=9, va='bottom',
            bbox=dict(boxstyle='round', fc='white', ec='0.7'))
    r = (d - modelo(t, *p)) / u
    ar.axhline(0, color='k', lw=1)
    ar.plot(tm[usa], r[usa], 'o', color='tab:blue')
    ar.plot(tm[~usa], r[~usa], 's', mfc='white', color='tab:gray')
    ar.set_ylabel('resíduo (σ)')
    ar.set_xlabel('t desde que se deitou a água quente (min)')
    ar.set_ylim(-3, 3)
    ar.grid(alpha=.3)
    fig.align_ylabels()
    fig.savefig(os.path.join(AQUI, 'calor_medicao2_ajuste.png'), dpi=200, bbox_inches='tight')
    plt.close(fig)
    return dict(kappa=p[0] * 1e-7, u_kappa=uk * 1e-7, u_kappa_ajuste=up[0] * 1e-7,
                u_kappa_sistematicos={k: v * 1e-7 for k, v in sis.items()},
                d_mm=p[2], u_d_mm=up[2], t0_s=p[1], u_t0_s=up[1], chi2=chi2, nu=nu, z=z,
                kappa_d0=p0[0] * 1e-7, u_kappa_d0=np.sqrt(C0[0, 0]) * 1e-7,
                fotos={n: dict(t_s=float(ti), delta_mm=float(di), u_delta_mm=float(ui),
                               excluida=EXCLUIR.get(n)) for n, ti, di, ui in zip(nomes, t, d, u)})


def medicao1(H, ref):
    print('\nMEDIÇÃO 1')
    tr = tracos(medicao(1, H))
    Lref = np.ptp(ref['u'])
    nomes = sorted(tr, key=lambda n: tr[n]['t'])
    comp = {n: float(np.ptp(tr[n]['u'])) for n in nomes}
    completa = [n for n in nomes if comp[n] > 0.9 * Lref]
    antes = [n for n in nomes if tr[n]['t'] < tr[completa[0]]['t']]
    ta, tb = tr[antes[-1]]['t'], tr[completa[0]]['t']
    tc, utc = (ta + tb) / 2, (tb - ta) / 2 / np.sqrt(3)
    # linha completa quando o esticão máximo |dδ/dy| = Z·L·Δn·e^(−1/2)/(√(2π)σ²) desce abaixo de g
    est = {g: Z * L * DN * np.exp(-.5) / (np.sqrt(2 * np.pi) * g) * 1e-6 / (2 * np.array([tb, tc, ta]))
           for g in (0.5, 1.0)}
    print(f'  referência: {Lref:.1f} mm;  linha completa entre {ta/60:.1f} e {tb/60:.1f} min '
          f'(t_c = {tc/60:.1f} ± {utc/60:.1f} min)')
    for g, k in est.items():
        print(f'  critério |dδ/dy| = {g}: κ ≈ {k[1]:.1e} m²/s  [{k[0]:.1e}, {k[2]:.1e}]')

    fig, ax = plt.subplots(figsize=(7, 4.2))
    cm = plt.cm.viridis
    for i, n in enumerate(nomes):
        u, v = tr[n]['u'], tr[n]['v']
        ax.plot(u - u[-1], -(v - v[-1]), color=cm(i / max(1, len(nomes) - 1)),
                label=f'{tr[n]["t"]/60:.1f} min ({comp[n]:.0f} mm)')
    ax.plot(ref['u'] - ref['u'][-1], -(ref['v'] - ref['v'][-1]), 'r--', label=f'referência ({Lref:.0f} mm)')
    ax.set_aspect('equal')
    ax.grid(alpha=.3)
    ax.set_xlabel('u, horizontal no papel (mm)')
    ax.set_ylabel('altura no papel (mm)')
    ax.set_title('Medição 1: traços em mm do papel, alinhados pela ponta de baixo', fontsize=10)
    ax.legend(fontsize=7, frameon=False)
    fig.savefig(os.path.join(AQUI, 'calor_medicao1_tracos.png'), dpi=200, bbox_inches='tight')
    plt.close(fig)
    return dict(comprimento_ref_mm=float(Lref), comprimentos_mm=comp,
                t_s={n: float(tr[n]['t']) for n in nomes}, t_c_s=float(tc), u_t_c_s=float(utc),
                kappa_estimativa={str(g): [float(x) for x in k] for g, k in est.items()})


def main():
    H = horas()
    print('REFERÊNCIA (água misturada)')
    r = grelha.tracar(REFERENCIA, **REF_GRELHA)
    ref = dict(u=r['u'], v=r['v'])
    print(f'  {np.ptp(r["u"]):.1f} × {np.ptp(r["v"]):.1f} mm, {r["px_por_mm"].min():.0f}–{r["px_por_mm"].max():.0f} px/mm')
    res = dict(metodo='desvio da linha, eq. (10), κ, t0 e d livres (fotos à mão, grelha do papel)',
               kappa_ref=K_TAB, Dn_usado=DN, u_Dn_usado=U_DN, Z_ef_mm=Z, L_mm=L)
    res.update(medicao2(H, ref))
    res['medicao1'] = medicao1(H, ref)
    with open(os.path.join(AQUI, 'resultados_calor_fotos.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
