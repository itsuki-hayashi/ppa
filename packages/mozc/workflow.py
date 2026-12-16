"""Local source workflows for the Mozc PPA package."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote, urlsplit

PACKAGE = Path(__file__).resolve().parent
WORK = PACKAGE.parents[1] / ".work/mozc"
KEYRINGS = Path("/usr/share/keyrings")
DEBIAN = "https://deb.debian.org/debian"
UBUNTU = "https://archive.ubuntu.com/ubuntu"
SECURITY = "https://security.ubuntu.com/ubuntu"


def run(*args, cwd=None, capture=False):
    return subprocess.run(args, cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE if capture else sys.stderr).stdout


def checksum(path, algorithm="sha256"):
    with path.open("rb") as file:
        return hashlib.file_digest(file, algorithm).hexdigest()


def download(url, destination, digest, algorithm="sha256"):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and checksum(destination, algorithm) == digest:
        return
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        partial = Path(temporary) / "download"
        run("curl", "--fail", "--silent", "--show-error", "--location",
            "--retry", "2", "--output", partial, url)
        if checksum(partial, algorithm) != digest:
            raise ValueError(f"{algorithm.upper()} mismatch for {url}")
        partial.replace(destination)


def paragraphs(text):
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        fields = {}
        for line in paragraph.splitlines():
            if line.startswith((" ", "\t")):
                fields[key] += "\n" + line.strip()
            else:
                key, value = line.split(":", 1)
                fields[key] = value.strip()
        yield fields


def newest(records):
    selected = None
    for record in records:
        if selected is None or subprocess.run(
            ["dpkg", "--compare-versions", record["Version"], "gt", selected["Version"]],
            check=False,
        ).returncode == 0:
            selected = record
    return selected


def read_index(distro, pocket, mirror, components, keyring):
    state = WORK / "apt" / distro / pocket
    (state / "lists/partial").mkdir(parents=True, exist_ok=True)
    empty = state / "empty"
    empty.mkdir(exist_ok=True)
    sources = state / "sources.list"
    sources.write_text(f"deb-src [signed-by={keyring}] {mirror} {pocket} {components}\n")
    options = [
        "-o", f"Dir::Etc::sourcelist={sources}",
        "-o", f"Dir::Etc::sourceparts={empty}",
        "-o", f"Dir::State::lists={state / 'lists'}",
        "-o", f"Dir::Cache::pkgcache={state / 'pkgcache.bin'}",
        "-o", f"Dir::Cache::srcpkgcache={state / 'srcpkgcache.bin'}",
        "-o", "Acquire::Languages=none",
        "-o", "APT::Update::Error-Mode=any",
    ]
    config = state / "apt.conf"
    config.write_text(f'Dir::Etc::Parts "{empty}";\nDir::Etc::Main "/dev/null";\n')
    launcher = ("env", "LC_ALL=C", f"APT_CONFIG={config}")
    run(*launcher, "apt-get", *options, "update")
    process = subprocess.run(
        [*launcher, "apt-cache", *options, "showsrc", "--only-source", "mozc"],
        text=True, capture_output=True,
    )
    if process.returncode and process.stderr.strip() != "W: Unable to locate package mozc":
        raise ValueError(process.stderr.strip())
    return [
        dict(record, Mirror=mirror, Pocket=pocket)
        for record in paragraphs(process.stdout) if record.get("Package") == "mozc"
    ] if process.stdout.strip() else []


def digest_table(record, field):
    if field not in record:
        raise ValueError(f"Missing {field} in source record")
    return {name: digest for digest, _, name in (
        line.split() for line in record[field].splitlines() if line
    )}


def save_reference(distro, series, record):
    version = record["Version"]
    target = WORK / "references" / distro / series / version
    target.parent.mkdir(parents=True, exist_ok=True)
    base = f"{record['Mirror']}/{record['Directory']}"
    field = "Checksums-Sha512" if "Checksums-Sha512" in record else "Checksums-Sha256"
    algorithm = field.removeprefix("Checksums-").lower()
    files = digest_table(record, field)
    dsc, = (name for name in files if name.endswith(".dsc"))
    metadata = {
        "series": series, "pocket": record["Pocket"], "version": version,
        "dsc": f"{base}/{quote(dsc)}",
        "binary": [name.strip() for name in record["Binary"].split(",")],
        "archive_checksums": {algorithm: files},
    }
    marker = target / "reference.json"
    if target.exists():
        if not marker.is_file() or not (target / "source/debian/control").is_file() or any(
            not (target / name).is_file() or checksum(target / name, algorithm) != digest
            for name, digest in files.items()
        ):
            raise ValueError(f"Damaged reference cache. Move {target} aside and retry.")
        metadata["sha256"] = {name: checksum(target / name) for name in files}
        metadata_tmp = target / ".reference.json.tmp"
        metadata_tmp.write_text(json.dumps(metadata, indent=2) + "\n")
        metadata_tmp.replace(marker)
        print(target, flush=True)
        return

    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        staged = Path(temporary) / "reference"
        for name, digest in files.items():
            cached = WORK / "downloads" / digest / name
            if algorithm != "sha256" and name.endswith(".orig.tar.xz"):
                for candidate in (WORK / "downloads").glob(f"*/{name}"):
                    if checksum(candidate, algorithm) == digest:
                        cached = candidate
                        break
            download(f"{base}/{quote(name)}", cached, digest, algorithm)
            staged.mkdir(exist_ok=True)
            shutil.copyfile(cached, staged / name)
        signed = (staged / dsc).read_text()
        if signed.startswith("-----BEGIN PGP SIGNED MESSAGE-----"):
            signed = signed.split("\n\n", 1)[1].split("\n-----BEGIN PGP SIGNATURE-----", 1)[0]
        fields, = paragraphs(signed)
        dsc_files = digest_table(fields, "Checksums-Sha256")
        sha256 = {name: checksum(staged / name) for name in files}
        if dsc_files != {name: digest for name, digest in sha256.items() if name != dsc}:
            raise ValueError(f"Archive and .dsc checksums disagree for {dsc}")
        metadata["sha256"] = sha256
        # The signed archive's Sources index already authenticates the .dsc.
        run("dpkg-source", "--no-check", "-x", dsc, "source", cwd=staged)
        (staged / "reference.json").write_text(json.dumps(metadata, indent=2) + "\n")
        staged.rename(target)
    print(target, flush=True)


def fetch_references(args):
    tags = run("git", "ls-remote", "--tags", "--refs",
               "https://github.com/google/mozc.git", capture=True)
    versions = [(tag, commit) for commit, ref in (line.split() for line in tags.splitlines())
                if re.fullmatch(r"\d+(\.\d+)+", tag := ref.removeprefix("refs/tags/"))]
    tag, commit = max(versions, key=lambda pair: tuple(map(int, pair[0].split("."))))
    print(f"Latest upstream numeric tag {tag} ({commit})", file=sys.stderr)
    if args.latest_ubuntu is None:
        data = run("curl", "-fsSL", "https://api.launchpad.net/1.0/ubuntu/series",
                   capture=True)
        args.latest_ubuntu, = (series["name"] for series in json.loads(data)["entries"]
                               if series["status"] == "Current Stable Release")
    ubuntu_series = dict.fromkeys(("resolute", args.latest_ubuntu))
    groups = {
        ("debian", "unstable"): [(DEBIAN, "unstable")],
        ("debian", "experimental"): [(DEBIAN, "experimental")],
        **{("ubuntu", series): [(UBUNTU, series), (UBUNTU, f"{series}-updates"),
                               (SECURITY, f"{series}-security")] for series in ubuntu_series},
    }
    for keyring in (args.debian_keyring, args.ubuntu_keyring):
        if not keyring.is_file():
            raise ValueError(f"Missing archive keyring {keyring}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for (distro, series), pockets in groups.items():
            keyring = args.debian_keyring if distro == "debian" else args.ubuntu_keyring
            components = "main" if distro == "debian" else "main universe"
            futures = [pool.submit(read_index, distro, pocket, mirror, components, keyring)
                       for mirror, pocket in pockets]
            selected = newest(record for future in futures for record in future.result())
            if selected is None:
                raise ValueError(f"No published mozc source found for {distro} {series}")
            save_reference(distro, series, selected)


def prepare_source():
    orig = json.loads((PACKAGE / "sources.lock").read_text())["orig"]
    filename = Path(urlsplit(orig["url"]).path).name
    version = run("dpkg-parsechangelog", "-SVersion", cwd=PACKAGE, capture=True).strip()
    upstream = version.rsplit("-", 1)[0]
    if filename != f"mozc_{upstream}.orig.tar.xz":
        raise ValueError("Changelog upstream version and locked orig tarball disagree")
    archive = WORK / "downloads" / orig["sha256"] / filename
    download(orig["url"], archive, orig["sha256"])
    builds = WORK / "builds"
    builds.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix=f"{version}-", dir=builds))
    source = job / f"mozc-{upstream}"
    try:
        shutil.copyfile(archive, job / filename)
        source.mkdir()
        run("tar", "-xJf", archive, "--strip-components=1", "-C", source)
        shutil.copytree(PACKAGE / "debian", source / "debian", symlinks=True)
        run("dpkg-source", "--before-build", source)
    except Exception:
        shutil.rmtree(job)
        raise
    return source


def build_source():
    source = prepare_source()
    # Fresh tree, so neither a build dependency install nor debian/rules clean is needed.
    run("dpkg-buildpackage", "-S", "-us", "-uc", "-sa", "-d", "-nc", cwd=source)
    changes, = source.parent.glob("*_source.changes")
    print(changes)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch-references", description="Fetch verified distro source references.")
    fetch.add_argument("--latest-ubuntu", help="Override the current stable Ubuntu series")
    fetch.add_argument("--debian-keyring", type=Path, default=KEYRINGS / "debian-archive-keyring.gpg")
    fetch.add_argument("--ubuntu-keyring", type=Path, default=KEYRINGS / "ubuntu-archive-keyring.gpg")
    commands.add_parser("prepare-source", description="Assemble and patch a clean pinned Mozc source tree.")
    commands.add_parser("build-source", description="Build an unsigned source upload bundle from a clean tree.")
    args = parser.parse_args()
    if args.command == "fetch-references":
        if args.latest_ubuntu is not None and not re.fullmatch(r"[a-z]+", args.latest_ubuntu):
            parser.error("--latest-ubuntu must be an Ubuntu series codename")
        fetch_references(args)
    elif args.command == "prepare-source":
        print(prepare_source())
    else:
        build_source()


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        sys.exit(f"mozc: {error}")
