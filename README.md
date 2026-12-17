# Personal Ubuntu PPA

Packaging for [ppa:itsuki-hayashi/ppa](https://launchpad.net/~itsuki-hayashi/+archive/ubuntu/ppa).
Each directory under `packages/` maintains one Debian source package.

| Source package | Initial target | Status |
| --- | --- | --- |
| [Mozc](packages/mozc/README.md) | Ubuntu 26.04 LTS (Resolute), amd64 | Unpublished. Offline binary build passed. |
| [Alacritty](packages/rust-alacritty/README.md) | Ubuntu 26.04 LTS (Resolute), amd64 | Unpublished. Offline binary build passed. |
| [Vim](packages/vim/README.md) | Ubuntu 26.04 LTS (Resolute), amd64 | Unpublished. Includes a GTK4 variant. |

## Packaging with Codex

Use [`$package-ubuntu-ppa`](.agents/skills/package-ubuntu-ppa/SKILL.md) when
bringing a newer upstream release into the PPA. The skill covers baseline
selection, Ubuntu patch reconciliation, offline builds, upgrade checks,
and the Launchpad release workflow.

## Build locally

Install the scaffolding tools on Ubuntu with
`sudo apt install curl git python3 dpkg-dev ubuntu-keyring debian-archive-keyring`.
For package verification and manual publishing, also install
`devscripts sbuild lintian autopkgtest shellcheck dput`.

```sh
packages/mozc/fetch-references
packages/mozc/prepare-source
packages/mozc/build-source
packages/vim/build-source
packages/rust-alacritty/build-source
```

Reference fetching is optional for a pinned build. The first preparation
downloads the locked orig archive. The commands print their output paths
under the Git-ignored `.work/` directory. See the [Mozc notes](packages/mozc/README.md)
for the build blocker, verification checklist, and manual release steps.

## Install and roll back Mozc

After the package is published for Resolute, check the candidate versions and
install the matching IBus packages in one APT transaction.

```sh
sudo add-apt-repository ppa:itsuki-hayashi/ppa
apt-cache policy ibus-mozc mozc-data mozc-server mozc-utils-gui mozc-renderer
version='3.35.6354+ds1-0ubuntu0~26.04.1~ppa1' # Use the published version.
sudo apt install "ibus-mozc=$version" "mozc-data=$version" \
  "mozc-server=$version" "mozc-utils-gui=$version" "mozc-renderer=$version"
```

Log out and back in after switching builds. For a Mozc-only rollback, check the
archive versions with `apt-cache policy` and preview the following transaction.
Use the current Ubuntu version and include any installed PPA Fcitx5, Emacs, or
debug-symbol packages in the downgrade or removal transaction. This example
leaves the PPA enabled for other packages.

```sh
ubuntu_version='2.29.5160.102+dfsg-1.4ubuntu5'
sudo apt -s install --allow-downgrades "ibus-mozc=$ubuntu_version" \
  "mozc-data=$ubuntu_version" "mozc-server=$ubuntu_version" \
  "mozc-utils-gui=$ubuntu_version" mozc-renderer-
```

Once the preview shows the intended changes, repeat without `-s`. A later APT
upgrade can reinstall the PPA build while the PPA remains enabled. To roll back
the entire PPA and disable it, use `sudo ppa-purge ppa:itsuki-hayashi/ppa`
with `ppa-purge` installed.
