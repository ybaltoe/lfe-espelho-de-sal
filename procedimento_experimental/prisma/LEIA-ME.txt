PRISMA DE ÁGUA SALGADA: dn/dc E Δn(5 %) PELO DESVIO MÍNIMO (experiência C, aula de 16/12)
==========================================================================================
Substitui o espelho de sal: o espelho obrigava a levantar o laser e cada placa LEGO valia ~1,3°
(~13 % em Δn). No prisma o laser não se mexe e o desvio mínimo é estável à rotação (~3 % em dn/dc).

Uso:  python analisar_prisma.py            (fotos/prisma/medicoes.csv e registo.txt)
      python analisar_prisma.py --teste    (medições sintéticas, dn/dc = 1,8e-3 por %)

DADOS (fotos/prisma/)
  medicoes.csv   uma linha por solução: c_nominal; m_sal_g; m_agua_g; x1_mm; x2_mm; x3_mm; T_C
                 x = distância de cada marca à marca "0-1" (água pura, passagem 1), em mm
  registo.txt    R_mm, D_agua_graus (transferidor) e incertezas

O QUE O CÓDIGO FAZ
  1. Concentração real c = m_sal/(m_sal + m_água), em %.
  2. Desvio mínimo de cada marca: D = D_água + atan(x/R).
  3. n = sin((A + D)/2) / sin(A/2), com A = 90°; Δn = n(c) − n(0).
  4. Reta ponderada de Δn em c com as marcas todas (7 × 3): declive = dn/dc. A ordenada b absorve
     um erro na marca "0-1". Também ajusta cada passagem à parte: se diferirem, a temperatura
     mudou durante a manhã.
  5. Incerteza de dn/dc: ajuste (leitura ±1 mm, escalada por χ²/ν) mais D_água (±1°), ângulo do
     canto A (±1°) e R, cada um propagado refazendo o ajuste com o valor ± u.
  6. Δn(5 %) = dn/dc × c real da solução de 5 % -> resultados_prisma.json. O script do sal usa-o
     para o segundo método de D (1/δ²) e para comparar com o Δn pela área da bossa.
  7. Verificação: com n(água, T) de tabela e o D_água medido, calcula o ângulo real do canto
     (tem de dar 90 ± 1°).

O QUE ESPERAR (R = 1 m): 1 mm no ecrã ≈ 2,4 × 10⁻⁴ em n; x ≈ 15, 31, 39, 47, 63, 80 mm para
2, 4, 5, 6, 8, 10 %.
