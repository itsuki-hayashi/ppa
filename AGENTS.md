# Working on this PPA

Work in the relevant source package directory under `packages/`. Keep local
downloads, extracted source, build logs, and artifacts under `.work/`.

Preserve distro changelog history, copyright notices, and patch attribution.
Record upstream tags and commits, archive provenance, and checksums in the
package lock. Use quilt for changes to upstream files. Keep package builds
offline after build dependencies are installed.

Record which checks passed, their target suite and architecture, and any
remaining blockers in the handoff. Keep signing keys and credentials outside
the checkout. Sign, upload, or push only when explicitly instructed.
