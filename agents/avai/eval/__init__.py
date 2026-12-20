"""AVAI evaluation v1 — the locked prompt-tuning experiment.

The reviewed layout for this experiment, exactly as asked on #222:

    agents/avai/prompts/prompts_v1.json     the locked 30-prompt dataset
    agents/avai/eval/docs/EVALUATION_V1.md  the protocol
    agents/avai/eval/rubric/rubric_v1.json  the scoring rubric
    agents/avai/eval/avai_eval_v1.py        the baseline capture runner
    agents/avai/eval/reports/               generated baselines (git-ignored)

The runner's path constants are computed from ``__file__`` in
``avai_eval_v1`` itself, so this module only declares the package and does not
duplicate them.

``avai/evals/`` (plural) still holds the production evaluation scripts
(``fast_eval.py``, ``eval_pulavar_citations.py``, the gold set, ``TAXONOMY.md``).
Consolidating the two directories is a separate refactor with its own review;
this package is the experiment package the #222 review asked for.
"""

__all__ = ["avai_eval_v1"]
