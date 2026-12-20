-- Dos condiciones distintas. Los tamaños de matrícula y habilitados se igualan en el piloto.
namespace Lexlean.Quorum

def quorum (m p : Nat) : Prop := m < 2*p ∧ p ≤ m
def suficiente (p v : Nat) (estricto : Bool) : Prop :=
  if estricto then 2*p < 3*v else 2*p ≤ 3*v
def condiciones (m p v : Nat) (estricto : Bool) : Prop :=
  quorum m p ∧ v ≤ p ∧ suficiente p v estricto

def minAsistencia (m : Nat) : Nat := m/2+1
def minInclusivo (m : Nat) : Nat := (2*minAsistencia m+2)/3
def minEstricto (m : Nat) : Nat := (2*minAsistencia m)/3+1

theorem faltaQuorum (m p v : Nat) (s : Bool) (h : 2*p ≤ m) :
    ¬ condiciones m p v s := by
  intro hc
  exact (Nat.not_lt_of_ge h) hc.1.1

theorem borde (p v : Nat) :
    (suficiente p v false ∧ ¬ suficiente p v true) ↔ 3*v = 2*p := by
  simp [suficiente]
  omega

theorem estrictaMinima (p v : Nat) :
    suficiente p v true ↔ (2*p)/3+1 ≤ v := by
  simp [suficiente]
  omega

theorem limiteInclusivo (m p v : Nat) :
    condiciones m p v false → minInclusivo m ≤ v := by
  unfold condiciones quorum minInclusivo minAsistencia suficiente
  simp
  omega

theorem limiteEstricto (m p v : Nat) :
    condiciones m p v true → minEstricto m ≤ v := by
  unfold condiciones quorum minEstricto minAsistencia suficiente
  simp
  omega

theorem alcanzaInclusivo (m : Nat) (h : 0 < m) :
    condiciones m (minAsistencia m) (minInclusivo m) false := by
  unfold condiciones quorum minInclusivo minAsistencia suficiente
  simp
  omega

theorem alcanzaEstricto (m : Nat) (h : 0 < m) :
    condiciones m (minAsistencia m) (minEstricto m) true := by
  unfold condiciones quorum minEstricto minAsistencia suficiente
  simp
  omega

theorem periodoInclusivo (m : Nat) : minInclusivo (m+6) = minInclusivo m+2 := by
  unfold minInclusivo minAsistencia
  have hm : (m+6)/2 = m/2+3 := by omega
  rw [hm]
  omega

theorem periodoEstricto (m : Nat) : minEstricto (m+6) = minEstricto m+2 := by
  unfold minEstricto minAsistencia
  have hm : (m+6)/2 = m/2+3 := by omega
  rw [hm]
  omega

end Lexlean.Quorum
