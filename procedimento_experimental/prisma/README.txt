PRISMA DE ÁGUA SALGADA: dn/dc E Δn(5 %) COM O CANTO EM ÂNGULO FIXO (experiência C, 18/12)
=========================================================================================
O canto de 90° do frasco (10 × 10 × 16 cm) funciona como um prisma de água. O frasco fica fixo, com o
feixe a entrar numa face a 2–3 cm do canto e a sair pela vizinha; junta-se sal aos poucos à mesma
água (500 g, de 10 em 10 g até 50 g) e o ponto anda no ecrã. Não se procura o desvio mínimo: i₁ não
muda e só i₂ aumenta. Documento: "Fundamentação Teórica Difusão + Sal" (18/12).

Uso:  python analisar_prisma.py            (fotos/prisma/medicoes.csv e registo.txt)
      python analisar_prisma.py --teste    (medições sintéticas, dn/dc = 1,8e-3 por %, i₁ = 72°)

DADOS (fotos/prisma/)
  medicoes.csv   marca; sal_total_g; x_mm   (x = distância à marca "0", centro a centro)
  registo.txt    m_agua_g, R_mm, PQ_mm, OA_mm, d_mm, T_inicio_C, T_fim_C e incertezas.
                 Medidas repetidas separadas por ';' (média; a dispersão entra na incerteza).

O QUE O CÓDIGO FAZ
  1. c = m_sal/(m_sal + m_água) × 100 %;  u(c) da balança (±1 g) ≈ 0,2 %.
  2. i₁ = arccos(d/OA);  D_água = 2·arcsin(PQ/2 m);  i₂,água = D_água + 90° − i₁.
  3. Verificação: n(água) = √(sin² i₁ + sin² i₂,água) tem de dar ~1,3317, e o canto
     A = arcsin(sin i₁/n) + arcsin(sin i₂,água/n), com n de tabela, tem de dar 90 ± 1°.
     Se A fugir mais de 1°, usa-se em todas as marcas a fórmula geral
     n = √(sin² i₁ + sin² i₂ + 2 sin i₁ sin i₂ cos A) / sin A.
  4. Cada marca: i₂ = i₂,água + arctan(x/R);  n = √(sin² i₁ + sin² i₂);  Δn = n − n(0 %).
  5. Reta ponderada Δn = (dn/dc)·c + b. u(Δn) = leitura da marca (±1 mm) ⊕ dn/dc·u(c)
     (variância efetiva); se χ²/ν > 1, a incerteza do ajuste é escalada.
  6. Sistemáticos, refazendo o ajuste com cada entrada a ±1σ: i₁ (d ± 1 mm), D_água (PQ ± 2 mm),
     R (± 2 mm), canto A (± 1°) e temperatura (dn/dT ≈ 1 × 10⁻⁴/°C × variação entre início e fim).
  7. Δn(5 %) = dn/dc × 5 % -> resultados_prisma.json. O script do sal usa-o para o segundo método
     de D (1/δ²) e para comparar com o Δn pela área da bossa.
  Figura prisma.png: Δn contra c com barras de erro e a reta; resíduos em σ; dn/dc ± u, χ²/ν, z.

O QUE ESPERAR (R = 1 m, dn/dc = 1,8 × 10⁻³ por %)
  1 mm no ecrã ≈ 2,2 × 10⁻⁴ (i₁ = 70°) a 2,7 × 10⁻⁴ (i₁ = 75°) em n.
  x ≈ 15/31/46/62/78 mm (i₁ = 70°) ou 13/26/39/51/64 mm (i₁ = 75°) para 10/20/30/40/50 g.
  PQ ≈ 856–868 mm, d ≈ 78–103 mm (com OA = 300 mm).
  Janela de segurança: i₁ > 64,7° para não haver reflexão total até n ≈ 1,348.
