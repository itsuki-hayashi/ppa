# Mozc packaging for Resolute

This package starts from Debian experimental `3.35.6354+ds1-0.1~exp1`.
[`sources.lock`](sources.lock) records the upstream tag and commit, Debian’s
repacked orig tarball, and the Ubuntu packaging references. IBus, Fcitx5,
Emacs, and the server, renderer, data, and configuration tools share this
source package.

## Refresh and build

- Run `./fetch-references` to check upstream numeric tags and fetch current
  Debian unstable and experimental sources and Ubuntu Resolute and current
  stable sources. It uses isolated APT state and signed indexes. The resulting
  `reference.json` records the selected pocket, binary list, and checksums.
  Use `--latest-ubuntu SERIES` to compare a different Ubuntu series.
- For a new release, compare the extracted packaging, verify the tag and
  commit, and update the lock and changelog together. Reuse Debian’s matching
  orig where available. If a repack is needed, apply the copyright exclusions
  and record the exact inputs and output checksum. Use quilt for changes to
  upstream files.
- Run `./prepare-source` for a disposable patched tree, or `./build-source`
  for an unsigned source bundle. Each invocation uses a fresh directory.
  The latter uses `dpkg-buildpackage -S -us -uc -sa -d -nc` because the tree
  is pristine and the binary build dependencies are installed separately.
  The source version intentionally sorts below the Debian experimental
  changelog entry and upgrades the official Resolute package.

## Resolute compatibility

The imported build requires Bazel 7.7.1 or newer and the packaged Python and
packaging rules. Resolute provides Bazel 4.2.3. The
[cosmos-door/mozc test PPA](https://launchpad.net/~cosmos-door/+archive/ubuntu/mozc/+packages)
publishes the required Bazel packages for Resolute.

For local builds, use [`cosmos-door.preferences`](cosmos-door.preferences) in
the build chroot alongside the Resolute PPA source. It admits only Bazel
and its required Async Profiler packages from the PPA. An isolated APT
simulation with this allowlist resolved all Mozc build dependencies and
selected no Mozc binaries from the PPA. Keep Bazel’s repository downloads
disabled during the build.

Launchpad PPA dependency pinning acts on the entire archive. To enforce
this same allowlist on Launchpad, use a dedicated toolchain PPA containing
only the reviewed packages in the allowlist. Configure the Mozc PPA to
depend on that toolchain archive.
[Launchpad dependency pinning](https://blog.launchpad.net/general/introducing-ppa-dependency-pinning/)

## Verify and publish

1. Unpack the generated `.dsc` with `dpkg-source -x`. Once the toolchain is
   available, build with `sbuild -d resolute --arch=amd64 path/to/mozc.dsc`
   in a clean chroot using the dependency repositories available to Launchpad.
   Block network access during package build after dependency installation.
   Inspect the binary package list, run Lintian on the binary changes, and run
   the packaged autopkgtests in a disposable Resolute testbed.
2. Test fresh installation, upgrade from official Ubuntu Mozc, and rollback.
   In a fresh GNOME Wayland login, switch to Hiragana and press Win+Space
   with and without pending composition. Verify ordinary Space conversion,
   candidate rendering, and English/Japanese switching in both directions.
3. Confirm the upload version is unique on the PPA and greater than the
   current official Resolute version. Increment the PPA revision for a
   replacement upload. Verify that the changelog targets `resolute` and the
   source changes include the orig tarball.
4. With a key registered on Launchpad, sign locally using
   `debsign -k<FINGERPRINT> <source.changes>`. Verify the signatures and run
   `dput ppa:itsuki-hayashi/ppa <source.changes>`. Confirm acceptance, amd64
   build success, and publication. Install from the published APT repository
   in the testbed before updating the README status.
   [Launchpad upload guide](https://documentation.ubuntu.com/launchpad/user/how-to/packaging/ppa-package-upload/)
