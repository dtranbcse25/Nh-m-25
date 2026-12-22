/-!
# Hình thức hóa các bổ đề đúng đắn của DPLL (LogicLab – thành viên 3)

Ba bổ đề ứng với docs/PROOFS.md:
  * `unit_propagation_sound` : lan truyền đơn vị bảo toàn tính thỏa được (Bổ đề 1)
  * `pure_literal_sound`     : luật literal thuần nhất bảo toàn tính thỏa được (Bổ đề 2)
  * `branching_sound`        : rẽ nhánh x / ¬x (Bổ đề 3)
Chỉ dùng thư viện lõi của Lean 4; không để lại phần chứng minh dở dang.
-/
namespace LogicLab

/-- Literal: biến `var` và dấu `pos` (true = dương). -/
structure Lit where
  var : Nat
  pos : Bool
  deriving DecidableEq

def Lit.neg (l : Lit) : Lit := ⟨l.var, !l.pos⟩

/-- Literal đúng dưới phép gán σ. -/
def Lit.Eval (σ : Nat → Bool) (l : Lit) : Prop := σ l.var = l.pos

abbrev Clause := List Lit
abbrev CNF := List Clause

def Clause.Sat (σ : Nat → Bool) (c : Clause) : Prop := ∃ l ∈ c, l.Eval σ
def CNF.Sat (σ : Nat → Bool) (f : CNF) : Prop := ∀ c ∈ f, Clause.Sat σ c
def Satisfiable (f : CNF) : Prop := ∃ σ, CNF.Sat σ f

/-- F|l : bỏ mệnh đề chứa l, xóa ¬l khỏi các mệnh đề còn lại. -/
def assign (l : Lit) (f : CNF) : CNF :=
  (f.filter (fun c => decide (l ∉ c))).map (fun c => c.filter (fun x => decide (x ≠ l.neg)))

/-- σ nhưng ép biến của l nhận giá trị làm l đúng. -/
def setLit (σ : Nat → Bool) (l : Lit) : Nat → Bool :=
  fun v => if v = l.var then l.pos else σ v

/-! ### Bổ trợ -/

theorem eval_neg (σ : Nat → Bool) (l : Lit) : l.neg.Eval σ ↔ ¬ l.Eval σ := by
  unfold Lit.Eval Lit.neg
  cases h : σ l.var <;> cases hp : l.pos <;> simp

theorem eval_setLit_self (σ : Nat → Bool) (l : Lit) : l.Eval (setLit σ l) := by
  simp [Lit.Eval, setLit]

theorem eval_setLit_other (σ : Nat → Bool) (l x : Lit) (h : x.var ≠ l.var) :
    x.Eval (setLit σ l) ↔ x.Eval σ := by
  simp [Lit.Eval, setLit, h]

theorem same_var (l x : Lit) (h : x.var = l.var) : x = l ∨ x = l.neg := by
  obtain ⟨v, p⟩ := l
  obtain ⟨w, q⟩ := x
  simp only [Lit.neg] at *
  subst h
  cases p <;> cases q <;> simp

theorem mem_assign {l : Lit} {f : CNF} {c' : Clause} :
    c' ∈ assign l f ↔ ∃ c ∈ f, l ∉ c ∧ c' = c.filter (fun x => decide (x ≠ l.neg)) := by
  simp only [assign, List.mem_map, List.mem_filter, decide_eq_true_eq]
  constructor
  · rintro ⟨c, ⟨hc, hl⟩, rfl⟩; exact ⟨c, hc, hl, rfl⟩
  · rintro ⟨c, hc, hl, rfl⟩; exact ⟨c, ⟨hc, hl⟩, rfl⟩

/-! ### Hai hướng của phép gán -/

/-- Nếu σ thỏa F và l đúng dưới σ thì σ thỏa F|l. -/
theorem sat_assign_of_sat {σ : Nat → Bool} {f : CNF} {l : Lit}
    (h : CNF.Sat σ f) (hl : l.Eval σ) : CNF.Sat σ (assign l f) := by
  intro c' hc'
  obtain ⟨c, hc, _, rfl⟩ := mem_assign.mp hc'
  obtain ⟨x, hx, hxe⟩ := h c hc
  refine ⟨x, ?_, hxe⟩
  simp only [List.mem_filter, decide_eq_true_eq]
  refine ⟨hx, ?_⟩
  rintro rfl
  exact ((eval_neg σ l).mp hxe) hl

/-- Nếu σ thỏa F|l thì (σ chỉnh theo l) thỏa F và làm l đúng. -/
theorem sat_of_sat_assign {σ : Nat → Bool} {f : CNF} {l : Lit}
    (h : CNF.Sat σ (assign l f)) : CNF.Sat (setLit σ l) f ∧ l.Eval (setLit σ l) := by
  refine ⟨?_, eval_setLit_self σ l⟩
  intro c hc
  by_cases hl : l ∈ c
  · exact ⟨l, hl, eval_setLit_self σ l⟩
  · have hc' : c.filter (fun x => decide (x ≠ l.neg)) ∈ assign l f :=
      mem_assign.mpr ⟨c, hc, hl, rfl⟩
    obtain ⟨x, hx, hxe⟩ := h _ hc'
    simp only [List.mem_filter, decide_eq_true_eq] at hx
    obtain ⟨hxc, hxn⟩ := hx
    have hxv : x.var ≠ l.var := by
      intro hv
      rcases same_var l x hv with rfl | rfl
      · exact hl hxc
      · exact hxn rfl
    exact ⟨x, hxc, (eval_setLit_other σ l x hxv).mpr hxe⟩

/-! ### Ba bổ đề của DPLL -/

/-- **Bổ đề 1 (lan truyền đơn vị).** Nếu `[l] ∈ F` thì F thỏa được ⇔ F|l thỏa được. -/
theorem unit_propagation_sound {f : CNF} {l : Lit} (hu : [l] ∈ f) :
    Satisfiable f ↔ Satisfiable (assign l f) := by
  constructor
  · rintro ⟨σ, h⟩
    obtain ⟨x, hx, hxe⟩ := h [l] hu
    have : x = l := by simpa using hx
    subst this
    exact ⟨σ, sat_assign_of_sat h hxe⟩
  · rintro ⟨σ, h⟩
    exact ⟨setLit σ l, (sat_of_sat_assign h).1⟩

/-- **Bổ đề 2 (literal thuần nhất).** Nếu ¬l không xuất hiện trong F thì
F thỏa được ⇔ F|l thỏa được. -/
theorem pure_literal_sound {f : CNF} {l : Lit} (hp : ∀ c ∈ f, l.neg ∉ c) :
    Satisfiable f ↔ Satisfiable (assign l f) := by
  constructor
  · rintro ⟨σ, h⟩
    have h' : CNF.Sat (setLit σ l) f := by
      intro c hc
      obtain ⟨x, hx, hxe⟩ := h c hc
      by_cases hv : x.var = l.var
      · rcases same_var l x hv with rfl | rfl
        · exact ⟨x, hx, eval_setLit_self σ x⟩
        · exact absurd hx (hp c hc)
      · exact ⟨x, hx, (eval_setLit_other σ l x hv).mpr hxe⟩
    exact ⟨setLit σ l, sat_assign_of_sat h' (eval_setLit_self σ l)⟩
  · rintro ⟨σ, h⟩
    exact ⟨setLit σ l, (sat_of_sat_assign h).1⟩

/-- **Bổ đề 3 (rẽ nhánh).** F thỏa được ⇔ F|l thỏa được hoặc F|¬l thỏa được. -/
theorem branching_sound (f : CNF) (l : Lit) :
    Satisfiable f ↔ Satisfiable (assign l f) ∨ Satisfiable (assign l.neg f) := by
  constructor
  · rintro ⟨σ, h⟩
    by_cases hl : l.Eval σ
    · exact Or.inl ⟨σ, sat_assign_of_sat h hl⟩
    · exact Or.inr ⟨σ, sat_assign_of_sat h ((eval_neg σ l).mpr hl)⟩
  · rintro (⟨σ, h⟩ | ⟨σ, h⟩)
    · exact ⟨setLit σ l, (sat_of_sat_assign h).1⟩
    · exact ⟨setLit σ l.neg, (sat_of_sat_assign h).1⟩

end LogicLab
