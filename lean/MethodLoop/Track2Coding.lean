namespace MethodLoop.Track2Coding

/-- Hamming weight of a binary codeword represented as `List Bool`. -/
def hammingWeight : List Bool → Nat
  | [] => 0
  | b :: bs => (if b then 1 else 0) + hammingWeight bs

/-- Bitwise XOR of two binary codewords (truncating at the shorter length). -/
def xorVec : List Bool → List Bool → List Bool
  | [], _ => []
  | _, [] => []
  | a :: as, b :: bs => (xor a b) :: xorVec as bs

/-- Number of coordinate positions where both binary codewords equal `true`. -/
def commonOnes : List Bool → List Bool → Nat
  | [], _ => 0
  | _, [] => 0
  | a :: as, b :: bs => (if a && b then 1 else 0) + commonOnes as bs

theorem hammingWeight_nil : hammingWeight [] = 0 := rfl

/-- Core Theorem (`M-CODE-01` source): Hamming weight of XOR satisfies the triangle inequality. -/
theorem hammingWeight_xor_le :
    ∀ (u v : List Bool), u.length = v.length →
      hammingWeight (xorVec u v) ≤ hammingWeight u + hammingWeight v
  | [], [], _ => by simp [xorVec, hammingWeight]
  | a :: as, b :: bs, hlen => by
      have htail : as.length = bs.length := by simpa using hlen
      have ih := hammingWeight_xor_le as bs htail
      cases a <;> cases b <;> simp [xorVec, hammingWeight] at ih ⊢ <;> omega

/-- Core Theorem (`M-CODE-01` source): Even-weight binary codewords are closed under XOR. -/
theorem even_weight_xor_closed :
    ∀ (u v : List Bool), u.length = v.length →
      hammingWeight u % 2 = 0 →
      hammingWeight v % 2 = 0 →
      hammingWeight (xorVec u v) % 2 = 0 := by
  intro u v hlen hu hv
  have hmod : ∀ (xs ys : List Bool), xs.length = ys.length →
      hammingWeight (xorVec xs ys) % 2 = (hammingWeight xs + hammingWeight ys) % 2 := by
    intro xs
    induction xs with
    | nil =>
        intro ys h
        cases ys with
        | nil => simp [xorVec, hammingWeight]
        | cons _ _ => simp at h
    | cons a as ih =>
        intro ys h
        cases ys with
        | nil => simp at h
        | cons b bs =>
            have htail : as.length = bs.length := by simpa using h
            have hrec := ih bs htail
            cases a <;> cases b <;> simp [xorVec, hammingWeight] at hrec ⊢ <;> omega
  rw [hmod u v hlen]
  omega

/-- Ternary Hamming weight on `List Nat` (nonzero mod 3 entries). -/
def ternaryWeight : List Nat → Nat
  | [] => 0
  | x :: xs => (if x % 3 == 0 then 0 else 1) + ternaryWeight xs

/-- Coordinate-wise addition mod 3 on ternary vectors. -/
def ternaryAdd : List Nat → List Nat → List Nat
  | [], _ => []
  | _, [] => []
  | x :: xs, y :: ys => ((x + y) % 3) :: ternaryAdd xs ys

end MethodLoop.Track2Coding
