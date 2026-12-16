# Prisma de água salgada: dn/dc e Δn(5 %)

**O que mede:** o índice da água salgada em função da concentração, pelo desvio mínimo no canto de 90° da cuvete. Usa 7 soluções (0 a 10 %) e 3 passagens. Substitui o espelho de sal desde a aula de 16/12.

**Script:** `analisar_prisma.py`. Lê `fotos/prisma/medicoes.csv` e `registo.txt` e gera `prisma.png` (Δn contra c e os resíduos de cada passagem) e `resultados_prisma.json` (dn/dc e Δn(5 %)).
- O Δn(5 %) entra no sal (`analisar_sal.py`): é o segundo método de D, pelo 1/δ², e a comparação com o Δn pela área da bossa.
- `--teste` corre com medições sintéticas.

Detalhes em `LEIA-ME.txt`.
