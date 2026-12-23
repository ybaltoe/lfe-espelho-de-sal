LENTE DE ÁGUA: dn/dc E Δn(5 %) COM UM GOBELÉ (experiência C, desde 18/12; substitui o prisma)
==========================================================================================
VERSÃO ATUAL (documento de 18/12): LASER FIXO
  O laser fica fixo a h ≈ 2 cm do centro do gobelé e o ecrã a Z ≈ 1 m. Marca-se o ponto sem gobelé
  ("ref"), depois um ponto por líquido (0, 5, 10, 15, 20 %), duas séries e água pura no fim.
  Mede-se a distância s de cada marca à "ref".

  Uso:  python analisar_lente.py            (fotos/lente/liquidos.csv, medicoes.csv, registo.txt)
        python analisar_lente.py --teste    (sintéticas: R = 40 mm, parede 1,8 mm, h = 20 mm, Z = 1 m)

  Dados (fotos/lente/):
    liquidos.csv   liquido; sal_g; agua_g
    medicoes.csv   liquido; serie; s_mm
    registo.txt    Z_mm, diametro_ext_mm, parede_mm, n_vidro, T_C e incertezas

  O que o código faz:
    1. R = diâmetro exterior/2 − parede. Traçado exato do raio (Snell no vidro e no líquido).
    2. Calibração: com o s médio da água pura e n(água) de tabela, resolve-se h.
    3. Cada marca: com esse h, resolve-se n tal que s(n) = s medido; Δn = n − n(água).
    4. u(s) = o do registo (1 mm) ou a dispersão real entre as séries, se for maior.
    5. Reta pela origem Δn = (dn/dc)·c, com variância efetiva (u da balança em c); χ²/ν.
    6. Sistemáticos, refazendo tudo com cada entrada a ±1σ: s da água (calibração de h), Z, R,
       índice do vidro e temperatura.
    7. Δn(5 %) -> resultados_lente.json (o sal e a tabela final usam-no). Figura lente.png.
  Teste sintético (9 sementes): dn/dc sem enviesamento, ~7–10 % de incerteza; 1 mm em s ≈ 1,6e-3 em n.
  A parede de vidro (2 mm) muda s da água em ~20 mm, mas a calibração com água pura absorve isso.

-----------------------------------------------------------------------------------------------
VERSÃO ANTIGA (laser a deslizar de espiga em espiga; medicoes.csv com h_mm e X_mm). O código
continua a aceitá-la (python analisar_lente.py --teste-varios-h).

Um gobelé de paredes direitas cheio de líquido é uma lente cilíndrica. O laser passa na horizontal,
a meia altura, e desliza de lado num carrinho LEGO de espiga em espiga (8,0 mm). Para cada posição h
marca-se o ponto X no ecrã. Quanto maior o índice, mais a lente converge e mais o ponto se afasta.
A água pura serve de calibração; as soluções salgadas são preparadas à parte (sem problemas de
mistura dentro do gobelé, que foi o que falhou no prisma).

Ligação ao resto: a camada de difusão do calor e do sal é uma lente de índice graduado (GRIN); aqui
mede-se uma lente de índice uniforme e geometria conhecida para obter Δn(c), que a experiência B usa.

Uso:  python analisar_lente.py            (fotos/lente/liquidos.csv, medicoes.csv e registo.txt)
      python analisar_lente.py --teste    (dados sintéticos: gobelé R = 35 mm, parede 1,8 mm, Z = 0,5 m)

PROCEDIMENTO (≈ 1 h)
  1. Preparar com antecedência 300 g de água com 0, 15, 33, 53 e 75 g de sal (≈ 0, 5, 10, 15, 20 %),
     pesados na balança e mexidos até ficarem transparentes. Deixar à temperatura da sala.
  2. Gobelé (250–600 mL) preso num anel LEGO; laser num carrinho LEGO sobre uma placa, feixe
     horizontal a meia altura do líquido, numa zona sem graduações no vidro.
  3. Ecrã de papel milimétrico a Z ≈ 50 cm do eixo do gobelé (o ponto vai até ±25 cm; com Z = 1 m
     seria ±35 cm). Medir Z, o diâmetro exterior e a espessura da parede.
  4. Água pura: laser em h = −24, −16, −8, 0, 8, 16, 24 mm (de espiga em espiga). Em h ≈ 0 o ponto
     quase não se mexe com o líquido. Marcar o centro do ponto em cada h.
  5. Repetir com cada solução, da menos para a mais salgada. Tirar o líquido com uma seringa ou um
     copo pequeno, SEM levantar o gobelé; passar um pouco da nova solução por dentro; encher até à
     mesma marca; secar o vidro por fora.
  6. No fim, voltar a pôr água pura e marcar 2–3 pontos: se não caírem em cima dos primeiros,
     alguma coisa se mexeu.
  7. Medir no papel as posições X (com sinal, a partir de uma linha fixa) e a temperatura.

DADOS (fotos/lente/)
  liquidos.csv   liquido; sal_g; agua_g          (sal_g = 0 é a água pura: obrigatória)
  medicoes.csv   liquido; h_mm; X_mm
  registo.txt    Z_mm, R_copo_mm, parede_mm, n_vidro, T_C e incertezas

O QUE O CÓDIGO FAZ
  1. Traça cada raio exatamente (lei de Snell no vidro e no líquido, sem aproximação paraxial), por
     isso a aberração dos raios afastados do centro está no modelo.
  2. Ajuste conjunto de todos os pontos: X = X0 + traçado(h − h0; n, R_ef, Z). Comuns a todos os
     líquidos: R_ef (raio efetivo, calibrado pela água com n de tabela), h0 e X0. Cada solução tem o
     seu n. Incerteza de cada ponto: u(X) ⊕ |dX/dh|·u(h) (variância efetiva).
  3. Δn = n − n(água); c = m_sal/(m_sal + m_água) × 100 %.
  4. dn/dc: reta pela origem com a matriz de covariância completa dos Δn (partilham R_ef) e u(c).
  5. Sistemáticos, refazendo tudo com cada entrada a ±1σ: Z, temperatura da água, espessura e índice
     do vidro.
  6. Δn(5 %) = dn/dc × 5 % -> resultados_lente.json; o script do sal usa-o (segundo método de D e
     comparação com o Δn da área da bossa), e a tabela final também.
  Figura lente.png: à esquerda X(h) por líquido com as curvas ajustadas e resíduos em σ; à direita
  Δn contra c com a reta, a referência e resíduos em σ; dn/dc ± u, χ²/ν, z.

PRECISÃO ESPERADA (teste sintético, 8 sementes): dn/dc com ~7 % de incerteza, sem enviesamento.
Atenção à parede: um gobelé com 2 mm de vidro desvia ~15 % o resultado se a parede não for
registada; com parede_mm medida (±0,3 mm) o efeito fica abaixo de 2 %.
