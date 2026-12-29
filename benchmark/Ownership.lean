import Std

/- One iterator, one item at a time, no concurrent activity.
   The loop drops each unsuccessful unwrap before advancing.
   The reference count consists of external owners, the current item
   and, except on the final move, an owner held by the iterator. -/
namespace Ownership

inductive Policy where
  | cloneEach | moveLast

def held : Policy → Nat → Nat
  | .cloneEach, _ => 1
  | .moveLast, 0 => 0
  | .moveLast, _ + 1 => 1

def successes (p : Policy) (external : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 =>
    (if external + 1 + held p n = 1 then 1 else 0) + successes p external n

theorem clone_zero (external n : Nat) : successes .cloneEach external n = 0 := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [successes, ih]
    simp [held]

theorem move_count (external n : Nat) :
    successes .moveLast external n = if n > 0 ∧ external = 0 then 1 else 0 := by
  induction n with
  | zero => simp [successes]
  | succ n ih =>
    rw [successes, ih]
    cases n with
    | zero => simp [held]
    | succ k => simp [held]

theorem exact_difference (external n : Nat) :
    successes .cloneEach external n ≠ successes .moveLast external n ↔
      n > 0 ∧ external = 0 := by
  rw [clone_zero, move_count]
  split <;> simp_all

end Ownership
