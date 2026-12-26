# Avai APK — release notes

Status: frozen · Version: 1 (2026-12-17) · Owner: Tyson-444 · Scope: the template and rules for the note that ships with each APK.
Verified: 2026-12-17 against `.github/workflows/android-apk.yml` (artifact names, upload paths, the size step).
Not published: no release exists yet, so the template has not been filled for real once.

Every APK handed to a tester or attached to a tag gets one of these. It is
written from the tag, not from memory, and it states what the build does **not**
do as plainly as what it does. A release note that only lists features is
marketing; this one is the record a tester and a support rota rely on.

## Write one

```bash
# 1. what changed, from the tag — not from memory
git log --oneline <previous-tag>..<tag> -- mobile frontend docs/avai | cat
#    There is no release tag yet (`git tag` and `git ls-remote --tags origin`),
#    so the first note ranges from the first commit:
#    git log --oneline $(git rev-list --max-parents=0 HEAD)..HEAD -- mobile frontend docs/avai | cat
sha256sum app-release.apk          # or: Get-FileHash app-release.apk
#    The APK, not the .aab: the release upload carries both, and only the APK is
#    what a tester sideloads and a Play track installs from a bundle.

# 2. copy the template out of the repo and fill THAT copy
cp mobile/RELEASE_NOTES.md ../avai-v0.1.<run>.md    # edit the copy

# 3. publish the filled copy — never this file: it is a template, and its
#    fenced example would ship as the release body
gh release create avai-v0.1.<run> app-release.apk --notes-file ../avai-v0.1.<run>.md
```

Keep the filled note in the release, not in a chat. This file stays the
contract; a release note that quotes the template is a release note nobody
wrote.

## What every note must answer

| Question | Why it cannot be omitted |
|---|---|
| Which commit, which tag, which `versionCode` | A tester's "it crashes" is unactionable without it |
| The `sha256` of `app-release.apk` | Proves the installed APK is the published one. Name the file: the release upload also carries `app-release.aab`, which nothing sideloads, so an unqualified hash lets a tester compare against the wrong one |
| The size of `app-release.apk`, measured | `.github/workflows/android-apk.yml` measures the signed release APK and fails the job before upload if it is over `RELEASE_LIMITS` (`mobile/scripts/apkBudget.mjs`), so the note quotes the enforced number rather than an unbudgeted one |
| Is அவை **on** in this build (sign-off state)? | An unsigned build shows a switched-off notice; that is not a bug report |
| Where answers come from | If the API is hosted and its provider is external, say so; the app ships no key, but the reader is entitled to know |
| Do saved records survive a restart? | Today they may not (`/avai/capabilities` reports non-durable until #216 lands). A tester who saves a record and loses it will report a bug you already know about |
| Is this a debug build or a signed release? | Debug cannot go on Play and cannot update a release install |
| Who to tell, and how | One named support owner per release |

## Template

```markdown
# அவை (Avai) — avai-v0.1.<run>

- **Date:** <YYYY-MM-DD IST>
- **Commit:** <sha>  ·  **versionCode:** <run>  ·  **versionName:** 0.1.<run>
- **APK:** <link>  ·  **sha256 of the APK:** <hash>  ·  **APK size:** <MB>
- **Build type:** debug / signed release
- **Tamil sign-off:** signed (reviewer, date) / **unsigned — அவை is switched off in this build**

## What is in it

<Three to six lines, each a user-visible change, taken from the tag's log.
Not a file list.>

## What it does not do

<Every limitation that a tester could otherwise report as a bug. At minimum:
offline behaviour, records durability, the answer provider, any feature that is
present but gated off.>

## Install

<Steps for this channel: sideload over unknown sources, or Play internal track.
Say explicitly whether this build can update a previous install.>

## Support

<Name, channel, response window.>
```

## Rules

- A note is published only after
  [`DEVICE_CHECKLIST.md`](DEVICE_CHECKLIST.md) has been run on a real device.
  A release note without a completed checklist is a claim, not a release.
- Quote the size the workflow enforced, not a number you hoped for. The
  signed release APK is measured and checked against `RELEASE_LIMITS`
  (`mobile/scripts/apkBudget.mjs`) before the artifact is uploaded, and the
  check writes its table to the run summary — copy the `downloadBytes` row from
  there. Those release limits are currently the debug limits used as an upper
  bound because no signed release build had been recorded when they were set;
  if this build is the first real one, record it as
  `RELEASE_REFERENCE_MEASUREMENT` and tighten the limits in a commit that says
  why. Do not describe the limit as measured from this build until it is.
- Never publish an APK whose Tamil copy is unsigned as if it were signed. The
  sign-off lives in `docs/avai/TAMIL_REVIEW.md`; the build already follows it.
