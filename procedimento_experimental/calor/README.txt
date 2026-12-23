CALOR: DIFUSIVIDADE TÉRMICA κ
=============================

O QUE FOI FEITO A 9/12 (resultado do relatório)
  Frasco L = 97 mm, ecrã a Z = 1 m (do centro do frasco), água a 18 °C por baixo e a 53 °C por
  cima, T final 30 °C. Duas medições com fotos tiradas à mão com o iPhone (não houve câmara
  fixa nem vídeo utilizável):
    fotos/calor/to_medicao1 ... t5_medicao1   (to = 12:55:40, momento em que se deitou a água)
    fotos/calor/t0_medicao2 ... t5_medicao2   (t0 = 13:45:44)
    fotos/calor/referencia_mistura_IMG_6892.jpeg   (13:31:55, água já misturada: sem gradiente)
  Cada foto tem enquadramento, zoom e perspetiva diferentes, por isso o analisar_calor.py (que
  compara píxeis com uma referência no mesmo enquadramento) não se aplica. Mede-se tudo em mm
  do papel milimétrico, pela grelha de cada foto.

Uso:  .\converter_fotos.ps1      (PowerShell) HEIC/DNG -> fotos/calor/png/*.png + horas.csv
      python ajuste_kappa.py     -> calor_medicao2_ajuste.png, calor_medicao1_tracos.png,
                                    resultados_calor_fotos.json (a tabela final lê-o)

MÉTODO (grelha.py + ajuste_kappa.py)
  1. Traço do laser: píxeis muito mais vermelhos do que verdes (exclui o amarelo); linha central
     pela mediana em fatias ao longo do traço.
  2. Escala local: em pontos a cada 150 px do traço, a FFT da grelha à volta (sem o laser) dá os
     dois vetores das linhas de 1 mm (fotos de perto) ou de 5 mm (referência, tirada de longe).
     Isso dá px/mm e orientação locais; integrando o traço com eles passa-se a mm do papel.
     Verificação: fotos a 9–43 px/mm dão o mesmo traço (49,9 ± 0,4 mm; forma igual a ~0,5 mm).
  3. δ = quanto a ponta de baixo da linha desce em relação à referência. Alinhamento vertical
     pela parte de cima do traço (longe da fronteira), de 4 maneiras (ponta; ajuste em u < 20,
     25, 30 mm). δ = média; u(δ) = 1 mm (ruído do método) ⊕ desvio-padrão entre alinhamentos.
  4. Ajuste da equação (10), com κ, t0 e d livres (d = distância do laser à fronteira):
        δ(t) = Z·L·Δn / √(4πκ(t + t0)) · exp(−d² / 4κ(t + t0))
     Δn = 4,6 × 10⁻³ da tabela (n a 18 °C − n a 53 °C), não medido; ±10 % pelo arrefecimento.
     Temperaturas iguais nas duas medições (18 e 53 °C), confirmadas pelo grupo a 23/12.
     u(κ) = ajuste ⊕ reajustes com Δn, Z e L deslocados de 1σ.
  5. Excluída a foto t5_medicao2: δ volta a subir (7,9 -> 9,7 mm), o que a difusão não permite.
  6. Caso-limite d = 0 (equação 6b) calculado só para comparação.
  7. Medição 1: a parte visível da linha não se desvia (≤ 2 mm, ruído); a luz perto da fronteira
     espalha-se e a linha só fica completa entre 15,1 e 20,2 min. Com o critério "esticão
     máximo |dδ/dy| = g" dá κ ≈ 0,5–1,2 × 10⁻⁷ m²/s (g = 1 a 0,5): só ordem de grandeza.

RESULTADOS (18/12)
  Medição 2: κ = (1,5 ± 0,9) × 10⁻⁷ m²/s, d = 9 ± 1 mm, t0 = 4 ± 7 min, χ²/ν = 0,7/2,
             z = 0,0 face à tabela (1,43 × 10⁻⁷). Com d = 0: κ = (1,1 ± 0,4) × 10⁻⁷.
  Medição 1: linha completa a t_c = 17,6 ± 1,5 min; κ ≈ 0,5–1,2 × 10⁻⁷ m²/s.
  Limitações: Δn tabelado (κ ∝ Δn²); só se vê o flanco da bossa (σ e Δn não se medem
  diretamente, equações 6a e 7 não usadas); referência da medição 1 usada para a medição 2;
  χ²/ν < 1 indica barras de erro algo grandes; só 2 graus de liberdade.

-----------------------------------------------------------------------------------------------
MÉTODO PLANEADO (câmara fixa, analisar_calor.py): não usado nos dados de 9/12, fica para
referência e para o teste com fotos sintéticas.

Uso:  python analisar_calor.py                      (todos os ensaios em fotos/calor/)
      python analisar_calor.py --ensaio es1_e1      (só um; pode repetir --ensaio)
      python analisar_calor.py --reta               (ajusta também uma reta de fundo)
      python analisar_calor.py --lim-fino 0.1       (critério de tanque fino mais exigente)
      python analisar_calor.py --teste              (fotos sintéticas: κ = 1,4e-7, Δn = 0,0035,
                                                     perdas de 1 %/min, t0 = 40 e 70 s)

PROTOCOLO (plano da aula 1)
  1. Calibração da montagem (fotos/calibracao/<montagem>/, ver ../calibracao/README.txt).
  2. Água fria até meio do recipiente de 5 cm; flutuador de esferovite à superfície.
  3. Água quente (~50 °C) devagar sobre o flutuador (~1 min). Tirar o flutuador: é o t0.
     Registar a HORA do telemóvel nesse momento (ou tirar uma foto logo a seguir).
  4. Foto do ecrã a cada 30 s durante 15 min. Temperaturas em cima e em baixo no início, a cada
     5 min e no fim.
  5. Esvaziar e repetir. Pelo menos 3 ensaios por sessão.
  Cada ensaio numa pasta fotos/calor/<ensaio>/ com o registo.txt (modelo em fotos/calor/_modelo/).

O QUE O CÓDIGO FAZ (serie.py e comum.py)
  1. Tempo de cada foto: hora EXIF da foto − t0 do registo. Sem EXIF (fotos do WhatsApp), pôr na
     pasta um tempos.csv com "ficheiro;t_s".
  2. Em cada foto, o traço (como na calibração), menos o traço de referência = desvio δ em px.
     δ em mm do ecrã = px / p; altura no tanque y = (x − x0) / m.
  3. Ajuste de δ(y) = A·exp(−(y − yc)²/2σ²) + c (+ c1·y com --reta). Dá σ (mm no tanque),
     A (mm no ecrã) e área = A·σ·√(2π).
  4. Fotos postas de parte (ficam no CSV com o motivo, nunca se apagam):
       - aproximação de tanque fino: L·A/(2n·Z_ef·σ) > 0,2 (as primeiras, quando a bossa é estreita);
       - bossa cortada: menos de 1,5σ de asa de um dos lados (o traço não chega);
       - bossa para cima (foto invertida?) ou ajuste falhado;
       - as que estão em "excluir" no registo.
  5. σ² contra t, reta ponderada (pesos 1/u(σ²)², u(σ²) = 2σ·u(σ)): declive = 2κ, t0 = ordenada/declive.
     Se χ²/ν > 1, a incerteza do declive é multiplicada por √(χ²/ν).
  6. Δn = área/(Z_ef·L), Z_ef = Z + L/(2n). No calor desce com o tempo (perdas pelas paredes e pela
     superfície): ajusta-se uma reta e o Δn do ensaio é o de t = 0. A queda em %/min quantifica as
     perdas.
  7. Verificação: 1/A² também tem de crescer em linha reta (A ∝ 1/σ). No calor corrige-se A pela
     reta do Δn (senão as perdas curvam a reta). O t0 desta reta tem de ser parecido com o do σ².
  8. Junta os ensaios: média ponderada de κ e desvio-padrão da média entre ensaios; fica a maior
     das duas, somada em quadratura com a da escala (2·u(m)/m).
  9. Compara com κ da tabela à temperatura média (T_cima + T_baixo)/2 e Δn com n(T_baixo) − n(T_cima).

INCERTEZAS (ver também ../resultados_finais/)
  κ: ajuste de σ²(t) e dispersão entre ensaios (estatísticas), escala do pente (×2).
  Δn: ajuste da área, Z (fita, ± 2–3 mm), L (paquímetro), escalas m e p.
  Sistemáticos a discutir: mistura no enchimento (t0 grande, resíduos com forma), perdas de calor
  (queda de Δn), convecção (traço ondulado), aproximação de tanque fino nas primeiras fotos.

O QUE ESPERAR (previsões, Z = 2 m, L = 5 cm)
  σ ≈ 4 mm a 1 min, 9 mm a 5 min, 13 mm a 10 min; δ máx ≈ 38, 17 e 12 mm.
  κ ≈ 1,4–1,5 × 10⁻⁷ m²/s.

PREVISÃO PARA O FRASCO (Z = 1 m, L = 9,7 cm, 18 °C / 53 °C, Δn ≈ 4,6 × 10⁻³ pela tabela)
  σ ≈ 4 mm a 1 min, 9 mm a 5 min, 13 mm a 10 min, 21 mm a 25 min.
  δ máx ≈ 42, 19, 13 e 8 mm (sem perdas; com T_fim = 30 °C houve perdas, a bossa real será menor). A partir de ~15 min a bossa fica mais larga do que o traço no ecrã e o
  código põe esses frames de parte ("bossa cortada"): os primeiros minutos são os que contam.
