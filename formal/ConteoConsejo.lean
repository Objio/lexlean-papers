import CosteConsejo

namespace ConsejoP4.Conteo
set_option autoImplicit false

inductive Voto where
  | si | no | ausente
  deriving DecidableEq, Repr

def palabras : Nat → List (List Voto)
  | 0 => [[]]
  | k+1 =>
    ((palabras k).map (List.cons Voto.si)) ++
    (((palabras k).map (List.cons Voto.no)) ++
     ((palabras k).map (List.cons Voto.ausente)))

def cantidad (v : Voto) : List Voto → Nat
  | [] => 0
  | w::l => cantidad v l + (if w = v then 1 else 0)

def coincide (a n e : Nat) (l : List Voto) : Bool :=
  decide (cantidad .si l = a ∧ cantidad .no l = n ∧ cantidad .ausente l = e)

def contar : Nat → Nat → Nat → Nat → Nat
  | 0, 0, 0, 0 => 1
  | 0, _, _, _ => 0
  | k+1, a, n, e =>
    (match a with | 0 => 0 | a'+1 => contar k a' n e) +
    (match n with | 0 => 0 | n'+1 => contar k a n' e) +
    (match e with | 0 => 0 | e'+1 => contar k a n e')

@[simp] theorem coincide_si_cero (n e : Nat) (l : List Voto) :
    coincide 0 n e (.si::l) = false := by
  simp [coincide, cantidad]

@[simp] theorem coincide_si_succ (a n e : Nat) (l : List Voto) :
    coincide (a+1) n e (.si::l) = coincide a n e l := by
  simp [coincide, cantidad]

@[simp] theorem coincide_no_cero (a e : Nat) (l : List Voto) :
    coincide a 0 e (.no::l) = false := by
  simp [coincide, cantidad]

@[simp] theorem coincide_no_succ (a n e : Nat) (l : List Voto) :
    coincide a (n+1) e (.no::l) = coincide a n e l := by
  simp [coincide, cantidad]

@[simp] theorem coincide_ausente_cero (a n : Nat) (l : List Voto) :
    coincide a n 0 (.ausente::l) = false := by
  simp [coincide, cantidad]

@[simp] theorem coincide_ausente_succ (a n e : Nat) (l : List Voto) :
    coincide a n (e+1) (.ausente::l) = coincide a n e l := by
  simp [coincide, cantidad]

theorem contar_eq_countP (k a n e : Nat) :
    (palabras k).countP (coincide a n e) = contar k a n e := by
  induction k generalizing a n e with
  | zero =>
    cases a <;> cases n <;> cases e <;> simp [palabras, contar, coincide, cantidad]
  | succ k ih =>
    cases a <;> cases n <;> cases e <;>
      simp [palabras, contar, Function.comp_def, ih, Nat.add_assoc]

theorem longitud_palabras (k : Nat) :
    (palabras k).length = 3^k := by
  induction k with
  | zero => simp [palabras]
  | succ k ih => simp [palabras, ih, Nat.pow_succ] <;> omega

theorem mem_palabras (k : Nat) (l : List Voto) :
    l ∈ palabras k ↔ l.length = k := by
  induction k generalizing l with
  | zero => simp [palabras]
  | succ k ih =>
    cases l with
    | nil => simp [palabras]
    | cons v l => cases v <;> simp [palabras, ih]

private theorem nodup_prefijo (v : Voto) (ls : List (List Voto)) (h : ls.Nodup) :
    (ls.map (List.cons v)).Nodup := by
  induction ls with
  | nil => simp
  | cons l ls ih =>
    have hd := List.nodup_cons.mp h
    rw [List.map_cons, List.nodup_cons]
    constructor
    · intro hm
      obtain ⟨l', hl', he⟩ := List.mem_map.mp hm
      have eq : l' = l := (List.cons.inj he).2
      exact hd.1 (eq ▸ hl')
    · exact ih hd.2

private theorem prefijos_distintos {v w : Voto} (h : v ≠ w)
    (l k : List (List Voto)) :
    ∀ x ∈ l.map (List.cons v), ∀ y ∈ k.map (List.cons w), x ≠ y := by
  intro x hx y hy he
  obtain ⟨x', _, rfl⟩ := List.mem_map.mp hx
  obtain ⟨y', _, rfl⟩ := List.mem_map.mp hy
  exact h (List.cons.inj he).1

theorem palabras_sin_duplicados (k : Nat) :
    (palabras k).Nodup := by
  induction k with
  | zero => simp [palabras]
  | succ k ih =>
    unfold palabras
    refine List.nodup_append.mpr ⟨nodup_prefijo .si _ ih, ?_, ?_⟩
    · exact List.nodup_append.mpr
        ⟨nodup_prefijo .no _ ih, nodup_prefijo .ausente _ ih,
          prefijos_distintos (by decide) _ _⟩
    · intro x hx y hy
      rcases List.mem_append.mp hy with hy | hy
      · exact prefijos_distintos (by decide) _ _ x hx y hy
      · exact prefijos_distintos (by decide) _ _ x hx y hy

theorem sum_cantidades (l : List Voto) :
    cantidad .si l + cantidad .no l + cantidad .ausente l = l.length := by
  induction l with
  | nil => rfl
  | cons v l ih => cases v <;> simp [cantidad] <;> omega

def observada (c : Convocatoria) (pres : Bool) (o : Coste.Observacion)
    (l : List Voto) : Bool :=
  decide (Coste.observacion c pres (cantidad .si l) (cantidad .no l) = o)

theorem peso_observacion (c : Convocatoria) (pres : Bool) (a n e : Nat)
    (h : a+n+e=7) :
    (palabras 7).countP (observada c pres (Coste.observacion c pres a n)) =
      contar 7 a n e := by
  rw [← contar_eq_countP]
  apply List.countP_congr
  intro l hl
  have hlen := (mem_palabras 7 l).mp hl
  have hsum := sum_cantidades l
  rw [hlen] at hsum
  cases pres <;>
    simp [observada, coincide, Coste.observacion, presentes, favorables] <;> omega

theorem peso_grupo1_si :
    (palabras 7).countP (observada .primera true Coste.grupo1) = 35 := by
  change (palabras 7).countP (observada .primera true
    (Coste.observacion .primera true 3 4)) = 35
  rw [peso_observacion .primera true 3 4 0 (by decide)]
  decide

theorem peso_grupo1_no :
    (palabras 7).countP (observada .primera false Coste.grupo1) = 35 := by
  change (palabras 7).countP (observada .primera false
    (Coste.observacion .primera false 4 3)) = 35
  rw [peso_observacion .primera false 4 3 0 (by decide)]
  decide

theorem peso_grupo2_si :
    (palabras 7).countP (observada .segunda true Coste.grupo2) = 35 := by
  change (palabras 7).countP (observada .segunda true
    (Coste.observacion .segunda true 3 4)) = 35
  rw [peso_observacion .segunda true 3 4 0 (by decide)]
  decide

theorem peso_grupo2_no :
    (palabras 7).countP (observada .segunda false Coste.grupo2) = 35 := by
  change (palabras 7).countP (observada .segunda false
    (Coste.observacion .segunda false 4 3)) = 35
  rw [peso_observacion .segunda false 4 3 0 (by decide)]
  decide

theorem peso_grupo3_si :
    (palabras 7).countP (observada .segunda true Coste.grupo3) = 210 := by
  change (palabras 7).countP (observada .segunda true
    (Coste.observacion .segunda true 2 3)) = 210
  rw [peso_observacion .segunda true 2 3 2 (by decide)]
  decide

theorem peso_grupo3_no :
    (palabras 7).countP (observada .segunda false Coste.grupo3) = 210 := by
  change (palabras 7).countP (observada .segunda false
    (Coste.observacion .segunda false 3 2)) = 210
  rw [peso_observacion .segunda false 3 2 2 (by decide)]
  decide

theorem total_nominal : 2 * 2 * (palabras 7).length = 8748 := by
  rw [longitud_palabras]

#print axioms contar_eq_countP
#print axioms longitud_palabras
#print axioms mem_palabras
#print axioms palabras_sin_duplicados
#print axioms sum_cantidades
#print axioms peso_observacion
#print axioms peso_grupo1_si
#print axioms peso_grupo1_no
#print axioms peso_grupo2_si
#print axioms peso_grupo2_no
#print axioms peso_grupo3_si
#print axioms peso_grupo3_no
#print axioms total_nominal

end ConsejoP4.Conteo
