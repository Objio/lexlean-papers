import Procedencia

namespace CensoCanonico

open LexLean.Procedencia

def bloque (clase tamaño : Nat) : List (Nat × Nat) :=
  (List.range tamaño).map (fun posicion => (clase, posicion))

def filasDesde (clase : Nat) : List Nat → List (Nat × Nat)
  | [] => []
  | n :: ns => bloque clase n ++ filasDesde (clase + 1) ns

def censo (multiplicidades : List Nat) : List (Nat × Nat) := filasDesde 0 multiplicidades

def clases (multiplicidades : List Nat) : List Nat := List.range multiplicidades.length

def totalFilas (multiplicidades : List Nat) : Nat := multiplicidades.sum

def filasAmbiguasEsperadas (multiplicidades : List Nat) : Nat :=
  multiplicidades.foldr (fun n acumula => (if 1 < n then n else 0) + acumula) 0

theorem bloque_length (clase tamaño : Nat) : (bloque clase tamaño).length = tamaño := by
  simp [bloque]

theorem nodup_map_injective {α β : Type} (f : α → β) (hf : Function.Injective f)
    (xs : List α) (hn : xs.Nodup) : (xs.map f).Nodup := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
      have htail := List.nodup_cons.mp hn
      have hnot : f x ∉ xs.map f := by
        intro hm
        rcases List.mem_map.mp hm with ⟨y, hy, hxy⟩
        have hEq : x = y := hf hxy.symm
        subst y
        exact htail.1 hy
      exact List.nodup_cons.mpr ⟨hnot, ih htail.2⟩

theorem filasDesde_fst_ge (clase : Nat) (multiplicidades : List Nat)
    {fila : Nat × Nat} (h : fila ∈ filasDesde clase multiplicidades) : clase ≤ fila.1 := by
  induction multiplicidades generalizing clase with
  | nil => simp [filasDesde] at h
  | cons n ns ih =>
      rw [filasDesde, List.mem_append] at h
      rcases h with hb | hr
      · rcases List.mem_map.mp hb with ⟨posicion, _, heq⟩
        have hcoord : fila.1 = clase := by rw [← heq]
        simpa [hcoord]
      · exact Nat.le_trans (Nat.le_succ clase) (ih (clase + 1) hr)

theorem filasDesde_fst_lt (clase : Nat) (multiplicidades : List Nat)
    {fila : Nat × Nat} (h : fila ∈ filasDesde clase multiplicidades) :
    fila.1 < clase + multiplicidades.length := by
  induction multiplicidades generalizing clase with
  | nil => simp [filasDesde] at h
  | cons n ns ih =>
      rw [filasDesde, List.mem_append] at h
      rcases h with hb | hr
      · rcases List.mem_map.mp hb with ⟨posicion, _, heq⟩
        have hcoord : fila.1 = clase := by rw [← heq]
        simp only [List.length_cons]
        omega
      · have ht := ih (clase + 1) hr
        change fila.1 < clase + (ns.length + 1)
        omega

theorem filasDesde_nodup (clase : Nat) (multiplicidades : List Nat) :
    (filasDesde clase multiplicidades).Nodup := by
  induction multiplicidades generalizing clase with
  | nil => simp [filasDesde]
  | cons n ns ih =>
      rw [filasDesde]
      apply List.nodup_append.mpr
      refine ⟨nodup_map_injective (fun j => (clase, j))
        (by intro a b h; exact congrArg Prod.snd h) _ List.nodup_range,
        ih (clase + 1), ?_⟩
      intro x hx y hy heq
      subst y
      have hxFirst : x.1 = clase := by
        rcases List.mem_map.mp hx with ⟨j, _, hxy⟩
        rw [← hxy]
      have hyLower := filasDesde_fst_ge (clase + 1) ns hy
      omega

theorem filasDesde_length (clase : Nat) (multiplicidades : List Nat) :
    (filasDesde clase multiplicidades).length = multiplicidades.sum := by
  induction multiplicidades generalizing clase with
  | nil => rfl
  | cons n ns ih =>
      simp [filasDesde, bloque_length, ih]


theorem clase_en_censo (clase : Nat) (multiplicidades : List Nat)
    (hpos : ∀ n ∈ multiplicidades, 0 < n) :
    ∀ k ∈ List.range multiplicidades.length,
      ∃ fila ∈ filasDesde clase multiplicidades, fila.1 = clase + k := by
  induction multiplicidades generalizing clase with
  | nil => simp
  | cons n ns ih =>
      intro k hk
      rcases Nat.eq_zero_or_pos k with hz | hkpos
      · subst k
        have hn := hpos n (by simp)
        refine ⟨(clase, 0), ?_, ?_⟩
        · rw [filasDesde, List.mem_append]
          left
          apply List.mem_map.mpr
          exact ⟨0, List.mem_range.mpr hn, rfl⟩
        · rfl
      · have hk' : k - 1 ∈ List.range ns.length := by
          rw [List.mem_range]
          have hlt := List.mem_range.mp hk
          simp only [List.length_cons] at hlt
          omega
        obtain ⟨fila, hfila, hfst⟩ := ih (clase + 1) (by
          intro m hm
          exact hpos m (by simp [hm])) (k - 1) hk'
        refine ⟨fila, ?_, ?_⟩
        · rw [filasDesde, List.mem_append]
          exact Or.inr hfila
        · omega

theorem enumera_clases (multiplicidades : List Nat)
    (hpos : ∀ n ∈ multiplicidades, 0 < n) :
    Enumera (censo multiplicidades) Prod.fst (clases multiplicidades) := by
  constructor
  · exact List.nodup_range
  · intro clave
    constructor
    · intro hk
      obtain ⟨fila, hfila, heq⟩ := clase_en_censo 0 multiplicidades hpos clave hk
      exact ⟨fila, hfila, by simpa [censo, clases] using heq⟩
    · rintro ⟨fila, hfila, heq⟩
      have hhigh := filasDesde_fst_lt 0 multiplicidades hfila
      simpa [clases, heq] using hhigh

theorem censo_nodup (multiplicidades : List Nat) : (censo multiplicidades).Nodup :=
  by simpa [censo] using filasDesde_nodup 0 multiplicidades

theorem censo_length (multiplicidades : List Nat) :
    (censo multiplicidades).length = totalFilas multiplicidades := by
  simpa [censo, totalFilas] using filasDesde_length 0 multiplicidades

def histogramaA : List Nat :=
  List.replicate 8 1 ++ List.replicate 24 2 ++ List.replicate 24 4 ++
    List.replicate 9 8 ++ List.replicate 1 16

end CensoCanonico
