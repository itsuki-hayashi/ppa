# Source reconciliation and release checks

## Establish provenance

- Use authenticated APT `Sources` data or equivalent signed archive metadata
  to locate exact published distro sources. An isolated APT configuration
  with `deb-src` entries and the distro archive keyrings avoids changing host
  APT state. Include security and updates pockets for the target suite where
  applicable. Choose archive revisions with Debian version sorting.
- Verify the `.dsc` and all accompanying files against archive metadata.
  Some indexes publish SHA-512 without SHA-256. Also check the file hashes
  recorded in the `.dsc` before extracting. An uploader signature that cannot
  be verified locally is distinct from the trust provided by the signed
  archive index. Preserve the trust chain and report any gap.
- Verify upstream artifacts using the project's published digest or signature
  where available. If the distro orig matches a published upstream tarball,
  reuse the exact bytes. For `+dfsg` or `+ds` sources, compare exclusions
  and follow the maintained repack procedure. Account for every
  `.orig-<component>.tar.*` archive and its extraction path. Record the exact
  files and their hashes. A tarball regenerated from the same tag can have
  different bytes and conflict with an already-published orig filename.

## Reconcile the packaging

- Compare the old Ubuntu and newer distro `debian/` trees, patch series,
  changelogs, install manifests, maintainer scripts, tests, and package
  relationships. If possible, compare the old Ubuntu source against its
  matching Debian version to isolate Ubuntu's delta. Use the newer package
  split and patch set as a baseline when it already supports the upstream
  release. Retain the target's still-applicable integration and security fixes.
- Classify significant patches as already upstream, still needed, superseded,
  or unresolved. Confirm matching code or regression tests for apparently
  superseded fixes. A failed patch application, or a successful reverse
  application that was auto-detected and reversed again, proves little.
  Apply required source changes through the source format's patch mechanism
  and refresh context where needed. Compile and test the patched result.
- Check install paths, shared file moves and their `Breaks/Replaces`
  thresholds, implementation-specific dependencies, package splits, and
  whether an Ubuntu packaging hook still matches the new metadata.
  Inspect generated control fields. For example, a hook rewriting
  `Recommends` into `Suggests` can produce a duplicate field after a merge.

## Choose and verify the version

Set the target suite in `debian/changelog`. Check the candidate with
`dpkg --compare-versions` against the current target archive, existing PPA
uploads, and the official version that should supersede the backport.
Account for epochs, repack suffixes, and multi-series uploads. Keep the
same upstream version's orig bytes consistent across builds.

Also inspect sibling dependencies and generated substvars. For example,
`5.44.0-0ubuntu0~ppa1` upgrades stock 5.40 but sorts below
`5.44.0-1`. A sibling `Depends: perl (>= 5.44.0-1)` can make the whole
set uninstallable. Choose an appropriate version or adjust the relationship
to its intended compatibility bound, then test the emitted binary metadata.

## Verify artifacts and the APT transaction

- For a conventional source tree, use an unsigned source build such as
  `dpkg-buildpackage -S -us -uc -sa` when Launchpad needs the orig archives.
  Check `Architecture: source` and the distribution on the resulting
  `_source.changes`. Re-extract its `.dsc` and build it with `sbuild` or an
  equivalent clean target environment.
- Clear user build overrides in the test environment. A language tool can
  inherit a user-local install prefix, pass its tests, and put files under
  a home directory. Review `dpkg-deb -c` for paths and `dpkg-deb -f` for
  the ABI, `Depends`, `Pre-Depends`, and transition fields. Load or execute
  the packaged artifact in the target environment where practical.
- Run package tests and applicable autopkgtests. Test the complete binary
  set together in a clean APT install simulation. Separately run
  `apt-get -s install` with the same candidate packages on a representative
  installed target system. Read the whole plan, including removals. For a
  no-removals check use `--no-remove` with the simulation.
- For an ABI transition, identify installed consumers of the old ABI
  virtual package, shared library, or plugin interface. Use
  `apt-cache rdepends --installed --important <package>` and inspect
  installed metadata to distinguish hard dependencies, alternatives, and
  recommendations. A clean install can pass while an upgrade proposes
  removing desktop metapackages or system tools. Rebuild affected source
  packages with the new toolchain in dependency order and depend on the
  ABI emitted by the packaging tools. For an essential package, test actual
  upgrade and rollback in a disposable environment before release.
  Consider an opt-in parallel install when a distribution-wide transition
  is outside scope.

[Ubuntu version strings](https://ubuntu.com/project/docs/how-ubuntu-is-made/concepts/version-strings/) · [Ubuntu backport guidance](https://ubuntu.com/project/docs/contributors/uploading/backport-a-package/)
