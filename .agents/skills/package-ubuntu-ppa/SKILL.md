---
name: package-ubuntu-ppa
description: Backport or update an upstream release for an Ubuntu Launchpad PPA using existing Debian and Ubuntu source packages. Use when selecting a packaging baseline, adapting the Ubuntu delta, verifying an offline build and upgrade, or preparing a PPA source upload.
---

# Package an upstream release for an Ubuntu PPA

Start with the requested source package, Ubuntu codename, and target
architectures. If the request names a binary package, resolve its source
package and list the expected binary outputs from `.dsc` and `debian/control`.
Follow the repository's `AGENTS.md` and reuse its packaging tools where they
fit. Keep packaging and pinned input metadata in the package directory.
Keep downloaded sources and generated artifacts in the project's ignored
working directory.

## Choose and reconcile the inputs

- Verify the current official upstream release or version tag. Record the
  release URL, tag, commit when applicable, and verified archive digest.
  Refreshing reference sources may discover newer versions. Builds use the
  recorded inputs.
- Fetch the target Ubuntu source from the relevant release, updates, and
  security pockets, and find the Debian or Ubuntu source closest to the
  upstream release. Use current authenticated archive metadata. The local
  installed version can lag a newly published security source.
- Prefer a maintained same-release packaging baseline when available.
  Compare it with the target Ubuntu packaging and port the changes that
  still apply. Check patched behavior and changelogs before dropping security
  fixes. Preserve original packaging history, copyright, and patch attribution.
  Record the disposition of important patches and transition rules.
- Read [Source reconciliation and release checks](references/packaging.md)
  when adapting a package, choosing versions, or verifying builds and upgrades.
  It covers multiple orig components, internal version floors, and testing
  packages with ABI or system-wide effects.

## Build and verify

- Produce an unsigned source bundle, unpack the generated `.dsc` into a
  fresh directory, and build that exact source in a disposable environment
  matching the target suite and architecture. Use a clean environment.
  Install build dependencies before running the build offline.
- Resolve build dependencies and their transitives against the repositories
  available to the chosen builder. Inspect package contents and generated
  dependency fields as well as test results. Verify the resulting binary set,
  the intended feature, and fresh-install and upgrade transactions separately.
- Treat dependency resolution, compilation, tests, upgrade safety, upload
  acceptance, and publication as separate milestones. For essential packages
  or ABI transitions, report the effect on installed reverse dependencies
  before treating the build as ready to publish. A side-by-side package may
  fit an opt-in use case with fewer system changes.
- Record exact artifact paths, suite and architecture, checks actually run,
  and blockers. Distinguish local experiments from a verified clean build.

## Launchpad release

Read [Launchpad dependency and publication checks](references/launchpad.md)
when a build needs an additional archive, or when the user requests signing,
uploading, or checking publication. A local APT allowlist does not carry
over to Launchpad. Treat archive configuration, signing, and uploading as
separate actions within the user's authorization. Keep credentials and
private keys outside the repository.
