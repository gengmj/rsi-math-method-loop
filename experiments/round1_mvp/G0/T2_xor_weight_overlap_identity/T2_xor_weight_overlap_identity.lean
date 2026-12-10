import MethodLoop.Track2Coding

theorem T2_xor_weight_overlap_identity (u v : List Bool) (hlen : u.length = v.length) :
    MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec u v) +
      2 * MethodLoop.Track2Coding.commonOnes u v =
    MethodLoop.Track2Coding.hammingWeight u + MethodLoop.Track2Coding.hammingWeight v := by
  have hmain : ∀ (u v : List Bool), u.length = v.length →
      MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec u v) +
        2 * MethodLoop.Track2Coding.commonOnes u v =
      MethodLoop.Track2Coding.hammingWeight u + MethodLoop.Track2Coding.hammingWeight v := by
    intro u
    induction u with
    | nil =>
        intro v hlen
        cases v with
        | nil => simp [MethodLoop.Track2Coding.xorVec, MethodLoop.Track2Coding.hammingWeight,
            MethodLoop.Track2Coding.commonOnes]
        | cons b bs => simp at hlen
    | cons a as ih =>
        intro v hlen
        cases v with
        | nil => simp at hlen
        | cons b bs =>
            have htail : as.length = bs.length := by simpa using hlen
            have hrec := ih bs htail
            cases a <;> cases b <;>
              simp [MethodLoop.Track2Coding.xorVec, MethodLoop.Track2Coding.hammingWeight,
                MethodLoop.Track2Coding.commonOnes] at hrec ⊢ <;> omega
  exact hmain u v hlen
