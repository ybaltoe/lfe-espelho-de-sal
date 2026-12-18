"""Traço do laser em mm do papel milimétrico, medido pela grelha de cada foto.

Para fotos tiradas à mão (enquadramento, zoom e perspetiva diferentes de foto para foto):
em vários pontos ao longo do traço, a FFT da grelha à volta dá os dois vetores recíprocos
das linhas (ciclos/px), que são a escala e a orientação locais. Integrando o traço com essa
matriz local passa-se de px para mm do papel, o que tira o efeito da perspetiva e do zoom.
"""
import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree


def carregar(caminho):
    """Imagem RGB em float (aplica a rotação EXIF quando existe)."""
    return np.asarray(ImageOps.exif_transpose(Image.open(caminho)).convert('RGB')).astype(float)


def mascara(a, thr=90):
    """Píxeis do laser: muito mais vermelhos do que verdes/azuis (exclui o amarelo)."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return ((r - 0.5 * (g + b)) > thr) & ((r - g) > 0.8 * thr)


def linha_central(m, passo=6):
    """Linha central do traço: mediana perpendicular em fatias ao longo do eixo principal."""
    ys, xs = np.nonzero(m)
    P = np.c_[xs, ys].astype(float)
    c = P.mean(0)
    e = np.linalg.eigh(np.cov((P - c).T))[1][:, 1]
    if e[0] < 0:
        e = -e
    nrm = np.array([-e[1], e[0]])
    s, q = (P - c) @ e, (P - c) @ nrm
    pts = []
    for s0 in np.arange(s.min(), s.max(), passo):
        k = (s >= s0) & (s < s0 + passo)
        if k.sum() >= 20:
            pts.append(c + (s0 + passo / 2) * e + np.median(q[k]) * nrm)
    return np.array(pts)


def _parabola(a, b, c):
    d = a - 2 * b + c
    return 0.0 if d == 0 else 0.5 * (a - c) / d


def rede_local(g, m, cx, cy, pmin, pmax, mm_por_periodo, N=384, pad=4):
    """Matriz K (2×2) com (u, v)[mm] = K @ (x, y)[px] à volta de (cx, cy); v aponta para baixo."""
    H, W = g.shape
    x0 = int(np.clip(cx - N // 2, 0, W - N))
    y0 = int(np.clip(cy - N // 2, 0, H - N))
    p = g[y0:y0 + N, x0:x0 + N].copy()
    mm = binary_dilation(m[y0:y0 + N, x0:x0 + N], iterations=25)   # tirar o laser e o halo
    p[mm] = np.median(p[~mm]) if (~mm).sum() > 100 else p.mean()
    p = (p - p.mean()) * np.outer(np.hanning(N), np.hanning(N))
    M = N * pad
    F = np.abs(np.fft.fftshift(np.fft.fft2(p, (M, M))))
    ky, kx = np.mgrid[-M // 2:M // 2, -M // 2:M // 2] / M
    kr = np.hypot(kx, ky)
    F[(kr < 1 / pmax) | (kr > 1 / pmin)] = 0
    F[ky < 0] = 0
    F[(ky == 0) & (kx < 0)] = 0
    ang = np.arctan2(ky, kx)
    Fw, picos = F.copy(), []
    for _ in range(2):
        i, j = np.unravel_index(Fw.argmax(), Fw.shape)
        di = _parabola(F[i - 1, j], F[i, j], F[i + 1, j])
        dj = _parabola(F[i, j - 1], F[i, j], F[i, j + 1])
        k = np.array([(j + dj - M // 2) / M, (i + di - M // 2) / M])
        picos.append(k)
        a0 = np.arctan2(k[1], k[0])
        Fw[np.abs((ang - a0 + np.pi / 2) % np.pi - np.pi / 2) < np.radians(30)] = 0
    picos.sort(key=lambda k: abs(k[1]) - abs(k[0]))    # 1.º: linhas verticais (k quase horizontal)
    ku, kv = picos
    if ku[0] < 0:
        ku = -ku
    if kv[1] < 0:
        kv = -kv
    return mm_por_periodo * np.array([ku, kv])


def tracar(caminho, pmin=12, pmax=80, mm_por_periodo=1.0, passo_rede=150):
    """Traço em mm do papel: devolve (u, v) com origem na ponta esquerda, v para baixo.

    pmin/pmax: período da grelha procurado, em px. Fotos de perto: linhas de 1 mm (12–80 px).
    Fotos de longe: usar as linhas de 5 mm (ex.: 35–70 px) com mm_por_periodo = 5.
    """
    a = carregar(caminho)
    m = mascara(a)
    pts = linha_central(m)
    g = a[..., 1]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    nos = np.linspace(0, L[-1], max(3, int(L[-1] / passo_rede)))
    Ks = np.array([rede_local(g, m, *pts[np.searchsorted(L, l).clip(0, len(pts) - 1)],
                              pmin, pmax, mm_por_periodo) for l in nos])
    K = np.stack([np.interp(L, nos, Ks[:, i, j]) for i in range(2) for j in range(2)], -1).reshape(-1, 2, 2)
    duv = np.einsum('nij,nj->ni', 0.5 * (K[1:] + K[:-1]), np.diff(pts, axis=0))
    uv = np.r_[[[0.0, 0.0]], np.cumsum(duv, 0)]
    escala = 1 / np.linalg.norm(Ks, axis=2)            # px/mm (u, v) em cada nó
    return dict(u=uv[:, 0], v=uv[:, 1], px=pts, px_por_mm=escala)
