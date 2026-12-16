# Launchpad dependency and publication checks

## Resolve the builder's dependencies

- Check candidates for the target Ubuntu series and architecture. Launchpad
  normally resolves build dependencies from Ubuntu's archives, the target
  PPA, and other PPAs explicitly configured as build dependencies. Debian
  sources can provide a baseline for an Ubuntu rebuild. A Debian binary
  archive and packages installed on the developer's machine do not
  automatically become Launchpad dependency sources.
- Prefer a toolchain version compatible with the imported packaging.
  Verify all directly used tools and rule packages, plus the transitive
  dependency closure. A toolchain's runtime support packages may have
  different names from the toolchain itself. Check published binaries for
  the target series and architecture and review third-party provenance.
- Make toolchains and build inputs available before compilation. A
  downloader such as Bazelisk does not supply its executable or module
  downloads to an offline build by itself. Use packaged tools and audited
  offline inputs as appropriate. Confirm the build succeeds with networking
  disabled after dependency installation.
- If a suitable toolchain is missing, consider a reviewed dependency PPA
  or a source backport in dependency order. A local APT pin can enforce
  an explicit package allowlist. Launchpad's PPA dependency priority
  applies to an archive, so enabling a mixed-purpose PPA exposes its other
  packages to the resolver. If the user requires a strict package subset,
  use a dedicated dependency PPA with only the approved packages and
  their required support packages. Check the resolver's selected origin.

## Sign and upload an authorized release

Use the exact tested source bundle. Verify the changelog distribution,
unique version, and included orig components. A first upload of an orig
archive generally needs `-sa`. Confirm the destination PPA is active and
publishing is enabled. Check upload access and the uploader's registered
OpenPGP key. Publishing a key to a keyserver and
confirming it on Launchpad are separate steps. User IDs on a published key
and changelog contact information can be public. Keep private key material
out of the project.

When signing is authorized, use the full fingerprint and stop if signing or
verification fails.

```sh
debsign -k"$fingerprint" "$changes" &&
gpg --verify "$changes" &&
gpg --verify "${changes%_source.changes}.dsc"
```

Confirm the signing fingerprint and verify any signed `.buildinfo` as well.
When upload is authorized, run `dput "ppa:$owner/$archive" "$changes"` with
the verified source `.changes`. Launchpad generates the binary packages on
its builders.

## Check acceptance, build, and publication

1. A successful `dput` confirms transfer. Check acceptance or rejection and
   look for a build record for the exact version, suite, and architecture.
   Inspect the build log on failure. Retry transport only after checking
   whether Launchpad already accepted that upload.
2. A successful build can leave source or binary publication pending.
   Check the archive's public/private status, publishing setting, and
   publication record when necessary. Anonymous API responses may omit
   dependency details. Verify exact entries from the owner view or confirm
   the actual dependency origin in the build log.
3. Verify that the repository serves the signed
   `dists/<series>/InRelease` and that APT sees the expected binary
   version and origin. A `403` while the first publication is pending can
   make APT report that the repository is unsigned because it never
   retrieved the metadata. Check publication state before changing trust
   settings or re-uploading. If publication is confirmed and the endpoint
   still fails, investigate URL, series, archive access, and publisher state.

[Launchpad source builds and upload](https://ubuntu.com/docs/launchpad/user/how-to/packaging/build-deb-packages-in-launchpad/) · [Build dependency sources](https://ubuntu.com/docs/launchpad/user/reference/packaging/ppas/building-a-source-package/) · [PPA dependency priorities](https://blog.launchpad.net/general/introducing-ppa-dependency-pinning/) · [OpenPGP registration](https://ubuntu.com/docs/launchpad/user/how-to/import-openpgp-key/)
