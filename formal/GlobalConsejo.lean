import ConteoConsejo

namespace ConsejoP4.Global
open Coste Conteo
set_option autoImplicit false

structure Perfil where
  convocatoria : Convocatoria
  presidencia : Bool
  otros : List Voto
  deriving DecidableEq, Repr

def bloque (c : Convocatoria) (s : Bool) : List Perfil :=
  (palabras 7).map (Perfil.mk c s)

def universo : List Perfil :=
  bloque .primera true ++ (bloque .primera false ++
    (bloque .segunda true ++ bloque .segunda false))

def nominal (f : Perfil → Bool) : Nat := universo.countP f

def observa (p : Perfil) : Observacion :=
  observacion p.convocatoria p.presidencia (cantidad .si p.otros) (cantidad .no p.otros)

def positivo (r : Bool) (p : Perfil) : Bool :=
  decide (objetivoConPresidencia r (observa p) p.presidencia)

def error (r : Bool) (d : Decisor) (p : Perfil) : Bool :=
  match d (observa p) with
  | .admitir => !positivo r p
  | .rechazar => positivo r p
  | .abstenerse => false

def abstencion (d : Decisor) (p : Perfil) : Bool :=
  decide (d (observa p) = .abstenerse)

def erroresNominales (r : Bool) (d : Decisor) : Nat := nominal (error r d)
def abstencionesNominales (d : Decisor) : Nat := nominal (abstencion d)

def marca (g : Observacion) (p : Perfil) : Bool := decide (observa p = g)

def fueraAmplio (p : Perfil) : Bool := !(marca grupo1 p || marca grupo2 p || marca grupo3 p)
def fueraRestringido (p : Perfil) : Bool := !(marca grupo1 p || marca grupo2 p)

theorem universo_longitud : universo.length = 8748 := by
  simp [universo, bloque, longitud_palabras]

theorem miembro_universo (p : Perfil) : p ∈ universo ↔ p.otros.length = 7 := by
  cases p with
  | mk c s l =>
    cases c <;> cases s <;> simp [universo, bloque, mem_palabras]

private theorem bloque_nodup (c : Convocatoria) (s : Bool) :
    (bloque c s).Nodup := by
  unfold bloque
  generalize he : palabras 7 = l
  have h : l.Nodup := he ▸ palabras_sin_duplicados 7
  clear he
  induction l with
  | nil => simp
  | cons a l ih =>
    have hd := List.nodup_cons.mp h
    rw [List.map_cons, List.nodup_cons]
    constructor
    · intro hm
      obtain ⟨b, hb, eq⟩ := List.mem_map.mp hm
      have hab : b = a := congrArg Perfil.otros eq
      exact hd.1 (hab ▸ hb)
    · exact ih hd.2

private theorem bloque_disjunto {c d : Convocatoria} {s t : Bool}
    (h : c ≠ d ∨ s ≠ t) :
    ∀ x ∈ bloque c s, ∀ y ∈ bloque d t, x ≠ y := by
  intro x hx y hy he
  obtain ⟨a, _, rfl⟩ := List.mem_map.mp hx
  obtain ⟨b, _, hb⟩ := List.mem_map.mp hy
  rw [← hb] at he
  rcases h with h | h
  · exact h (congrArg Perfil.convocatoria he)
  · exact h (congrArg Perfil.presidencia he)

theorem universo_nodup : universo.Nodup := by
  unfold universo
  refine List.nodup_append.mpr ⟨bloque_nodup _ _, ?_, ?_⟩
  · refine List.nodup_append.mpr ⟨bloque_nodup _ _, ?_, ?_⟩
    · exact List.nodup_append.mpr ⟨bloque_nodup _ _, bloque_nodup _ _,
        bloque_disjunto (by decide)⟩
    · intro x hx y hy
      rcases List.mem_append.mp hy with hy | hy
      · exact bloque_disjunto (by decide) x hx y hy
      · exact bloque_disjunto (by decide) x hx y hy
  · intro x hx y hy
    rcases List.mem_append.mp hy with hy | hy
    · exact bloque_disjunto (by decide) x hx y hy
    · rcases List.mem_append.mp hy with hy | hy
      · exact bloque_disjunto (by decide) x hx y hy
      · exact bloque_disjunto (by decide) x hx y hy

theorem positivo_equiv (r : Bool) (p : Perfil) :
    positivo r p = true ↔
      (if r then restringido p.convocatoria p.presidencia (cantidad .si p.otros) (cantidad .no p.otros)
       else amplio p.convocatoria p.presidencia (cantidad .si p.otros) (cantidad .no p.otros)) := by
  cases p with
  | mk c s l =>
    cases c <;> cases s <;> cases r <;>
      simp [positivo, observa, observacion, objetivoConPresidencia, quorumObservado,
        amplio, restringido, quorum, presentes, favorables, negativos] <;> omega

private theorem bloque_peso (c : Convocatoria) (s : Bool) (g : Observacion) (t : Bool) :
    (bloque c s).countP (fun p => marca g p && decide (p.presidencia = t)) =
      if c = g.convocatoria ∧ s = t then (palabras 7).countP (observada c s g) else 0 := by
  by_cases hc : c = g.convocatoria
  · by_cases hs : s = t
    · simp [bloque, List.countP_map, Function.comp_def, marca, observa, hc, hs] <;> rfl
    · simp [bloque, List.countP_map, Function.comp_def, hs]
  · have hneq : ∀ l, observa (Perfil.mk c s l) ≠ g :=
      fun l h => hc (congrArg Observacion.convocatoria h)
    simp [bloque, List.countP_map, Function.comp_def, marca, hneq, hc]

theorem peso_nominal (g : Observacion) (s : Bool) :
    nominal (fun p => marca g p && decide (p.presidencia = s)) =
      (palabras 7).countP (observada g.convocatoria s g) := by
  simp only [nominal, universo, List.countP_append, bloque_peso]
  cases g.convocatoria <;> cases s <;> simp

private theorem particion_dos {α : Type} (l : List α) (f a : α → Bool) :
    l.countP f = l.countP (fun x => a x && f x) +
      l.countP (fun x => !a x && f x) := by
  induction l with
  | nil => simp
  | cons x xs ih =>
    cases ha : a x <;> cases hf : f x <;>
      simp [ha, hf, ih] <;> omega

private theorem particion_tres {α : Type} (l : List α) (f a b c : α → Bool)
    (hab : ∀ x, a x = true → b x = false)
    (hac : ∀ x, a x = true → c x = false)
    (hbc : ∀ x, b x = true → c x = false) :
    l.countP f = l.countP (fun x => a x && f x) +
      l.countP (fun x => b x && f x) + l.countP (fun x => c x && f x) +
      l.countP (fun x => !(a x || b x || c x) && f x) := by
  induction l with
  | nil => simp
  | cons x xs ih =>
    have habx := hab x
    have hacx := hac x
    have hbcx := hbc x
    cases ha : a x <;> cases hb : b x <;> cases hc : c x <;> cases hf : f x <;>
      simp_all <;> omega

private theorem marcas_disjuntas {g h : Observacion} (he : g ≠ h) (p : Perfil) :
    marca g p = true → marca h p = false := by
  simp [marca]
  intro hg hh
  exact he (hg.symm.trans hh)

theorem descomponer_amplio (f : Perfil → Bool) :
    nominal f = nominal (fun p => marca grupo1 p && f p) +
      nominal (fun p => marca grupo2 p && f p) +
      nominal (fun p => marca grupo3 p && f p) +
      nominal (fun p => fueraAmplio p && f p) := by
  exact particion_tres universo f (marca grupo1) (marca grupo2) (marca grupo3)
    (marcas_disjuntas (by decide)) (marcas_disjuntas (by decide)) (marcas_disjuntas (by decide))

theorem descomponer_restringido (f : Perfil → Bool) :
    nominal f = nominal (fun p => marca grupo1 p && f p) +
      nominal (fun p => marca grupo2 p && f p) +
      nominal (fun p => fueraRestringido p && f p) := by
  have h := particion_tres universo f (marca grupo1) (marca grupo2) (fun _ => false)
    (marcas_disjuntas (by decide)) (by simp) (by simp)
  simpa [nominal, fueraRestringido] using h

private theorem positivo_grupo1 (r : Bool) (p : Perfil) (h : observa p = grupo1) :
    positivo r p = p.presidencia := by
  cases hs : p.presidencia <;> cases r <;> simp [positivo, h, hs, grupo1, objetivoConPresidencia, quorumObservado]

private theorem positivo_grupo2 (r : Bool) (p : Perfil) (h : observa p = grupo2) :
    positivo r p = p.presidencia := by
  cases hs : p.presidencia <;> cases r <;> simp [positivo, h, hs, grupo2, objetivoConPresidencia, quorumObservado]

private theorem positivo_grupo3 (p : Perfil) (h : observa p = grupo3) :
    positivo false p = p.presidencia := by
  cases hs : p.presidencia <;> simp [positivo, h, hs, grupo3, objetivoConPresidencia, quorumObservado]

private theorem error_grupo (r : Bool) (d : Decisor) (g : Observacion) (w : Nat)
    (hp : ∀ p, observa p = g → positivo r p = p.presidencia)
    (hsi : nominal (fun p => marca g p && decide (p.presidencia = true)) = w)
    (hno : nominal (fun p => marca g p && decide (p.presidencia = false)) = w) :
    nominal (fun p => marca g p && error r d p) = erroresGrupo (d g) w w := by
  cases hd : d g with
  | admitir =>
    rw [erroresGrupo, ← hno]
    apply List.countP_congr
    intro p _
    by_cases h : observa p = g
    · cases hs : p.presidencia <;> simp [marca, error, h, hd, hp p h, hs]
    · simp [marca, h]
  | rechazar =>
    rw [erroresGrupo, ← hsi]
    apply List.countP_congr
    intro p _
    by_cases h : observa p = g
    · cases hs : p.presidencia <;> simp [marca, error, h, hd, hp p h, hs]
    · simp [marca, h]
  | abstenerse =>
    rw [erroresGrupo]
    unfold nominal
    have h : (fun p => marca g p && error r d p) = (fun _ : Perfil => false) := by
      funext p
      by_cases hg : observa p = g <;> simp [marca, error, hg, hd]
    rw [h]
    simp

private theorem abstencion_grupo (d : Decisor) (g : Observacion) (w : Nat)
    (hsi : nominal (fun p => marca g p && decide (p.presidencia = true)) = w)
    (hno : nominal (fun p => marca g p && decide (p.presidencia = false)) = w) :
    nominal (fun p => marca g p && abstencion d p) = abstencionesGrupo (d g) w w := by
  have htotal : nominal (marca g) = w + w := by
    have h := particion_dos universo (marca g) Perfil.presidencia
    have hs : (fun p => p.presidencia && marca g p) =
        (fun p => marca g p && decide (p.presidencia = true)) := by
      funext p
      cases p.presidencia <;> simp
    have hn : (fun p => !p.presidencia && marca g p) =
        (fun p => marca g p && decide (p.presidencia = false)) := by
      funext p
      cases p.presidencia <;> simp
    rw [hs, hn] at h
    calc
      nominal (marca g) = nominal (fun p => marca g p && decide (p.presidencia = true)) +
          nominal (fun p => marca g p && decide (p.presidencia = false)) := h
      _ = w + w := by rw [hsi, hno]
  cases hd : d g with
  | abstenerse =>
    rw [abstencionesGrupo, ← htotal]
    apply List.countP_congr
    intro p _
    by_cases h : observa p = g <;> simp [marca, abstencion, h, hd]
  | admitir | rechazar =>
    simp only [abstencionesGrupo]
    unfold nominal
    have h : (fun p => marca g p && abstencion d p) = (fun _ : Perfil => false) := by
      funext p
      by_cases hg : observa p = g <;> simp [marca, abstencion, hg, hd]
    rw [h]
    simp

private theorem grupo1_coste (r : Bool) (d : Decisor) :
    nominal (fun p => marca grupo1 p && error r d p) = erroresGrupo (d grupo1) 35 35 ∧
    nominal (fun p => marca grupo1 p && abstencion d p) = abstencionesGrupo (d grupo1) 35 35 := by
  have hs := (peso_nominal grupo1 true).trans peso_grupo1_si
  have hn := (peso_nominal grupo1 false).trans peso_grupo1_no
  exact ⟨error_grupo r d grupo1 35 (positivo_grupo1 r) hs hn,
    abstencion_grupo d grupo1 35 hs hn⟩

private theorem grupo2_coste (r : Bool) (d : Decisor) :
    nominal (fun p => marca grupo2 p && error r d p) = erroresGrupo (d grupo2) 35 35 ∧
    nominal (fun p => marca grupo2 p && abstencion d p) = abstencionesGrupo (d grupo2) 35 35 := by
  have hs := (peso_nominal grupo2 true).trans peso_grupo2_si
  have hn := (peso_nominal grupo2 false).trans peso_grupo2_no
  exact ⟨error_grupo r d grupo2 35 (positivo_grupo2 r) hs hn,
    abstencion_grupo d grupo2 35 hs hn⟩

private theorem grupo3_coste (d : Decisor) :
    nominal (fun p => marca grupo3 p && error false d p) = erroresGrupo (d grupo3) 210 210 ∧
    nominal (fun p => marca grupo3 p && abstencion d p) = abstencionesGrupo (d grupo3) 210 210 := by
  have hs := (peso_nominal grupo3 true).trans peso_grupo3_si
  have hn := (peso_nominal grupo3 false).trans peso_grupo3_no
  exact ⟨error_grupo false d grupo3 210 positivo_grupo3 hs hn,
    abstencion_grupo d grupo3 210 hs hn⟩

theorem coste_nominal_amplio (d : Decisor) :
    erroresNominales false d = erroresAmplioMixtos d +
      nominal (fun p => fueraAmplio p && error false d p) ∧
    abstencionesNominales d = abstencionesAmplioMixtos d +
      nominal (fun p => fueraAmplio p && abstencion d p) := by
  constructor
  · unfold erroresNominales erroresAmplioMixtos
    rw [descomponer_amplio (error false d), (grupo1_coste false d).1,
      (grupo2_coste false d).1, (grupo3_coste d).1]
  · unfold abstencionesNominales abstencionesAmplioMixtos
    rw [descomponer_amplio (abstencion d), (grupo1_coste false d).2,
      (grupo2_coste false d).2, (grupo3_coste d).2]

theorem coste_nominal_restringido (d : Decisor) :
    erroresNominales true d = erroresRestringidoMixtos d +
      nominal (fun p => fueraRestringido p && error true d p) ∧
    abstencionesNominales d = abstencionesRestringidoMixtos d +
      nominal (fun p => fueraRestringido p && abstencion d p) := by
  constructor
  · unfold erroresNominales erroresRestringidoMixtos
    rw [descomponer_restringido (error true d), (grupo1_coste true d).1, (grupo2_coste true d).1]
  · unfold abstencionesNominales abstencionesRestringidoMixtos
    rw [descomponer_restringido (abstencion d), (grupo1_coste true d).2, (grupo2_coste true d).2]

theorem cota_nominal_amplio (d : Decisor) :
    560 ≤ 2 * erroresNominales false d + abstencionesNominales d := by
  rw [(coste_nominal_amplio d).1, (coste_nominal_amplio d).2]
  exact cota_amplio d _ _

theorem cota_nominal_restringido (d : Decisor) :
    140 ≤ 2 * erroresNominales true d + abstencionesNominales d := by
  rw [(coste_nominal_restringido d).1, (coste_nominal_restringido d).2]
  exact cota_restringido d _ _

private theorem acierto_sin_coste (r : Bool) (d : Decisor) (p : Perfil)
    (h : acierta (d (observa p)) (positivo r p = true)) :
    error r d p = false ∧ abstencion d p = false := by
  cases hd : d (observa p) <;> cases hp : positivo r p <;>
    simp [acierta, hd, hp, error, abstencion] at *

private theorem valido_perfil (p : Perfil) (hp : p ∈ universo) :
    valido (cantidad .si p.otros) (cantidad .no p.otros) (cantidad .ausente p.otros) := by
  unfold valido
  rw [sum_cantidades, (miembro_universo p).mp hp]

private theorem puro_amplio (x y z : Accion) :
    nominal (fun p => fueraAmplio p && error false (tablaTres x y z) p) = 0 ∧
    nominal (fun p => fueraAmplio p && abstencion (tablaTres x y z) p) = 0 := by
  have h : ∀ p ∈ universo, fueraAmplio p = true →
      error false (tablaTres x y z) p = false ∧ abstencion (tablaTres x y z) p = false := by
    intro p hp hf
    have hm : ¬ mixtoAmplio (observa p) := by
      simpa [fueraAmplio, marca, mixtoAmplio, and_assoc] using hf
    have ha := tablaTres_acierta_fuera x y z p.convocatoria p.presidencia
      (cantidad .si p.otros) (cantidad .no p.otros) (cantidad .ausente p.otros)
      (valido_perfil p hp) hm
    exact acierto_sin_coste false _ p (by rwa [positivo_equiv] )
  constructor
  · unfold nominal
    rw [List.countP_congr (q := fun _ => false) (by
      intro p hp
      cases hf : fueraAmplio p
      · simp
      · simp [(h p hp hf).1])]
    simp
  · unfold nominal
    rw [List.countP_congr (q := fun _ => false) (by
      intro p hp
      cases hf : fueraAmplio p
      · simp
      · simp [(h p hp hf).2])]
    simp

private theorem puro_restringido (x y : Accion) :
    nominal (fun p => fueraRestringido p && error true (tablaDos x y) p) = 0 ∧
    nominal (fun p => fueraRestringido p && abstencion (tablaDos x y) p) = 0 := by
  have h : ∀ p ∈ universo, fueraRestringido p = true →
      error true (tablaDos x y) p = false ∧ abstencion (tablaDos x y) p = false := by
    intro p hp hf
    have hm : ¬ mixtoRestringido (observa p) := by
      simpa [fueraRestringido, marca, mixtoRestringido] using hf
    have ha := tablaDos_acierta_fuera x y p.convocatoria p.presidencia
      (cantidad .si p.otros) (cantidad .no p.otros) (cantidad .ausente p.otros)
      (valido_perfil p hp) hm
    exact acierto_sin_coste true _ p (by rwa [positivo_equiv])
  constructor
  · unfold nominal
    rw [List.countP_congr (q := fun _ => false) (by
      intro p hp
      cases hf : fueraRestringido p
      · simp
      · simp [(h p hp hf).1])]
    simp
  · unfold nominal
    rw [List.countP_congr (q := fun _ => false) (by
      intro p hp
      cases hf : fueraRestringido p
      · simp
      · simp [(h p hp hf).2])]
    simp

theorem testigo_amplio_rechazar :
    erroresNominales false (tablaTres .rechazar .rechazar .rechazar) = 280 ∧
    abstencionesNominales (tablaTres .rechazar .rechazar .rechazar) = 0 := by
  have h := puro_amplio .rechazar .rechazar .rechazar
  rw [(coste_nominal_amplio _).1, (coste_nominal_amplio _).2, h.1, h.2]
  exact ⟨alcanza_minimo_amplio.2, alcanza_minimo_amplio.1⟩

theorem testigo_restringido_rechazar :
    erroresNominales true (tablaDos .rechazar .rechazar) = 70 ∧
    abstencionesNominales (tablaDos .rechazar .rechazar) = 0 := by
  have h := puro_restringido .rechazar .rechazar
  rw [(coste_nominal_restringido _).1, (coste_nominal_restringido _).2, h.1, h.2]
  exact ⟨alcanza_minimo_restringido.2, alcanza_minimo_restringido.1⟩

def vectorNominal (r : Bool) (d : Decisor) : Nat × Nat :=
  (abstencionesNominales d, erroresNominales r d)

theorem puntos_nominales_amplio_realizables (p : Nat × Nat) (hp : p ∈ puntosAmplio) :
    ∃ d : Decisor, vectorNominal false d = p := by
  obtain ⟨x, y, z, h⟩ := puntos_amplio_realizables p hp
  have hc := coste_nominal_amplio (tablaTres x y z)
  have h0 := puro_amplio x y z
  refine ⟨tablaTres x y z, ?_⟩
  unfold vectorNominal
  rw [hc.1, hc.2, h0.1, h0.2]
  simpa using h

theorem puntos_nominales_restringido_realizables (p : Nat × Nat) (hp : p ∈ puntosRestringido) :
    ∃ d : Decisor, vectorNominal true d = p := by
  obtain ⟨x, y, h⟩ := puntos_restringido_realizables p hp
  have hc := coste_nominal_restringido (tablaDos x y)
  have h0 := puro_restringido x y
  refine ⟨tablaDos x y, ?_⟩
  unfold vectorNominal
  rw [hc.1, hc.2, h0.1, h0.2]
  simpa using h

/-- El vector pertenece a la frontera si se alcanza y ningún vector de un
    decisor reduce un coste sin aumentar el otro. -/
def noDominado (r : Bool) (p : Nat × Nat) : Prop :=
  (∃ d, vectorNominal r d = p) ∧
  (∀ d, (vectorNominal r d).1 ≤ p.1 → (vectorNominal r d).2 ≤ p.2 →
    vectorNominal r d = p)

theorem frontera_nominal_amplio (p : Nat × Nat) :
    p ∈ puntosAmplio ↔ noDominado false p := by
  constructor
  · intro hp
    refine ⟨puntos_nominales_amplio_realizables p hp, ?_⟩
    intro d ha he
    have hc := coste_nominal_amplio d
    change abstencionesNominales d ≤ p.1 at ha
    change erroresNominales false d ≤ p.2 at he
    rw [hc.2] at ha
    rw [hc.1] at he
    have h := frontera_amplio_no_dominada p hp d _ _ ha he
    unfold vectorNominal
    rw [hc.1, hc.2]
    exact Prod.ext h.1 h.2
  · rintro ⟨⟨d, hd⟩, hn⟩
    let q := (abstencionesAmplioMixtos d, erroresAmplioMixtos d)
    have hq : q ∈ puntosAmplio := puntos_amplio_exhaustivos d
    obtain ⟨d0, h0⟩ := puntos_nominales_amplio_realizables q hq
    have hc := coste_nominal_amplio d
    have ha : (vectorNominal false d0).1 ≤ p.1 := by
      rw [h0, ← hd]
      change abstencionesAmplioMixtos d ≤ abstencionesNominales d
      omega
    have he : (vectorNominal false d0).2 ≤ p.2 := by
      rw [h0, ← hd]
      change erroresAmplioMixtos d ≤ erroresNominales false d
      omega
    have hqp := h0.symm.trans (hn d0 ha he)
    exact hqp ▸ hq

theorem frontera_nominal_restringido (p : Nat × Nat) :
    p ∈ puntosRestringido ↔ noDominado true p := by
  constructor
  · intro hp
    refine ⟨puntos_nominales_restringido_realizables p hp, ?_⟩
    intro d ha he
    have hc := coste_nominal_restringido d
    change abstencionesNominales d ≤ p.1 at ha
    change erroresNominales true d ≤ p.2 at he
    rw [hc.2] at ha
    rw [hc.1] at he
    have h := frontera_restringido_no_dominada p hp d _ _ ha he
    unfold vectorNominal
    rw [hc.1, hc.2]
    exact Prod.ext h.1 h.2
  · rintro ⟨⟨d, hd⟩, hn⟩
    let q := (abstencionesRestringidoMixtos d, erroresRestringidoMixtos d)
    have hq : q ∈ puntosRestringido := puntos_restringido_exhaustivos d
    obtain ⟨d0, h0⟩ := puntos_nominales_restringido_realizables q hq
    have hc := coste_nominal_restringido d
    have ha : (vectorNominal true d0).1 ≤ p.1 := by
      rw [h0, ← hd]
      change abstencionesRestringidoMixtos d ≤ abstencionesNominales d
      omega
    have he : (vectorNominal true d0).2 ≤ p.2 := by
      rw [h0, ← hd]
      change erroresRestringidoMixtos d ≤ erroresNominales true d
      omega
    have hqp := h0.symm.trans (hn d0 ha he)
    exact hqp ▸ hq

#print axioms universo_longitud
#print axioms miembro_universo
#print axioms universo_nodup
#print axioms positivo_equiv
#print axioms peso_nominal
#print axioms descomponer_amplio
#print axioms descomponer_restringido
#print axioms coste_nominal_amplio
#print axioms coste_nominal_restringido
#print axioms cota_nominal_amplio
#print axioms cota_nominal_restringido
#print axioms testigo_amplio_rechazar
#print axioms testigo_restringido_rechazar
#print axioms puntos_nominales_amplio_realizables
#print axioms puntos_nominales_restringido_realizables
#print axioms frontera_nominal_amplio
#print axioms frontera_nominal_restringido

end ConsejoP4.Global
