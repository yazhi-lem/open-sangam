# Language choices — C, Rust, Blood (optional)

Status: current · Verified: 2027-01-02 against `main`
Scope: how new code picks a language in this repo. Existing product languages stay unless there is a measured reason to move.

## Preference order for new code

1. **Stay in the repo's product stack first** (Python, TypeScript, C#, Kotlin). Do not rewrite for taste.
2. **Rust first** for new performance-critical or memory-safety-sensitive code: parsers, tokenizers, crawlers, search, graph/pipeline hot loops, native CLIs and services.
3. **C only where Rust cannot reach**: platform shims, Android NDK/JNI or Unity native ABI glue, tiny FFI-boundary hot paths. Keep C small, warning-clean, and tested under ASan/UBSan where available.
4. **Blood is optional** for deterministic media/film, design-engineering prototypes and agent-native UI/tools through `anomalyco/blood` apps (bloodshot, rune, bleed, blood-web). Pin the toolchain and keep it out of production paths until proven.
5. **No new language without owner review.** One owner and one documented build path per language; never maintain two implementations of the same rule.

## Repo note

Keep React/Python for the product; Rust first for corpus, graph and vector hot paths and CLIs; C only for a measured FFI/platform need; Blood optional for reader motion and explainers.
