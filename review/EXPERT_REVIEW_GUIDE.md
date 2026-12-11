# Expert review of the CapPath atlas

**For:** a domain expert in signal processing, numerical linear algebra or optimisation (faculty or senior
practitioner). **Time:** about 2–4 hours for all 326 rows, or less if you review only your area.

CapPath recommends library functions by reasoning over a small knowledge base of claims such as "Welch's method
guarantees a low-variance spectrum" or "Cholesky is equivalent to LU when the matrix is symmetric positive
definite". The research student wrote every claim, with help from an AI assistant. **None has been
checked by an expert.** The project's results only count once these claims are reviewed, so your verdicts are
the foundation of the work.

## What to do

1. Open `atlas_claims.csv` (Excel, LibreOffice or Google Sheets all work). Save it under a new name,
   e.g. `atlas_claims_<yourname>.csv`.
2. For each row, read `statement`, check it against `evidence` (a documentation link, where there is one) and
   your own knowledge, then fill in:
   - `verdict`: **accept** (correct as stated), **reject** (wrong), or **revise** (partly right, or right
     only under conditions it doesn't state).
   - `notes`: required for reject and revise. Say what is wrong or what condition is missing. A reference is ideal.
3. Leave a row's `verdict` empty if it is outside your area. Partial reviews are useful.
4. Send the file back. The student records it with
   `cappath review import atlas_claims_<yourname>.csv --reviewer "<Your Name>"`.

## How to read the rows

| `kind` | Example `statement` | Question to ask |
|---|---|---|
| relation | `alg.welch REALIZES c.psd_estimation \| fidelity=exact` | Does this algorithm accomplish this task? `exact` = it computes exactly what the task asks; `approximate` = an estimate; `task_level` = it solves the task, with extra steps |
| relation | `alg.lu EQUIVALENT_UNDER alg.cholesky \| equivalence=mathematical \| only if matrix_spd \| preserves: solution x \| does NOT preserve: cost …` | Are the two equivalent under exactly these conditions? Are conditions missing? Is anything not preserved (precision, cost)? |
| relation | `alg.welch IMPLEMENTED_BY scipy.signal.welch` | Does this function implement this algorithm? |
| algorithm claim / api claim | `X requires P`, `X guarantees P`, `X violates P`, `X does not provide P` | Is P a true precondition / a guarantee / something X breaks / something X simply doesn't provide? "Violates" and "does not provide" differ: a zero-phase filter *violates* causality, while an FFT simply *does not provide* windowing |

Property descriptions are given in brackets in each statement.

**About 132 rows have no evidence link.** These are mostly algorithm-level claims and "algorithm realizes concept"
relations, which have no single API documentation page. They depend most on your judgement. If you know a
standard reference (textbook section or paper), add it to `notes`.

## Rows to start with

- Every `EQUIVALENT_UNDER`, `ALTERNATIVE_TO` and `APPROXIMATES` relation: the conditional-equivalence claims are the
  project's main research contribution.
- Every `violates` / `breaks` claim: these drive the "condition violation" metric.
- The single principled conflict: causal + zero phase ("a causal LTI filter has exactly zero phase only if it is a
  pure gain").

## How your verdicts are used

- All reviewers accept → `expert_reviewed`.
- All reject → `rejected`, and the claim is no longer used for reasoning.
- Any revise → `needs_revision` (still used, but flagged).
- Reviewers disagree → `disputed`. The disagreement is shown, not averaged away.

With two or three reviewers, the paper reports how often reviewers agree and what share of claims was accepted.
Thank you.
