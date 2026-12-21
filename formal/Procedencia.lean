import Std

namespace LexLean.Procedencia
set_option autoImplicit false

variable {α β γ : Type}
variable [DecidableEq β]

/-- Un censo finito de observaciones. Cada clave aparece una sola vez. -/
def unicos : List β → List β
  | [] => []
  | b :: bs =>
    let ks := unicos bs
    if b ∈ ks then ks else b :: ks

theorem mem_unicos (bs : List β) (b : β) :
    b ∈ unicos bs ↔ b ∈ bs := by
  induction bs generalizing b with
  | nil => simp [unicos]
  | cons a as ih =>
    simp only [unicos]
    by_cases ha : a ∈ unicos as
    · simp only [ha, ite_true]
      have hm := (ih a).mp ha
      simp only [List.mem_cons, ih]
      constructor
      · exact Or.inr
      · intro h
        rcases h with h | h
        · exact h ▸ hm
        · exact h
    · simp [ha, ih]

theorem unicos_nodup (bs : List β) : (unicos bs).Nodup := by
  induction bs with
  | nil => simp [unicos]
  | cons b bs ih =>
    simp only [unicos]
    by_cases h : b ∈ unicos bs <;> simp [h, ih]

def claves (xs : List α) (obs : α → β) : List β := unicos (xs.map obs)

/-- Certifica la cobertura de una lista externa de claves observables. -/
def Enumera (xs : List α) (obs : α → β) (ks : List β) : Prop :=
  ks.Nodup ∧ ∀ b, b ∈ ks ↔ ∃ x ∈ xs, obs x = b

theorem claves_enumera (xs : List α) (obs : α → β) : Enumera xs obs (claves xs obs) := by
  constructor
  · exact unicos_nodup _
  · intro b
    simp [claves, mem_unicos]

def fibra (xs : List α) (obs : α → β) (b : β) : List α :=
  xs.filter (fun x => decide (obs x = b))

def grupos (xs : List α) (obs : α → β) (ks : List β) : List (β × List α) :=
  ks.map (fun b => (b, fibra xs obs b))

def aplanar (xs : List α) (obs : α → β) (ks : List β) : List α :=
  ks.flatMap (fibra xs obs)

theorem aplanar_grupos (xs : List α) (obs : α → β) (ks : List β) :
    (grupos xs obs ks).flatMap Prod.snd = aplanar xs obs ks := by
  induction ks with
  | nil => rfl
  | cons b bs ih => simp [grupos, aplanar] at ih ⊢; exact ih

theorem mem_fibra (xs : List α) (obs : α → β) (b : β) (x : α) :
    x ∈ fibra xs obs b ↔ x ∈ xs ∧ obs x = b := by
  simp [fibra]

theorem fibras_disjuntas (xs : List α) (obs : α → β) {b c : β} (h : b ≠ c)
    {x : α} (hb : x ∈ fibra xs obs b) (hc : x ∈ fibra xs obs c) : False :=
  h (((mem_fibra xs obs b x).mp hb).2.symm.trans ((mem_fibra xs obs c x).mp hc).2)

theorem fibra_nodup (xs : List α) (obs : α → β) (b : β) (h : xs.Nodup) :
    (fibra xs obs b).Nodup :=
  List.filter_sublist.nodup h

theorem mem_aplanar (xs : List α) (obs : α → β) (ks : List β) (x : α) :
    x ∈ aplanar xs obs ks ↔ x ∈ xs ∧ obs x ∈ ks := by
  unfold aplanar
  rw [List.mem_flatMap]
  constructor
  · rintro ⟨b, hb, hx⟩
    obtain ⟨hm, he⟩ := (mem_fibra xs obs b x).mp hx
    exact ⟨hm, he.symm ▸ hb⟩
  · rintro ⟨hx, hb⟩
    exact ⟨obs x, hb, (mem_fibra xs obs (obs x) x).mpr ⟨hx, rfl⟩⟩

theorem aplanar_nodup (xs : List α) (obs : α → β) (ks : List β)
    (hx : xs.Nodup) (hk : ks.Nodup) : (aplanar xs obs ks).Nodup := by
  induction ks with
  | nil => simp [aplanar]
  | cons b bs ih =>
    have hd := List.nodup_cons.mp hk
    change (fibra xs obs b ++ aplanar xs obs bs).Nodup
    refine List.nodup_append.mpr ⟨fibra_nodup xs obs b hx, ih hd.2, ?_⟩
    intro x hxb y hy he
    subst y
    have h := (mem_fibra xs obs b x).mp hxb
    have hm := (mem_aplanar xs obs bs x).mp hy
    exact hd.1 (h.2 ▸ hm.2)

variable [DecidableEq α]

theorem particion_perm (xs : List α) (obs : α → β) (ks : List β)
    (hx : xs.Nodup) (hk : Enumera xs obs ks) :
    List.Perm (aplanar xs obs ks) xs := by
  apply List.perm_iff_count.mpr
  intro x
  rw [(aplanar_nodup xs obs ks hx hk.1).count, hx.count]
  have hm : x ∈ aplanar xs obs ks ↔ x ∈ xs := by
    rw [mem_aplanar]
    exact ⟨And.left, fun h => ⟨h, (hk.2 (obs x)).mpr ⟨x, h, rfl⟩⟩⟩
  simp [hm]

def correcto (obs : α → β) (r : β → Option α) (x : α) : Bool :=
  decide (r (obs x) = some x)

def aciertos (xs : List α) (obs : α → β) (r : β → Option α) : Nat :=
  xs.countP (correcto obs r)

def abstiene (obs : α → β) (r : β → Option α) (x : α) : Bool :=
  (r (obs x)).isNone

def abstenciones (xs : List α) (obs : α → β) (r : β → Option α) : Nat :=
  xs.countP (abstiene obs r)

def error (obs : α → β) (r : β → Option α) (x : α) : Bool :=
  (r (obs x)).isSome && !correcto obs r x

def errores (xs : List α) (obs : α → β) (r : β → Option α) : Nat :=
  xs.countP (error obs r)

def SinErrores (xs : List α) (obs : α → β) (r : β → Option α) : Prop :=
  ∀ x ∈ xs, r (obs x) = none ∨ r (obs x) = some x

omit [DecidableEq β] in
theorem cero_errores_iff (xs : List α) (obs : α → β) (r : β → Option α) :
    errores xs obs r = 0 ↔ SinErrores xs obs r := by
  unfold errores SinErrores
  rw [List.countP_eq_zero]
  constructor
  · intro h x hx
    have he := h x hx
    cases hr : r (obs x) <;> simp [error, correcto, hr] at he ⊢
    exact he
  · intro h x hx
    have he := h x hx
    cases hr : r (obs x) <;> simp [error, correcto, hr] at he ⊢
    exact he

omit [DecidableEq β] in
theorem cuenta_total (xs : List α) (obs : α → β) (r : β → Option α) :
    aciertos xs obs r + errores xs obs r + abstenciones xs obs r = xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    unfold aciertos errores abstenciones at ih ⊢
    simp only [List.countP_cons, List.length_cons]
    cases hr : r (obs x) with
    | none => simp [correcto, error, abstiene, hr] <;> omega
    | some y =>
      by_cases he : y = x <;> simp [correcto, error, abstiene, hr, he] <;> omega
private theorem cuenta_fibra (xs : List α) (obs : α → β) (b : β) (r : β → Option α) :
    aciertos (fibra xs obs b) obs r =
      match r b with
      | none => 0
      | some y => (fibra xs obs b).count y := by
  cases hr : r b with
  | none =>
    apply List.countP_eq_zero.mpr
    intro x hx
    simp [correcto, (mem_fibra xs obs b x).mp hx |>.2, hr]
  | some y =>
    change aciertos (fibra xs obs b) obs r = (fibra xs obs b).count y
    rw [List.count_eq_countP]
    apply List.countP_congr
    intro x hx
    simp [correcto, (mem_fibra xs obs b x).mp hx |>.2, hr] <;> exact eq_comm

theorem cota_fibra (xs : List α) (obs : α → β) (b : β) (r : β → Option α)
    (hx : xs.Nodup) :
    aciertos (fibra xs obs b) obs r ≤ 1 := by
  rw [cuenta_fibra]
  cases r b with
  | none => simp
  | some y => exact List.nodup_iff_count.mp (fibra_nodup xs obs b hx) y

private theorem cota_aplanado (xs : List α) (obs : α → β) (ks : List β)
    (r : β → Option α) (hx : xs.Nodup) :
    aciertos (aplanar xs obs ks) obs r ≤ ks.length := by
  induction ks with
  | nil => simp [aplanar, aciertos]
  | cons b bs ih =>
    change ((fibra xs obs b) ++ aplanar xs obs bs).countP (correcto obs r) ≤ bs.length + 1
    rw [List.countP_append]
    have hg := cota_fibra xs obs b r hx
    change aciertos (fibra xs obs b) obs r + aciertos (aplanar xs obs bs) obs r ≤ bs.length + 1
    omega

theorem cota_enumerada (xs : List α) (obs : α → β) (ks : List β)
    (r : β → Option α) (hx : xs.Nodup) (hk : Enumera xs obs ks) :
    aciertos xs obs r ≤ ks.length := by
  have hp := (particion_perm xs obs ks hx hk).countP_eq (correcto obs r)
  unfold aciertos at *
  rw [← hp]
  exact cota_aplanado xs obs ks r hx

theorem cota_aciertos (xs : List α) (obs : α → β) (r : β → Option α)
    (hx : xs.Nodup) :
    aciertos xs obs r ≤ (claves xs obs).length :=
  cota_enumerada xs obs _ r hx (claves_enumera xs obs)

/-- Devuelve la primera fila compatible. Si hay varias, puede equivocarse. -/
def primero (xs : List α) (obs : α → β) (b : β) : Option α :=
  (fibra xs obs b).head?

private theorem primero_fibra (xs : List α) (obs : α → β) (b : β)
    (hx : xs.Nodup) (hn : fibra xs obs b ≠ []) :
    aciertos (fibra xs obs b) obs (primero xs obs) = 1 := by
  rw [cuenta_fibra]
  have hnodup := fibra_nodup xs obs b hx
  unfold primero
  cases hf : fibra xs obs b with
  | nil => exact False.elim (hn hf)
  | cons y ys =>
    simp only [List.head?_cons]
    have hnodup' : (y :: ys).Nodup := hf ▸ hnodup
    rw [hnodup'.count]
    simp

private theorem primero_aplanado (xs : List α) (obs : α → β) (ks : List β)
    (hx : xs.Nodup) (hn : ∀ b ∈ ks, fibra xs obs b ≠ []) :
    aciertos (aplanar xs obs ks) obs (primero xs obs) = ks.length := by
  induction ks with
  | nil => simp [aplanar, aciertos]
  | cons b bs ih =>
    change ((fibra xs obs b) ++ aplanar xs obs bs).countP (correcto obs (primero xs obs)) =
      bs.length + 1
    rw [List.countP_append]
    have h := primero_fibra xs obs b hx (hn b (by simp))
    have ht := ih (fun c hc => hn c (by simp [hc]))
    change aciertos (fibra xs obs b) obs (primero xs obs) +
      aciertos (aplanar xs obs bs) obs (primero xs obs) = bs.length + 1
    rw [h, ht]
    omega

theorem primero_alcanza_cota (xs : List α) (obs : α → β) (ks : List β)
    (hx : xs.Nodup) (hk : Enumera xs obs ks) :
    aciertos xs obs (primero xs obs) = ks.length := by
  have hp := (particion_perm xs obs ks hx hk).countP_eq (correcto obs (primero xs obs))
  unfold aciertos
  rw [← hp]
  apply primero_aplanado xs obs ks hx
  intro b hb he
  obtain ⟨x, hx, ho⟩ := (hk.2 b).mp hb
  have hm := (mem_fibra xs obs b x).mpr ⟨hx, ho⟩
  simp [he] at hm

omit [DecidableEq α] in
theorem primero_no_abstiene (xs : List α) (obs : α → β) :
    abstenciones xs obs (primero xs obs) = 0 := by
  apply List.countP_eq_zero.mpr
  intro x hx
  have hm := (mem_fibra xs obs (obs x) x).mpr ⟨hx, rfl⟩
  cases hf : fibra xs obs (obs x) with
  | nil => simp [hf] at hm
  | cons y ys => simp [abstiene, primero, hf]

theorem errores_sin_abstenerse (xs : List α) (obs : α → β) (r : β → Option α)
    (hx : xs.Nodup) (ha : abstenciones xs obs r = 0) :
    xs.length - (claves xs obs).length ≤ errores xs obs r := by
  have hc := cota_aciertos xs obs r hx
  have ht := cuenta_total xs obs r
  omega

theorem primero_errores_exactos (xs : List α) (obs : α → β)
    (hx : xs.Nodup) :
    errores xs obs (primero xs obs) = xs.length - (claves xs obs).length := by
  have hc := primero_alcanza_cota xs obs _ hx (claves_enumera xs obs)
  have ha := primero_no_abstiene xs obs
  have ht := cuenta_total xs obs (primero xs obs)
  omega

omit [DecidableEq α] [DecidableEq β] in
theorem colision_abstiene (xs : List α) (obs : α → β) (r : β → Option α)
    (h : SinErrores xs obs r) {x y : α}
    (hx : x ∈ xs) (hy : y ∈ xs) (hne : x ≠ y) (ho : obs x = obs y) :
    r (obs x) = none := by
  rcases h x hx with hn | ha
  · exact hn
  · rcases h y hy with hn | hb
    · rw [← ho, ha] at hn
      contradiction
    · rw [← ho, ha] at hb
      exact False.elim (hne (Option.some.inj hb))

omit [DecidableEq α] in
theorem ambiguedad_abstiene (xs : List α) (obs : α → β) (r : β → Option α)
    (hx : xs.Nodup) (h : SinErrores xs obs r) (b : β)
    (ha : 1 < (fibra xs obs b).length) : r b = none := by
  have hn := fibra_nodup xs obs b hx
  cases hf : fibra xs obs b with
  | nil => simp [hf] at ha
  | cons x tail =>
    cases tail with
    | nil => simp [hf] at ha
    | cons y ys =>
      have hnodup : (x :: y :: ys).Nodup := hf ▸ hn
      have hne : x ≠ y := fun eq => (List.nodup_cons.mp hnodup).1 (by simp [eq])
      have hxm := (mem_fibra xs obs b x).mp (by rw [hf]; simp)
      have hym := (mem_fibra xs obs b y).mp (by rw [hf]; simp)
      have hab := colision_abstiene xs obs r h hxm.1 hym.1 hne (hxm.2.trans hym.2.symm)
      simpa only [hxm.2] using hab

/-- Devuelve la fila si es la única compatible con la observación. -/
def seguro (xs : List α) (obs : α → β) (b : β) : Option α :=
  match fibra xs obs b with
  | [x] => some x
  | _ => none

def ambigua (xs : List α) (obs : α → β) (x : α) : Bool :=
  decide (1 < (fibra xs obs (obs x)).length)

def abstencionesObligatorias (xs : List α) (obs : α → β) : Nat :=
  xs.countP (ambigua xs obs)

omit [DecidableEq α] in
theorem cota_abstenciones_sin_errores (xs : List α) (obs : α → β) (r : β → Option α)
    (hx : xs.Nodup) (h : SinErrores xs obs r) :
    abstencionesObligatorias xs obs ≤ abstenciones xs obs r := by
  apply List.countP_mono_left
  intro x _ ha
  have hn : 1 < (fibra xs obs (obs x)).length := by simpa [ambigua] using ha
  simp [abstiene, ambiguedad_abstiene xs obs r hx h (obs x) hn]

omit [DecidableEq α] in
theorem seguro_sin_errores (xs : List α) (obs : α → β) :
    SinErrores xs obs (seguro xs obs) := by
  intro x hx
  have hm := (mem_fibra xs obs (obs x) x).mpr ⟨hx, rfl⟩
  cases hf : fibra xs obs (obs x) with
  | nil => simp [hf] at hm
  | cons a tail =>
    cases tail with
    | nil =>
      have he : x = a := by simpa [hf] using hm
      subst a
      simp [seguro, hf]
    | cons b bs => simp [seguro, hf]

omit [DecidableEq α] in
theorem seguro_abstiene_iff (xs : List α) (obs : α → β) (x : α) (hx : x ∈ xs) :
    seguro xs obs (obs x) = none ↔ 1 < (fibra xs obs (obs x)).length := by
  have hm := (mem_fibra xs obs (obs x) x).mpr ⟨hx, rfl⟩
  cases hf : fibra xs obs (obs x) with
  | nil => simp [hf] at hm
  | cons a tail =>
    cases tail <;> simp [seguro, hf]

omit [DecidableEq α] in
theorem seguro_alcanza_cota (xs : List α) (obs : α → β) :
    abstenciones xs obs (seguro xs obs) = abstencionesObligatorias xs obs := by
  apply List.countP_congr
  intro x hx
  simp [abstiene, ambigua, seguro_abstiene_iff xs obs x hx]

theorem seguro_maximo_sin_errores (xs : List α) (obs : α → β) (r : β → Option α)
    (hx : xs.Nodup) (h : SinErrores xs obs r) :
    aciertos xs obs r ≤ aciertos xs obs (seguro xs obs) := by
  have hz := (cero_errores_iff xs obs r).mpr h
  have hseg := (cero_errores_iff xs obs (seguro xs obs)).mpr (seguro_sin_errores xs obs)
  have ha := cota_abstenciones_sin_errores xs obs r hx h
  have hopt := seguro_alcanza_cota xs obs
  have ht := cuenta_total xs obs r
  have htseg := cuenta_total xs obs (seguro xs obs)
  omega

omit [DecidableEq α] in
/-- Si las coordenadas distinguen cada fila, se la recupera sin error. -/
theorem recuperacion_inyectiva (xs : List α) (obs : α → β) (hx : xs.Nodup)
    (hi : ∀ x ∈ xs, ∀ y ∈ xs, obs x = obs y → x = y) :
    ∀ x ∈ xs, seguro xs obs (obs x) = some x := by
  intro x hm
  have hn := fibra_nodup xs obs (obs x) hx
  have hmem := (mem_fibra xs obs (obs x) x).mpr ⟨hm, rfl⟩
  cases hf : fibra xs obs (obs x) with
  | nil => simp [hf] at hmem
  | cons a tail =>
    cases tail with
    | nil =>
      have he : x = a := by simpa [hf] using hmem
      subst a
      simp [seguro, hf]
    | cons b bs =>
      have hnodup : (a :: b :: bs).Nodup := hf ▸ hn
      have hm1 := (mem_fibra xs obs (obs x) a).mp (by rw [hf]; simp)
      have hm2 := (mem_fibra xs obs (obs x) b).mp (by rw [hf]; simp)
      have he := hi a hm1.1 b hm2.1 (hm1.2.trans hm2.2.symm)
      exact False.elim ((List.nodup_cons.mp hnodup).1 (by simp [he]))

omit [DecidableEq α] in
theorem recuperar_coordenadas [DecidableEq γ] (xs : List α) (f : α → β) (g : α → γ)
    (hx : xs.Nodup)
    (hi : ∀ x ∈ xs, ∀ y ∈ xs, f x = f y → g x = g y → x = y) :
    ∀ x ∈ xs, seguro xs (fun z => (f z, g z)) (f x, g x) = some x := by
  apply recuperacion_inyectiva xs _ hx
  intro x hxm y hym he
  exact hi x hxm y hym (congrArg Prod.fst he) (congrArg Prod.snd he)

#print axioms mem_unicos
#print axioms unicos_nodup
#print axioms claves_enumera
#print axioms aplanar_grupos
#print axioms mem_fibra
#print axioms fibras_disjuntas
#print axioms fibra_nodup
#print axioms mem_aplanar
#print axioms aplanar_nodup
#print axioms particion_perm
#print axioms cero_errores_iff
#print axioms cuenta_total
#print axioms cota_fibra
#print axioms cota_enumerada
#print axioms cota_aciertos
#print axioms primero_alcanza_cota
#print axioms primero_no_abstiene
#print axioms errores_sin_abstenerse
#print axioms primero_errores_exactos
#print axioms colision_abstiene
#print axioms ambiguedad_abstiene
#print axioms cota_abstenciones_sin_errores
#print axioms seguro_sin_errores
#print axioms seguro_abstiene_iff
#print axioms seguro_alcanza_cota
#print axioms seguro_maximo_sin_errores
#print axioms recuperacion_inyectiva
#print axioms recuperar_coordenadas

end LexLean.Procedencia
