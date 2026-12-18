# Prisma de água salgada: dn/dc e Δn(5 %)

**O que mede:** o aumento do índice de refração com a concentração de sal. O canto de 90° do frasco funciona como prisma, fixo num ângulo de entrada i₁ ≈ 70–75°. Junta-se sal à mesma água (500 g, de 10 em 10 g até 50 g) e mede-se quanto o ponto anda no ecrã. n = √(sin² i₁ + sin² i₂). Procedimento de 18/12; substitui a versão com desvio mínimo e soluções separadas.

**Script:** `analisar_prisma.py`. Lê `fotos/prisma/medicoes.csv` e `registo.txt` e gera `prisma.png` (Δn contra c, reta e resíduos em σ) e `resultados_prisma.json` (dn/dc e Δn(5 %)).
- O Δn(5 %) entra no sal (`analisar_sal.py`): é o segundo método de D, pelo 1/δ², e a comparação com o Δn pela área da bossa.
- `--teste` corre com medições sintéticas.

Detalhes em `README.txt`.
