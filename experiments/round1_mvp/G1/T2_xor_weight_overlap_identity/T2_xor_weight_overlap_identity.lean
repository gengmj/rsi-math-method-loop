import MethodLoop.Track2Coding

theorem T2_xor_weight_overlap_identity (u v : List Bool) (hlen : u.length = v.length) :
    MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec u v) +
      2 * MethodLoop.Track2Coding.commonOnes u v =
    MethodLoop.Track2Coding.hammingWeight u + MethodLoop.Track2Coding.hammingWeight v := by
  have hidentity : ∀ (xs ys : List Bool), xs.length = ys.length →
      MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec xs ys) +
        2 * MethodLoop.Track2Coding.commonOnes xs ys =
      MethodLoop.Track2Coding.hammingWeight xs + MethodLoop.Track2Coding.hammingWeight ys := by
    intro xs
    induction xs with
    | nil =>
        intro ys h
        cases ys with
        | nil => simp [MethodLoop.Track2Coding.xorVec,
            MethodLoop.Track2Coding.hammingWeight, MethodLoop.Track2Coding.commonOnes]
        | cons b bs => simp at h
    | cons a as ih =>
        intro ys h
        cases ys with
        | nil => simp at h
        | cons b bs =>
            have htail : as.length = bs.length := by simpa using h
            have hrec := ih bs htail
            cases a <;> cases b <;>
              simp [MethodLoop.Track2Coding.xorVec,
                MethodLoop.Track2Coding.hammingWeight,
                MethodLoop.Track2Coding.commonOnes] at hrec ⊢ <;> omega
  exact hidentity u v hlen
