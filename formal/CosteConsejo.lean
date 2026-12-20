import Consejo

/-!
  Desempate-v1 · coste de olvidar el voto presidencial.
  Las cotas ponderadas se condicionan a los tamaños equilibrados ya
  contrastados por enumeración (35, 35, 210). Aquí no se cuentan perfiles.
-/
namespace ConsejoP4.Coste

set_option autoImplicit false

inductive Accion where
  | admitir
  | rechazar
  | abstenerse
  deriving DecidableEq, Repr

structure Observacion where
  convocatoria : Convocatoria
  presentes : Nat
  favorables : Nat
  deriving DecidableEq, Repr

abbrev Decisor := Observacion → Accion

def observacion (c : Convocatoria) (pres : Bool) (a n : Nat) : Observacion :=
  ⟨c, ConsejoP4.presentes a n, ConsejoP4.favorables pres a⟩

def acierta (d : Accion) (resultado : Prop) : Prop :=
  match d with
  | .admitir => resultado
  | .rechazar => ¬ resultado
  | .abstenerse => False

theorem acierta_opuestos (d : Accion) (P Q : Prop) (hp : P) (hq : ¬ Q) :
    ¬ (acierta d P ∧ acierta d Q) := by
  cases d <;> simp [acierta, hp, hq]

theorem intercambio_observacion (c : Convocatoria) (a n : Nat) (hn : 0 < n) :
    observacion c true a n = observacion c false (a + 1) (n - 1) := by
  unfold observacion
  have h := intercambio_conserva_totales a n hn
  rw [h.1, h.2.1]

theorem imposible_amplio (d : Decisor) :
    ¬ (∀ c pres a n e, valido a n e →
      acierta (d (observacion c pres a n)) (amplio c pres a n)) := by
  intro h
  have h1 := h .segunda true 2 3 2 (by simp [valido])
  have h2 := h .segunda false 3 2 2 (by simp [valido])
  have he : observacion .segunda true 2 3 = observacion .segunda false 3 2 := rfl
  rw [← he] at h2
  exact acierta_opuestos _ _ _ testigo.1 testigo_intercambiado.1 ⟨h1, h2⟩

theorem imposible_restringido (d : Decisor) :
    ¬ (∀ c pres a n e, valido a n e →
      acierta (d (observacion c pres a n)) (restringido c pres a n)) := by
  intro h
  have h1 := h .primera true 3 4 0 (by simp [valido])
  have h2 := h .primera false 4 3 0 (by simp [valido])
  have he : observacion .primera true 3 4 = observacion .primera false 4 3 := rfl
  rw [← he] at h2
  have positivo : restringido .primera true 3 4 := by
    simp [restringido, quorum, presentes, favorables, negativos]
  have negativo : ¬ restringido .primera false 4 3 := by
    simp [restringido, quorum, presentes, favorables, negativos]
  exact acierta_opuestos _ _ _ positivo negativo ⟨h1, h2⟩

def quorumObservado (o : Observacion) : Prop :=
  match o.convocatoria with
  | .primera => o.presentes = 8
  | .segunda => 6 ≤ o.presentes

instance (o : Observacion) : Decidable (quorumObservado o) := by
  cases o with
  | mk c p v =>
    cases c <;> simp [quorumObservado] <;> infer_instance

def emitir (p : Prop) [Decidable p] : Accion :=
  if p then .admitir else .rechazar

theorem emitir_acierta (p : Prop) [Decidable p] : acierta (emitir p) p := by
  by_cases h : p <;> simp [emitir, acierta, h]

def decisorUmbral (o : Observacion) : Accion :=
  emitir (quorumObservado o ∧ 5 ≤ o.favorables)

theorem umbral_por_totales (c : Convocatoria) (pres : Bool) (a n : Nat) :
    acierta (decisorUmbral (observacion c pres a n)) (umbral c pres a n) := by
  have h : (quorumObservado (observacion c pres a n) ∧
      5 ≤ (observacion c pres a n).favorables) ↔ umbral c pres a n := by
    cases c <;> rfl
  unfold decisorUmbral
  rw [← h]
  exact emitir_acierta _

theorem umbral_no_abstiene (o : Observacion) : decisorUmbral o ≠ .abstenerse := by
  unfold decisorUmbral emitir
  split <;> decide

def objetivoConPresidencia (restringir : Bool) (o : Observacion) (pres : Bool) : Prop :=
  quorumObservado o ∧ (5 ≤ o.favorables ∨
    (pres = true ∧ 2 * o.favorables = o.presentes ∧ (restringir = false ∨ o.presentes = 8)))

instance (restringir : Bool) (o : Observacion) (pres : Bool) :
    Decidable (objetivoConPresidencia restringir o pres) := by
  unfold objetivoConPresidencia
  infer_instance

def decisorConPresidencia (restringir : Bool) (o : Observacion) (pres : Bool) : Accion :=
  emitir (objetivoConPresidencia restringir o pres)

theorem amplio_con_presidencia (c : Convocatoria) (pres : Bool) (a n : Nat) :
    acierta (decisorConPresidencia false (observacion c pres a n) pres) (amplio c pres a n) := by
  have h : objetivoConPresidencia false (observacion c pres a n) pres ↔ amplio c pres a n := by
    cases c <;> cases pres <;>
      simp [objetivoConPresidencia, observacion, quorumObservado, amplio, quorum,
        presentes, favorables, negativos] <;> omega
  unfold decisorConPresidencia
  rw [← h]
  exact emitir_acierta _

theorem restringido_con_presidencia (c : Convocatoria) (pres : Bool) (a n : Nat) :
    acierta (decisorConPresidencia true (observacion c pres a n) pres) (restringido c pres a n) := by
  have h : objetivoConPresidencia true (observacion c pres a n) pres ↔ restringido c pres a n := by
    cases c <;> cases pres <;>
      simp [objetivoConPresidencia, observacion, quorumObservado, restringido, quorum,
        presentes, favorables, negativos] <;> omega
  unfold decisorConPresidencia
  rw [← h]
  exact emitir_acierta _

-- Una acción se aplica a todo el grupo con la misma observación.
def erroresGrupo (d : Accion) (positivos negativos : Nat) : Nat :=
  match d with
  | .admitir => negativos
  | .rechazar => positivos
  | .abstenerse => 0

def abstencionesGrupo (d : Accion) (positivos negativos : Nat) : Nat :=
  match d with
  | .abstenerse => positivos + negativos
  | _ => 0

theorem coste_balanceado (w : Nat) (d : Accion) :
    2 * erroresGrupo d w w + abstencionesGrupo d w w = 2 * w := by
  cases d <;> simp [erroresGrupo, abstencionesGrupo] <;> omega

theorem puro_favorable (w : Nat) :
    erroresGrupo .admitir w 0 = 0 ∧ abstencionesGrupo .admitir w 0 = 0 := by
  constructor <;> rfl

theorem puro_desfavorable (w : Nat) :
    erroresGrupo .rechazar 0 w = 0 ∧ abstencionesGrupo .rechazar 0 w = 0 := by
  constructor <;> rfl

def grupo1 : Observacion := ⟨.primera, 8, 4⟩
def grupo2 : Observacion := ⟨.segunda, 8, 4⟩
def grupo3 : Observacion := ⟨.segunda, 6, 3⟩

theorem testigos_grupos (c : Convocatoria) :
    observacion c true 3 4 = observacion c false 4 3 ∧
    restringido c true 3 4 ∧ ¬ restringido c false 4 3 := by
  cases c <;> simp [observacion, restringido, quorum, presentes, favorables, negativos]

theorem testigos_grupos_amplios (c : Convocatoria) :
    observacion c true 3 4 = observacion c false 4 3 ∧
    amplio c true 3 4 ∧ ¬ amplio c false 4 3 := by
  cases c <;> simp [observacion, amplio, quorum, presentes, favorables, negativos]

theorem testigo_grupo3 :
    observacion .segunda true 2 3 = grupo3 ∧ observacion .segunda false 3 2 = grupo3 ∧
    amplio .segunda true 2 3 ∧ ¬ amplio .segunda false 3 2 := by
  simp [observacion, grupo3, amplio, quorum, presentes, favorables, negativos]

def mixtoAmplio (o : Observacion) : Prop := o = grupo1 ∨ o = grupo2 ∨ o = grupo3
def mixtoRestringido (o : Observacion) : Prop := o = grupo1 ∨ o = grupo2

theorem amplio_fuera_mixtos (c : Convocatoria) (pres : Bool) (a n e : Nat)
    (h : valido a n e) (hm : ¬ mixtoAmplio (observacion c pres a n)) :
    amplio c pres a n ↔ umbral c pres a n := by
  constructor
  · intro ha
    by_cases hu : umbral c pres a n
    · exact hu
    · exfalso
      have hd := (diferencia_amplio_umbral c pres a n e h).mp ⟨ha, hu⟩
      rcases hd with ⟨hp, h8 | h6⟩
      · rcases h8 with ⟨ha', hn, _⟩
        subst pres
        subst a
        subst n
        cases c <;> simp [mixtoAmplio, observacion, grupo1, grupo2, grupo3, presentes, favorables] at hm
      · rcases h6 with ⟨hc, ha', hn, _⟩
        subst c
        subst pres
        subst a
        subst n
        simp [mixtoAmplio, observacion, grupo1, grupo2, grupo3, presentes, favorables] at hm
  · intro hu
    exact restringido_implica_amplio c pres a n (umbral_implica_restringido c pres a n hu)

theorem restringido_fuera_mixtos (c : Convocatoria) (pres : Bool) (a n e : Nat)
    (h : valido a n e) (hm : ¬ mixtoRestringido (observacion c pres a n)) :
    restringido c pres a n ↔ umbral c pres a n := by
  constructor
  · intro hr
    by_cases hu : umbral c pres a n
    · exact hu
    · exfalso
      have hd := (diferencia_restringido_umbral c pres a n e h).mp ⟨hr, hu⟩
      rcases hd with ⟨hp, ha, hn, _⟩
      subst pres
      subst a
      subst n
      cases c <;> simp [mixtoRestringido, observacion, grupo1, grupo2, presentes, favorables] at hm
  · exact umbral_implica_restringido c pres a n

-- Pesos de la tabla finita de P4.3, no una enumeración Lean de los perfiles.
def erroresAmplioMixtos (d : Decisor) : Nat :=
  erroresGrupo (d grupo1) 35 35 + erroresGrupo (d grupo2) 35 35 + erroresGrupo (d grupo3) 210 210
def abstencionesAmplioMixtos (d : Decisor) : Nat :=
  abstencionesGrupo (d grupo1) 35 35 + abstencionesGrupo (d grupo2) 35 35 + abstencionesGrupo (d grupo3) 210 210
def erroresRestringidoMixtos (d : Decisor) : Nat :=
  erroresGrupo (d grupo1) 35 35 + erroresGrupo (d grupo2) 35 35
def abstencionesRestringidoMixtos (d : Decisor) : Nat :=
  abstencionesGrupo (d grupo1) 35 35 + abstencionesGrupo (d grupo2) 35 35

theorem perdida_amplio_mixtos (d : Decisor) :
    2 * erroresAmplioMixtos d + abstencionesAmplioMixtos d = 560 := by
  unfold erroresAmplioMixtos abstencionesAmplioMixtos
  have h1 := coste_balanceado 35 (d grupo1)
  have h2 := coste_balanceado 35 (d grupo2)
  have h3 := coste_balanceado 210 (d grupo3)
  omega

theorem perdida_restringido_mixtos (d : Decisor) :
    2 * erroresRestringidoMixtos d + abstencionesRestringidoMixtos d = 140 := by
  unfold erroresRestringidoMixtos abstencionesRestringidoMixtos
  have h1 := coste_balanceado 35 (d grupo1)
  have h2 := coste_balanceado 35 (d grupo2)
  omega

/-- Los errores y abstenciones de grupos puros sólo pueden añadir pérdida. -/
theorem cota_amplio (d : Decisor) (erroresPuros abstencionesPuras : Nat) :
    560 ≤ 2 * (erroresAmplioMixtos d + erroresPuros) +
      (abstencionesAmplioMixtos d + abstencionesPuras) := by
  have h := perdida_amplio_mixtos d
  omega

theorem cota_restringido (d : Decisor) (erroresPuros abstencionesPuras : Nat) :
    140 ≤ 2 * (erroresRestringidoMixtos d + erroresPuros) +
      (abstencionesRestringidoMixtos d + abstencionesPuras) := by
  have h := perdida_restringido_mixtos d
  omega

theorem minimo_amplio_sin_abstenciones (d : Decisor) (erroresPuros abstencionesPuras : Nat)
    (h : abstencionesAmplioMixtos d + abstencionesPuras = 0) :
    280 ≤ erroresAmplioMixtos d + erroresPuros := by
  have hc := cota_amplio d erroresPuros abstencionesPuras
  omega

theorem minimo_restringido_sin_abstenciones (d : Decisor) (erroresPuros abstencionesPuras : Nat)
    (h : abstencionesRestringidoMixtos d + abstencionesPuras = 0) :
    70 ≤ erroresRestringidoMixtos d + erroresPuros := by
  have hc := cota_restringido d erroresPuros abstencionesPuras
  omega

def tablaTres (x y z : Accion) : Decisor :=
  fun o => if o = grupo1 then x else if o = grupo2 then y else if o = grupo3 then z else decisorUmbral o

def tablaDos (x y : Accion) : Decisor :=
  fun o => if o = grupo1 then x else if o = grupo2 then y else decisorUmbral o

theorem tablaTres_acierta_fuera (x y z : Accion) (c : Convocatoria) (pres : Bool) (a n e : Nat)
    (h : valido a n e) (hm : ¬ mixtoAmplio (observacion c pres a n)) :
    acierta (tablaTres x y z (observacion c pres a n)) (amplio c pres a n) := by
  have h1 : observacion c pres a n ≠ grupo1 := fun he => hm (Or.inl he)
  have h2 : observacion c pres a n ≠ grupo2 := fun he => hm (Or.inr (Or.inl he))
  have h3 : observacion c pres a n ≠ grupo3 := fun he => hm (Or.inr (Or.inr he))
  rw [amplio_fuera_mixtos c pres a n e h hm]
  simpa [tablaTres, h1, h2, h3] using umbral_por_totales c pres a n

theorem tablaDos_acierta_fuera (x y : Accion) (c : Convocatoria) (pres : Bool) (a n e : Nat)
    (h : valido a n e) (hm : ¬ mixtoRestringido (observacion c pres a n)) :
    acierta (tablaDos x y (observacion c pres a n)) (restringido c pres a n) := by
  have h1 : observacion c pres a n ≠ grupo1 := fun he => hm (Or.inl he)
  have h2 : observacion c pres a n ≠ grupo2 := fun he => hm (Or.inr he)
  rw [restringido_fuera_mixtos c pres a n e h hm]
  simpa [tablaDos, h1, h2] using umbral_por_totales c pres a n

-- Orden de cada punto: (abstenciones, errores).
def puntosAmplio : List (Nat × Nat) := [(0, 280), (70, 245), (140, 210), (420, 70), (490, 35), (560, 0)]
def puntosRestringido : List (Nat × Nat) := [(0, 70), (70, 35), (140, 0)]

theorem puntos_amplio_exhaustivos (d : Decisor) :
    (abstencionesAmplioMixtos d, erroresAmplioMixtos d) ∈ puntosAmplio := by
  cases h1 : d grupo1 <;> cases h2 : d grupo2 <;> cases h3 : d grupo3 <;>
    simp [abstencionesAmplioMixtos, erroresAmplioMixtos, h1, h2, h3,
      erroresGrupo, abstencionesGrupo, puntosAmplio]

theorem puntos_restringido_exhaustivos (d : Decisor) :
    (abstencionesRestringidoMixtos d, erroresRestringidoMixtos d) ∈ puntosRestringido := by
  cases h1 : d grupo1 <;> cases h2 : d grupo2 <;>
    simp [abstencionesRestringidoMixtos, erroresRestringidoMixtos, h1, h2,
      erroresGrupo, abstencionesGrupo, puntosRestringido]

theorem puntos_amplio_realizables (p : Nat × Nat) (hp : p ∈ puntosAmplio) :
    ∃ x y z : Accion, (abstencionesAmplioMixtos (tablaTres x y z), erroresAmplioMixtos (tablaTres x y z)) = p := by
  simp [puntosAmplio] at hp
  rcases hp with h | h | h | h | h | h
  · subst p; exact ⟨.rechazar, .rechazar, .rechazar, rfl⟩
  · subst p; exact ⟨.abstenerse, .rechazar, .rechazar, rfl⟩
  · subst p; exact ⟨.abstenerse, .abstenerse, .rechazar, rfl⟩
  · subst p; exact ⟨.rechazar, .rechazar, .abstenerse, rfl⟩
  · subst p; exact ⟨.abstenerse, .rechazar, .abstenerse, rfl⟩
  · subst p; exact ⟨.abstenerse, .abstenerse, .abstenerse, rfl⟩

theorem puntos_restringido_realizables (p : Nat × Nat) (hp : p ∈ puntosRestringido) :
    ∃ x y : Accion, (abstencionesRestringidoMixtos (tablaDos x y), erroresRestringidoMixtos (tablaDos x y)) = p := by
  simp [puntosRestringido] at hp
  rcases hp with h | h | h
  · subst p; exact ⟨.rechazar, .rechazar, rfl⟩
  · subst p; exact ⟨.abstenerse, .rechazar, rfl⟩
  · subst p; exact ⟨.abstenerse, .abstenerse, rfl⟩

theorem conjuntos_puntos_amplio (p : Nat × Nat) :
    p ∈ puntosAmplio ↔ ∃ d : Decisor, (abstencionesAmplioMixtos d, erroresAmplioMixtos d) = p := by
  constructor
  · intro hp
    obtain ⟨x, y, z, h⟩ := puntos_amplio_realizables p hp
    exact ⟨tablaTres x y z, h⟩
  · rintro ⟨d, h⟩
    rw [← h]
    exact puntos_amplio_exhaustivos d

theorem conjuntos_puntos_restringido (p : Nat × Nat) :
    p ∈ puntosRestringido ↔ ∃ d : Decisor, (abstencionesRestringidoMixtos d, erroresRestringidoMixtos d) = p := by
  constructor
  · intro hp
    obtain ⟨x, y, h⟩ := puntos_restringido_realizables p hp
    exact ⟨tablaDos x y, h⟩
  · rintro ⟨d, h⟩
    rw [← h]
    exact puntos_restringido_exhaustivos d

/-- En una misma recta de pérdida no existe dominación estricta por ambos costes. -/
theorem no_dominacion (a1 e1 a2 e2 : Nat)
    (h : 2 * e1 + a1 = 2 * e2 + a2) (ha : a1 ≤ a2) (he : e1 ≤ e2) :
    a1 = a2 ∧ e1 = e2 := by
  omega

/-- Los extremos sin abstención se alcanzan con tablas que resuelven los grupos puros. -/
theorem alcanza_minimo_amplio :
    abstencionesAmplioMixtos (tablaTres .rechazar .rechazar .rechazar) = 0 ∧
    erroresAmplioMixtos (tablaTres .rechazar .rechazar .rechazar) = 280 := by
  constructor <;> rfl

theorem alcanza_minimo_restringido :
    abstencionesRestringidoMixtos (tablaDos .rechazar .rechazar) = 0 ∧
    erroresRestringidoMixtos (tablaDos .rechazar .rechazar) = 70 := by
  constructor <;> rfl

/-- Ningún decisor, ni con otros costes puros, domina estrictamente un punto alcanzable. -/
theorem frontera_amplio_no_dominada (p : Nat × Nat) (hp : p ∈ puntosAmplio)
    (d : Decisor) (erroresPuros abstencionesPuras : Nat)
    (ha : abstencionesAmplioMixtos d + abstencionesPuras ≤ p.1)
    (he : erroresAmplioMixtos d + erroresPuros ≤ p.2) :
    abstencionesAmplioMixtos d + abstencionesPuras = p.1 ∧
    erroresAmplioMixtos d + erroresPuros = p.2 := by
  obtain ⟨d0, hd0⟩ := (conjuntos_puntos_amplio p).mp hp
  have h := perdida_amplio_mixtos d0
  have ha0 : abstencionesAmplioMixtos d0 = p.1 := congrArg Prod.fst hd0
  have he0 : erroresAmplioMixtos d0 = p.2 := congrArg Prod.snd hd0
  rw [ha0, he0] at h
  have hb := cota_amplio d erroresPuros abstencionesPuras
  omega

theorem frontera_restringido_no_dominada (p : Nat × Nat) (hp : p ∈ puntosRestringido)
    (d : Decisor) (erroresPuros abstencionesPuras : Nat)
    (ha : abstencionesRestringidoMixtos d + abstencionesPuras ≤ p.1)
    (he : erroresRestringidoMixtos d + erroresPuros ≤ p.2) :
    abstencionesRestringidoMixtos d + abstencionesPuras = p.1 ∧
    erroresRestringidoMixtos d + erroresPuros = p.2 := by
  obtain ⟨d0, hd0⟩ := (conjuntos_puntos_restringido p).mp hp
  have h := perdida_restringido_mixtos d0
  have ha0 : abstencionesRestringidoMixtos d0 = p.1 := congrArg Prod.fst hd0
  have he0 : erroresRestringidoMixtos d0 = p.2 := congrArg Prod.snd hd0
  rw [ha0, he0] at h
  have hb := cota_restringido d erroresPuros abstencionesPuras
  omega

#print axioms acierta_opuestos
#print axioms intercambio_observacion
#print axioms imposible_amplio
#print axioms imposible_restringido
#print axioms emitir_acierta
#print axioms umbral_por_totales
#print axioms umbral_no_abstiene
#print axioms amplio_con_presidencia
#print axioms restringido_con_presidencia
#print axioms coste_balanceado
#print axioms puro_favorable
#print axioms puro_desfavorable
#print axioms testigos_grupos
#print axioms testigos_grupos_amplios
#print axioms testigo_grupo3
#print axioms amplio_fuera_mixtos
#print axioms restringido_fuera_mixtos
#print axioms perdida_amplio_mixtos
#print axioms perdida_restringido_mixtos
#print axioms cota_amplio
#print axioms cota_restringido
#print axioms minimo_amplio_sin_abstenciones
#print axioms minimo_restringido_sin_abstenciones
#print axioms tablaTres_acierta_fuera
#print axioms tablaDos_acierta_fuera
#print axioms puntos_amplio_exhaustivos
#print axioms puntos_restringido_exhaustivos
#print axioms puntos_amplio_realizables
#print axioms puntos_restringido_realizables
#print axioms conjuntos_puntos_amplio
#print axioms conjuntos_puntos_restringido
#print axioms no_dominacion
#print axioms alcanza_minimo_amplio
#print axioms alcanza_minimo_restringido
#print axioms frontera_amplio_no_dominada
#print axioms frontera_restringido_no_dominada

end ConsejoP4.Coste
