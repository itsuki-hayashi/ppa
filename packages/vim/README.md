# Vim for Ubuntu 26.04 LTS

This packaging targets Resolute. The initial verification architecture is amd64.
It packages upstream Vim v9.2.1531 as `2:9.2.1531-0ubuntu0~26.04.1~ppa3`.

The distro binary packages are `vim`, `vim-tiny`, `vim-nox`,
`vim-gtk3`, `vim-motif`, `vim-common`, `vim-gui-common`,
`vim-runtime`, `vim-doc`, and `xxd`. The PPA adds `vim-gtk4`,
which builds with `--enable-gui=gtk4` and includes the same scripting
interfaces as the GTK3 variant. It shares the GUI assets and versioned runtime
dependencies and can be installed alongside the other GUI variants. GTK itself
handles the display backend for the GTK4 GUI.

After publication, install `vim-gtk4` with APT. Use
`vim.gtk4 -g` to launch it directly. If multiple GUI variants are installed,
`sudo update-alternatives --config gvim` selects the one launched by
`gvim` and the desktop entry. `vim` is a separate alternatives group.

## Source bundle

From the repository root, run `packages/vim/build-source`. The script requires
`curl`, `python3`, and `dpkg-dev`. It verifies the cached or downloaded
archive against [sources.lock](sources.lock), stages a fresh source tree, and
prints the path to the unsigned `_source.changes` file under
`.work/vim/builds/`. Extract the sibling `.dsc` with `dpkg-source -x`
for binary verification. Install build dependencies from Resolute before
disconnecting the builder from the network.

## Packaging reconciliation

- Based on Debian unstable `2:9.2.1479-1`. Compared Ubuntu Resolute release,
  updates, and security sources, plus Ubuntu Stonking `2:9.2.0858-1ubuntu2`.
  The reference file checksums were verified against signed distro indexes.
  Individual source uploader signatures could not be verified with the
  available keyrings.
- Reused the Debian split, language bindings, and alternatives definitions.
  Kept Ubuntu's default syntax highlighting, modeline policy, GRUB syntax
  addition, historical upstream changelog, and applicable test adjustments.
  The native test target is enabled.
- All upstream commits named by the Resolute CVE patches are ancestors of
  `v9.2.1531`. The tag also includes distro-info lookup with a built-in
  fallback and enables Unix socket server support through the job and channel
  feature. The Ubuntu distro-info autopkgtest is retained.
- The older popup-position revert from Resolute is absent from both newer
  distro baselines. This package follows their upstream popup behavior.
- GitHub's annotated tag resolves to the commit recorded in the archive's Git
  tar header. The archive hash in the lock pins the exact codeload bytes.

## Launchpad build fix

The first upload failed at the same GTK4 client/server test on amd64, amd64v3,
and arm64. The test tried to switch its peer to a GUI session with no display
and lost the socket connection. The second upload guards just that transition
and still runs the socket assertions in headless builds. The patched
client/server test ran 16 tests with zero failures and two X11-specific skips
on Resolute amd64. See the [first amd64 build log](https://launchpadlibrarian.net/889579029/buildlog_ubuntu-resolute-amd64.vim_2%3A9.2.1531-0ubuntu0~26.04.1~ppa1_BUILDING.txt.gz).

The second upload built on arm64 and failed the SafeStateAgain assertion
on amd64 and amd64v3. The third upload accepts two events and keeps the
timer assertion enabled. Five targeted runs passed on Resolute amd64.
The signed third upload was transferred before the full local test matrix
had passed.

## Local binary verification on Resolute amd64 (ppa1)

- Generated the unsigned source bundle, verified the `.changes` checksums, and
  re-extracted its `.dsc`. The complete set of 11 packages built with networking
  disabled. The build resumed under `/tmp` after the host's Ghostscript
  AppArmor profile blocked icon generation at the original build path.
- Installed the entire binary set in a disposable root and upgraded a second
  root from Ubuntu `2:9.1.2141-1ubuntu4.10`. Both APT transactions completed with
  zero removals. Inspected package contents, generated dependencies, and the
  GTK4 and GTK3 alternatives.
- Launched installed `gvim` through the GTK4 alternative under Xvfb. It reported
  patches 1–1531, linked to `libgtk-4.so.1`, and loaded the packaged runtime.
  The variant and distro-info checks, `vim-tiny` suite, and GTK4 scripting
  binding tests passed.
- The binary build used `nocheck` and tests ran separately. The wider GTK4 suite
  under Xvfb reported 34 failures. They include the upstream GTK4 window
  positioning limitation and locale completion failures. The locale failures
  also occurred in a headless test inside the builder. Tracing showed the
  confined `locale` process losing its redirected output descriptor. The
  built GTK4 binary captured the same command's output outside that sandbox.
  A complete upstream suite pass, a native Wayland window test, other
  architectures, and a Launchpad build remain unverified.

Local test logs and the binary `.changes` and packages are under
`.work/vim/` and `.work/vim/binary/`. The source bundle path is recorded
in `.work/vim/source.path` for ppa1 and `.work/vim/source-ppa2.path` for ppa2. The ppa3 source path is in `.work/vim/source-ppa3.path`.
