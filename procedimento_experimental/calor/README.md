# Calor: difusividade térmica κ

**O que mede:** κ da água a partir do desvio da folha de laser causado pela fronteira entre água quente (53 °C, por cima) e fria (18 °C). Frasco L = 97 mm, ecrã a Z = 1 m.

**Dados de 9/12:** fotos tiradas à mão (`fotos/calor/*_medicao1`, `*_medicao2`) e uma referência com a água misturada (`referencia_mistura_IMG_6892.jpeg`). Como o enquadramento muda de foto para foto, tudo é medido em mm do papel milimétrico, pela grelha de cada foto (`grelha.py`).

**Scripts:**
- `converter_fotos.ps1` converte HEIC/DNG em PNG (`fotos/calor/png/`) e guarda a hora de cada foto.
- `ajuste_kappa.py` mede o desvio δ em cada foto da medição 2 e ajusta δ(t) (equação 10, com κ, t₀ e d livres). Gera `calor_medicao2_ajuste.png`, `calor_medicao1_tracos.png` e `resultados_calor_fotos.json`, que a tabela final usa.
- `analisar_calor.py` é o método planeado para câmara fixa (largura da bossa, σ² contra t). Não se aplica aos dados de 9/12 e fica para o teste com fotos sintéticas (`--teste`).

**Resultado:** κ = (1,5 ± 0,9) × 10⁻⁷ m²/s (medição 2), compatível com a tabela (1,43 × 10⁻⁷). A medição 1 dá só a ordem de grandeza (0,5–1,2 × 10⁻⁷).

Detalhes em `README.txt`.
