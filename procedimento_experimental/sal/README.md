# Sal: coeficiente de difusão D do NaCl

**O que mede:** D do sal na água, pela largura da bossa (σ² = 2D(t + t0)), e Δn pela área da bossa, que no sal deve ficar constante. Solução de sal a 5 % sob água pura, cuvete de 10 mm, Z ≈ 1 m, uma foto a cada 5 min durante 45 a 60 min.

**Script:** `analisar_sal.py`. Faz o mesmo que o do calor, com os ensaios de `fotos/sal/<ensaio>/`, e gera `sal_<ensaio>.png`, `sal_<ensaio>.csv` e `resultados_sal.json`.
- `--teste` corre com fotos sintéticas de D conhecido.
- Plano B, sem vareta: δ medido à mão ponto a ponto num `perfis.csv`.

**Resultado:** D não foi medido. O script `limite_D.py` dá só um limite superior, D < (3,0 ± 0,6) × 10⁻⁹ m²/s, e guarda-o em `resultados_limite_D.json`. Vem de a linha ter estado partida durante os 60 min da medição 1 (`fotos/sal/linha_partida.csv`). A medição 2 não entra: a linha só esteve nitidamente partida aos 55 e 60 min, o que o critério não descreve. O `analisar_sal.py` (largura da bossa) não se aplica a estas fotos.

**Aulas:** 2 (primeira série, em paralelo com o calor) e 3 (duas séries, D_sal e Δn).

Detalhes em `README.txt`.
