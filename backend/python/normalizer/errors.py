"""errors.py — the refusal types the corpus writers raise.

A leaf module on purpose: `corpus_write` imports `normalize_all` (for
`merge_generated_fields`), so `normalize_all` cannot import the base class back
from `corpus_write` without a circular import. Both sides import it from here
instead, which keeps the dependency one-way and independent of module import
order.

Every subclass means the same thing to an operator: **this unit of work was
refused and nothing was written for it**. "Unit" is per poem or per work, not
per batch — under `--poem all`, an earlier poem that normalized successfully is
already on disk when a later one refuses (see docs/data/pipeline-scripts.md).
"""

from __future__ import annotations


class CorpusWriteError(RuntimeError):
    """The run would lose or corrupt stored data, so nothing was written for it.

    Raised before any file is replaced, so the affected poem or work is
    untouched. A multi-poem run is **not** transactional across poems: the
    refusal stops the loop, and anything normalized before it stays written.
    """
