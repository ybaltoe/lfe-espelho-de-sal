# Gobelé como lente cilíndrica: Δn(c) e dn/dc do NaCl

**O que mede:** a variação do índice de refração com a concentração de sal, pelo desvio de um feixe laser que atravessa um gobelé fora do eixo. Soluções de 0, 5, 10, 15 e 20 % (massa), três séries.

**Script:** `analisar_lente.py`. Lê `liquidos.csv`, `medicoes.csv` e `registo.txt` em `fotos/lente/` e gera `lente.png` e `resultados_lente.json`, que o limite de D e a tabela final usam. `--teste` corre com dados sintéticos.

**Atenção:** a marca sem gobelé não ficou registada, por isso a posição do feixe não foi calibrada com água pura. Usa-se h = (25 ± 3) mm, estimado na montagem, e as distâncias medem-se a partir da marca de água pura de cada série. Esta estimativa domina a incerteza. O acordo com a tabela depende dela.

**Resultado:** dn/dc = (1,8 ± 0,4) × 10⁻³ por %, Δn(5 %) = (8,8 ± 1,9) × 10⁻³.

Detalhes em `README.txt`.
