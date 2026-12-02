# StudyRAG evaluation

These are historical, pre-final-refactor results from a small study corpus. The two sets contain 40 scored target questions in total, including follow-ups. The report publishes aggregate counts and scores. The underlying corpus, questions, answers, histories and result traces are private.

| Measure | Baseline | Expanded | Combined |
| --- | ---: | ---: | ---: |
| Target questions | 12 | 28 | 40 |
| Answered | 6 | 20 | 26 |
| Abstained | 6 | 8 | 14 |
| Correct answer vs. abstain decision, after retry | 12/12 | 27/28 | 39/40 |
| First-pass request success | 11/12 | 28/28 | 39/40 |
| Correct abstention on expected-abstain targets | 6/6 | 7/7 | 13/13 |
| Citation identity validity on answered targets | 6/6 | 20/20 | 26/26 |

One transient baseline API failure was recovered by manual retry. Request success includes valid abstentions. First pass refers to the saved benchmark request, which may include internal retries. Citation validity means each cited document, page and passage matched the supplied context and each answer section had a citation. It does not establish entailment.

The expanded run had full expected-document citation coverage on **3/4** cross-document targets, including the abstention in the denominator. A historical manual review found **8/8** conversational rewrites acceptable. The sole false abstention, **Q023**, retrieved both required pages in the final five results. The sufficiency stage rejected an inference that manual review considered reasonable.

## Retrieval before and after reranking

Scores are macro averages over expected-answerable targets with retrieval measurements, using six baseline and 21 expanded targets. Recall is the share of labeled relevant sources retrieved. Precision is the share of top-five slots matching labeled sources under the benchmark's matching rules. MRR is the mean reciprocal rank of the first relevant hit in the top five, with zero for no hit.

| Set | Recall@5 | Precision@5 | MRR@5 |
| --- | ---: | ---: | ---: |
| Baseline | 0.9167 → 1.0000 | 0.4667 → 0.5333 | 0.8056 → 1.0000 |
| Expanded | 0.9206 → 0.9683 | 0.2762 → 0.2952 | 0.8492 → 0.9524 |

## Answer quality and release checks

An LLM judge evaluated the **six answered baseline targets**. Mean per-answer faithfulness was **98.48%** and mean relevance was **97.22%**. These judge scores cover only that subset and carry the limitations of a small sample and model-based judgment. The expanded answers have no corresponding reported judge scores.

Historical implementation checks recorded **82 passing offline unit tests** after the security patch. The user confirmed a fresh Windows backend smoke test using empty real Chroma and SQLite stores. In a Work copy, a fresh frontend `npm ci`, lint and production build passed, with a Vite bundle-size warning reported. Fresh-install live Gemini compatibility was untested. Historical checks and benchmarks predate this documentation pass.

## Running the evaluation tools

Run these modules from the repository root with the configured Python environment. Runners and judges send requests to Gemini and can overwrite local result files. Preserve any results you intend to keep before running them.

| Module | Input or purpose |
| --- | --- |
| `python -m evaluation.evaluate_final` | Reads `final_evaluation_dataset.json` and writes `final_evaluation_results.json` |
| `python -m evaluation.evaluate_expanded` | Reads `expanded_evaluation_dataset.json` and writes `expanded_evaluation_results.json` |
| `python -m evaluation.retry_failed_evaluation` | Retries failed baseline targets and updates the baseline results |
| `python -m evaluation.evaluate_final_quality` | Reads baseline results and writes `final_quality_results.json` |

The benchmark datasets and raw results remain ignored at the repository root. Reproducing historical results requires the private fixtures and the matching indexed corpus as well as Gemini access.

## Local historical scripts

The migration preserves historical scripts, live tests and private dataset preparation under `experiments/legacy/` in the original checkout. This directory is excluded from the publication allowlist. From the root, run a historical module as `python -m experiments.legacy.<module>` after reviewing its collection names, inputs and write behavior. Install `requirements-experiments.txt` for optional Streamlit, rank-bm25 and NumPy dependencies. Launch the historical Streamlit UI with `python -m streamlit run experiments/legacy/app.py` from the root.

The `rag_final` family requires the pre-existing `cn_unit_1_v2` Chroma collection. Other historical scripts can use different collection names, hard-coded root-relative PDFs, and older models. The old relevance runner expects `faithfulness_results.json`, which may differ from the retained versioned result file. Historical scripts can open or write the root Chroma store and make Gemini calls. Their runtime compatibility is unverified.
