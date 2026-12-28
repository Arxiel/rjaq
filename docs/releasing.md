# Linux release rehearsal

English | [简体中文](releasing.zh-CN.md)

Run the commands from the repository root on Linux x86-64. Review the
[local verification prerequisites](development.md#local-verification-and-benchmarks)
first. [Release CI](release-ci.md) checks a frozen branch while development
continues on the main branch. It cannot publish. Maintainers must complete
local verification before publishing manually.

## Prepare the candidate

Use a full checkout with the previous release tag, a working pinned compiler
and a dedicated Linux Homebrew prefix with its dependencies. Allow space
under `TMPDIR` for a clean Bazel build and a private copy of the prefix.
Update the program version and release notes. Check the download and build
examples in the [user guide](guide.md#direct-download) and the
[development guide](development.md#build) in both languages.
Describe a user-visible change and link a regression test, measurement or
installation check. The [release helper](../scripts/release.py) can update
the formula from the proof-checked binary.

```sh
./scripts/setup.sh
tag=v$(./bazel-bin/rjaq --version | cut -d' ' -f2)
python3 scripts/release.py formula "$tag"
```

## Verify the clean revision

Check that `tag` has the form `vX.Y.Z`. Review and commit the changes after
the dialect and documentation checks. Run the following commands on that
clean revision. To reuse a successful local verification archive from that
revision, skip the first command and pass `--verification DIR` to `dry-run`
with the path to the extracted reports. Passing the ZIP file itself fails.
Keep `verified.sha256` in both the local and extracted report directories.
The extracted copy also needs the original `licenses/` directory.

```sh
python3 scripts/release.py verify "$tag"
python3 scripts/release.py dry-run "$tag" --brew-template /path/to/linuxbrew
```

## Check the upgrade evidence

Before sealing the archive, `verify` runs the [upgrade comparison](../tests/upgrade.py)
against the previous tag. It checks the old binary against that tag's formula
before running it. Set `BEFORE` to a local copy to skip that download.
The performance comparison still uses 0.10.0.

To use the local binary, substitute the first command below for `verify`
above. The next two check the reports in the default output directory.
Run `dry-run` after the final successful verification.

```sh
python3 scripts/release.py verify "$tag" --previous-binary "$BEFORE"
python3 -m json.tool out/ci/upgrade.json
unzip -p out/ci/verification.zip upgrade.json | cmp - out/ci/upgrade.json
```

Inspect `upgrade.json` for the commit, source tree, both versions, executable
digests and ordered results. Reports through 0.17.0 keep schema 2 and 22
cases, including the documented 0.14.0 to 0.15.0 file transitions and the
first `--explain` addition where applicable. Later candidates require schema 3
and a final `discovery` row. The helper pins each side by tag. It expects
an `addition` from 0.17.0 or when new names appear, and a `pass` for
unchanged inventories. Keep the published set fixed when extending the
source list. For example, an upgrade from 43 to 44 names requires only
43 on the older side. Removing a name fails. For each supported side
the helper checks the count and SHA-256 of the sorted names
joined by LF without a trailing LF. No errors or timeouts are allowed.
The manifest covers the report. Repacking checks the same identities and
outcomes again. Archives without this report require fresh verification.
Starting a new `verify` run invalidates the prior `release.json` for that tag.

## Reproduce the build and test installation

The dry run never publishes. It rejects inconsistent metadata and runs
the [negative tests](../tests/release_checks.py). It checks the formula
against the verified binary, builds two clean source exports in separate
Bazel output directories and compares both builds with the verified binary.
Investigate any difference between `build-1` and `build-2` before claiming
reproducibility.

The helper tests direct installation, a clean Homebrew install and an
upgrade. It uses separate copies of the supplied prefix with private caches
and configuration. It seeds the original formula URLs with the staged
downloads. Pass `--previous-binary FILE` to reuse a local asset matching the
previous tag's formula. To avoid downloading this file again, pass
`--previous-binary "$BEFORE"` to `dry-run` as well as `verify`.
Both Homebrew paths run the formula tests and verify the installed executable.
The build record in `out/$tag/release.json` identifies the tested tree, Rattle
revision and checksums.

## Replay the installation checks

To rerun just the installation checks, use the same clean checkout, staged
binary and `SHA256SUMS`. Set `BEFORE` to the previous release asset. Keep
`TMPDIR` short enough for Homebrew's Unix sockets. If Homebrew reports
`Inherited sandbox permits writes to` for the private copy, set `TMPDIR` to a
short, writable scratch directory outside `/tmp` and retry with Homebrew's
sandbox enabled.

```sh
python3 scripts/release.py installed "$tag" --brew-template /path/to/linuxbrew --previous-binary "$BEFORE"
```

The command needs no compiler. It prints the stage, tag, digest and cases
for `direct`, `fresh`, `upgrade-before` and `upgrade-after`. Each stage
checks the private executable, raw NUL bytes, a structured compile error,
sequence recovery and preservation of the destination on failure.
Starting with 0.17.0 it also requires silent `--check` success.
Each stage runs `--capabilities` on the executable inside that prefix.
Releases through 0.17.0 must reject the flag with the expected usage error.
Later releases must list exactly the expected long names on every installation path.
An upgrade checks the previous and candidate tags separately, so an option
introduced by the candidate is required only after the upgrade.

A failure names the stage, case and differing result. Only a successful
`dry-run` writes the `installed` summary in `release.json`. Each stage includes
the inventory count and digest, or `null` for a verified legacy response.
An installation replay preserves the receipt on success and clears it on
failure. Installation checks leave `verification.zip` untouched.

## Publish and verify the downloads

Only proceed after local verification and the dry run both pass.
After tagging the same tree locally, run `python3 scripts/release.py check "$tag"`
on that commit. If the check passes, publish `rjaq-linux-x86_64`, its
`SHA256SUMS` file and `verification.zip` from the staged directory.
Copy the archive's SHA-256
from the `verification_sha256` field of `out/$tag/release.json` into the
release notes. Verify the published binary using the
[direct download steps](guide.md#direct-download) and check the published
archive against that checksum.
