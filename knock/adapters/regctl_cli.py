"""subprocess wrapper around regctl (OCI reads and writes)."""

from __future__ import annotations

import json
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from knock.domain.scan.refs import pin_to_digest
from knock.errors import ArtifactAnnotationError, ArtifactBlobPathError, ConfigError, RegctlError
from knock.ports.registry import ImageInfo, Referrer

# What a resolved manifest digest looks like on stdout. Used by both put_artifact and
# put_referrer to catch regctl printing nothing (its default for `artifact put` without
# --format: no output at all) or anything else that isn't a digest, rather than silently
# returning it as one. cf. cosign_cli._DIGEST_RE — same shape; no `$` needed because both
# call sites use .fullmatch().
_DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}")

# Catalog paging. The template prints one name per line, then one `Link: ...` line per Link
# header of the response (none on the last page). A repository name holds no space, so the
# prefix cannot be mistaken for one. Checked against regctl 0.11.5: an absent header prints
# nothing; a present one prints its value.
_CATALOG_PAGE = 100
# RFC 8288 allows the relation unquoted (`rel=next`), in any case.
_REL_NEXT = re.compile(r'\brel="?next\b', re.IGNORECASE)
_LINK_PREFIX = "Link: "
_CATALOG_FORMAT = (
    "--format={{range .Repositories}}{{println .}}{{end}}"
    '{{range index .RawHeaders "Link"}}{{println "Link:" .}}{{end}}'
)


# regctl's Docker schema 1 manifest types have no GetAnnotations: asking one fails the call, so
# an old image would be an error instead of an unstamped one. They carry none.
_DIGEST_AND_ANNOTATIONS = (
    "{{ .GetDescriptor.Digest }} {{$t := .GetDescriptor.MediaType}}"
    '{{if or (eq $t "application/vnd.docker.distribution.manifest.v1+json") '
    '(eq $t "application/vnd.docker.distribution.manifest.v1+prettyjws")}}'
    "null{{else}}{{json .GetAnnotations}}{{end}}"
)


# Manifests and image configs nest about five levels. The limit is checked before parsing:
# the parser recurses on the C stack, which a worker thread has little of.
_MAX_JSON_DEPTH = 100
_JSON_STRING_OR_BRACKET = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"|[\[\]{}]', re.DOTALL)


def _too_deep(text: str) -> bool:
    depth = 0
    for token in _JSON_STRING_OR_BRACKET.finditer(text):
        char = token[0]
        if char in ("[", "{"):
            depth += 1
            if depth > _MAX_JSON_DEPTH:
                return True
        elif char in ("]", "}"):
            depth -= 1
    return False


def _says_unknown(error: RegctlError) -> bool:
    """True when the registry answered NAME_UNKNOWN.

    regctl's message repeats the repository name, so the match is case-sensitive, on text a
    name cannot hold: repository names are lowercase and have no space (distribution spec).
    """
    said = str(error)
    return "NAME_UNKNOWN" in said or "not known to registry" in said


class RegctlAdapter:
    def __init__(self, binary: str | None = None) -> None:
        # Lazy resolution: only validate if an explicit binary is provided.
        # PATH resolution happens on the first call (lazy) so that constructing
        # the Container is not blocked in environments without regctl.
        if binary is not None:
            if not Path(binary).is_file():
                raise RegctlError(f"regctl binary not found: {binary}")
            self._bin: str | None = binary
        else:
            self._bin = None

    def _resolve(self) -> str:
        if self._bin is not None:
            return self._bin
        resolved = shutil.which("regctl")
        if not resolved:
            raise RegctlError("regctl binary not found in PATH")
        self._bin = resolved
        return self._bin

    def list_repositories(self, registry: str) -> list[str]:
        # `repo ls` returns one page and exits 0 whatever is left, so page until the registry
        # has nothing more. A short page proves nothing: registries cap pages differently.
        try:
            names, more = self._repository_page(registry)
        except RegctlError as e:
            if _says_unknown(e):
                return []
            raise
        found: dict[str, None] = {}  # insertion-ordered set
        while True:
            if not names:
                if more:
                    raise self._incomplete(registry, "an empty page announced a next one")
                return list(found)
            before = len(found)
            found.update(dict.fromkeys(names))
            if len(found) == before:
                raise self._incomplete(
                    registry, f"the registry returned the same page again after {names[-1]!r}"
                )
            names, more = self._repository_page(registry, last=names[-1])

    @staticmethod
    def _incomplete(registry: str, why: str) -> RegctlError:
        return RegctlError(f"the catalog of {registry} could not be read completely: {why}")

    def _repository_page(self, registry: str, *, last: str | None = None) -> tuple[list[str], bool]:
        """One page of names in the registry's order, and whether it announces a next page.

        The template, not regctl's default output: that one is sorted bytewise, so its last
        name is not necessarily the registry's, and the cursor would skip or repeat names.
        `--limit` is always sent: Harbor ignores `last` without a page size.
        """
        after = [] if last is None else [f"--last={last}"]
        out = self._run(
            ["repo", "ls", f"--limit={_CATALOG_PAGE}", *after, _CATALOG_FORMAT, registry]
        )
        names: list[str] = []
        more = False
        for raw in out.splitlines():
            line = raw.strip()
            if line.startswith(_LINK_PREFIX):
                more = more or _REL_NEXT.search(line) is not None
            elif line:
                names.append(line)
        return names, more

    def list_tags(self, repo_ref: str) -> list[str]:
        try:
            out = self._run(["tag", "ls", repo_ref])
        except RegctlError as e:
            # A never-pushed repo → dist-spec NAME_UNKNOWN; that means "no tags", not a
            # hard error (else the first reconcile of an empty mirror would always fail).
            # Harbor's code is NOT_FOUND. Match the code, not the HTTP status: a proxy's 404
            # page says nothing about the repository.
            if _says_unknown(e) or '"code":"NOT_FOUND"' in str(e):
                return []
            raise
        return [line.strip() for line in out.splitlines() if line.strip()]

    def inspect(self, image_ref: str) -> ImageInfo:
        digest = self._run(["image", "digest", image_ref]).strip()
        manifest = self._json(["manifest", "get", image_ref, "--format", "{{json .}}"])
        # `image config` on an index defaults to regctl's host platform, which fails when
        # the image lacks that arch (a single-platform rebuild read on a different-arch
        # node). Pin a platform the index actually carries.
        config_args = ["image", "config", image_ref, "--format", "{{json .}}"]
        index_platforms = self._index_platforms(manifest)
        if index_platforms:
            config_args += ["--platform", index_platforms[0]]
        config = self._json(config_args)
        raw_annotations = manifest.get("annotations")
        annotations = dict(raw_annotations) if isinstance(raw_annotations, dict) else {}
        cfg = config.get("config")
        raw_labels = cfg.get("Labels") if isinstance(cfg, dict) else None
        config_labels = (
            {str(k): str(v) for k, v in raw_labels.items()} if isinstance(raw_labels, dict) else {}
        )
        raw_user = cfg.get("User") if isinstance(cfg, dict) else None
        user = raw_user if isinstance(raw_user, str) else ""
        created_raw = config.get("created")
        created = self._parse_time(created_raw) if isinstance(created_raw, str) else None
        own = self._platform_of(config)
        return ImageInfo(
            platforms=tuple(index_platforms) or ((own,) if own else ()),
            digest=digest,
            created=created,
            annotations=annotations,
            config_labels=config_labels,
            user=user,
        )

    def get_annotations(self, image_ref: str) -> tuple[str, dict[str, str]]:
        # One call for both, so the annotations always belong to the digest returned with them.
        # regctl extracts them, so the rest of the manifest is never parsed here. `null` when
        # there are none.
        args = [
            "manifest",
            "get",
            image_ref,
            "--format",
            _DIGEST_AND_ANNOTATIONS,
        ]
        digest, _, body = self._run(args).partition(" ")
        if not _DIGEST_RE.fullmatch(digest):
            raise RegctlError(f"regctl manifest get returned no digest for {image_ref}")
        try:
            raw = json.loads(body)
        except ValueError as e:
            raise RegctlError(f"invalid JSON from regctl {' '.join(args)}: {e}") from e
        if raw is None:
            return digest, {}
        if not isinstance(raw, dict):
            raise RegctlError(f"expected JSON object from regctl {' '.join(args)}: {raw!r}")
        annotations = {str(k): str(v) for k, v in raw.items()}
        return digest, annotations

    def copy(self, src_ref: str, dst_ref: str, *, referrers: bool = False) -> None:
        # Verified against two registries: without the flag the manifest arrives alone;
        # with it the SBOM and sigstore bundles follow, fallback tag included.
        flags = ["--referrers"] if referrers else []
        self._run(["image", "copy", *flags, src_ref, dst_ref])

    def annotate(
        self,
        image_ref: str,
        annotations: dict[str, str],
        *,
        publish_as: str | None = None,
        drop_prefix: str | None = None,
    ) -> str:
        args = ["image", "mod", image_ref]
        # --create publishes the annotated result at another ref, so image_ref can be
        # digest-pinned; --replace rewrites the tag in place when the caller has no digest.
        args += ["--create", publish_as] if publish_as else ["--replace"]
        # No value deletes the key, and `[*]` applies to the index and every manifest it lists
        # (checked against regctl 0.11.5). regctl applies flags in order: delete, then set.
        if drop_prefix:
            for key in self._annotation_keys(image_ref, drop_prefix):
                args += ["--annotation", f"[*]{key}"]
        for key, value in annotations.items():
            args += ["--annotation", f"{key}={value}"]
        self._run(args)
        # `image mod` prints the resulting reference, never a digest (and has no --format),
        # so the post-annotate digest still has to be read back from the published ref.
        return self._run(["image", "digest", publish_as or image_ref]).strip()

    def _annotation_keys(self, image_ref: str, prefix: str) -> list[str]:
        """The keys under `prefix`, on the manifest and on each manifest an index lists."""
        manifest = self._json(["manifest", "get", image_ref, "--format", "{{json .}}"])
        own = manifest.get("annotations")
        keys = {str(k) for k in own} if isinstance(own, dict) else set()
        entries = manifest.get("manifests")
        for entry in entries if isinstance(entries, list) else []:
            # not the entry's own annotations: regctl does not edit them
            child = pin_to_digest(image_ref, str(entry["digest"]))
            keys.update(self.get_annotations(child)[1])
        # The producer chose these keys. Deleting `a=b` would set `a` to `b`, and an unprintable
        # key may not fit in an argument: leave both, since no consumer asks for such a key.
        return sorted(k for k in keys if k.startswith(prefix) and "=" not in k and k.isprintable())

    def delete_tag(self, image_ref: str) -> None:
        self._run(["tag", "rm", image_ref])

    @staticmethod
    def _platform_of(plat: object) -> str | None:
        """`os/arch[/variant]` of a platform object (index entry or image config)."""
        if not isinstance(plat, dict):
            return None
        os_, arch = plat.get("os"), plat.get("architecture")
        if not os_ or not arch or "unknown" in (os_, arch):
            return None
        variant = plat.get("variant")
        return f"{os_}/{arch}/{variant}" if variant else f"{os_}/{arch}"

    @classmethod
    def _index_platforms(cls, manifest: dict[str, object]) -> list[str]:
        """Concrete platforms of an index, in index order; [] for a plain manifest.

        Skips the unknown/unknown attestation entries buildkit interleaves.
        """
        entries = manifest.get("manifests")
        if not isinstance(entries, list):
            return []
        found = (cls._platform_of(e.get("platform")) for e in entries if isinstance(e, dict))
        return [p for p in found if p]

    def _parse_time(self, value: str) -> datetime | None:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    def _json(self, args: list[str]) -> dict[str, object]:
        return self._parse_object(self._run(args), args)

    @staticmethod
    def _parse_object(out: str, args: list[str]) -> dict[str, object]:
        if _too_deep(out):
            raise RegctlError(
                f"JSON from regctl {' '.join(args)} is nested deeper than {_MAX_JSON_DEPTH} levels"
            )
        try:
            payload = json.loads(out)
        except ValueError as e:  # JSONDecodeError is only one of its causes
            raise RegctlError(f"invalid JSON from regctl {' '.join(args)}: {e}") from e
        if not isinstance(payload, dict):
            raise RegctlError(f"expected JSON object from regctl {' '.join(args)}: {payload!r}")
        return payload

    def configure_registry(self, host: str, *, tls_verify: bool, ca_cert: str | None) -> None:
        args = ["registry", "set", host, "--tls", "enabled" if tls_verify else "disabled"]
        if ca_cert:
            # regctl wants the PEM itself, not a filename, and accepts a path silently.
            try:
                args += ["--cacert", Path(ca_cert).read_text()]
            except (OSError, UnicodeDecodeError) as e:
                raise ConfigError(f"cannot read CA cert file {ca_cert!r}: {e}") from e
        # Without it `registry set` pings anonymously and fails on a registry that requires
        # auth (Harbor). Login cannot run first: it needs the TLS settings written here.
        args.append("--skip-check")
        self._run(args)

    def login(self, host: str, *, username: str, password: str) -> None:
        # No TLS option here, regctl has none: it reads what `registry set` stored.
        self._run(["registry", "login", "--user", username, "--pass-stdin", host], stdin=password)

    def list_referrers(self, image_ref: str, artifact_type: str | None = None) -> list[Referrer]:
        args = ["artifact", "list", image_ref]
        if artifact_type is not None:
            args += ["--filter-artifact-type", artifact_type]
        args += ["--format", "{{json .}}"]
        payload = self._json(args)
        raw = payload.get("descriptors")
        descriptors = raw if isinstance(raw, list) else []
        out: list[Referrer] = []
        for d in descriptors:
            if not isinstance(d, dict):
                continue
            ann = d.get("annotations")
            out.append(
                Referrer(
                    digest=str(d.get("digest", "")),
                    artifact_type=str(d.get("artifactType", "")),
                    annotations=dict(ann) if isinstance(ann, dict) else {},
                    subject_tag=image_ref,
                )
            )
        return out

    def put_referrer(
        self,
        image_ref: str,
        artifact_type: str,
        annotations: dict[str, str],
        *,
        blob: bytes = b"",
        media_type: str | None = None,
    ) -> str:
        # `artifact put` prints nothing on stdout when pushing by tag or by subject — only
        # `--by-digest` or an explicit `--format` get a digest out of it. --format is the
        # established idiom here (list_referrers already relies on it), and it is required
        # on both invocation paths below so the return value is never a silent lie.
        args = [
            "artifact",
            "put",
            "--subject",
            image_ref,
            "--artifact-type",
            artifact_type,
            "--format",
            "{{ .Manifest.GetDescriptor.Digest }}",
        ]
        for key, value in annotations.items():
            args += ["--annotation", f"{key}={value}"]
        if blob:
            with tempfile.NamedTemporaryFile("wb", suffix=".blob") as f:
                f.write(blob)
                f.flush()
                args += ["--file", f.name]
                if media_type:
                    args += ["--file-media-type", media_type]
                out = self._run(args)
        else:
            out = self._run(args, stdin="")
        digest = out.strip()
        if not _DIGEST_RE.fullmatch(digest):
            raise RegctlError(
                f"regctl artifact put returned no digest for {image_ref} "
                f"(expected 'sha256:<hex>', got {digest!r})"
            )
        return digest

    def delete_referrer(self, referrer_ref: str) -> None:
        self._run(["manifest", "delete", referrer_ref])

    def put_artifact(
        self,
        image_ref: str,
        *,
        artifact_type: str,
        blob_path: Path,
        media_type: str,
        annotations: dict[str, str],
    ) -> str:
        # Fail before spawning. A directory as --file pushes a bogus 32-byte layer at RC
        # 0 (verified against regctl v0.11.5) — regctl accepts it silently, so this has
        # to catch it. A genuinely missing path already fails inside regctl itself today
        # (verified: regctl exits non-zero with "no such file or directory"); this
        # precondition doesn't change that it fails, it only reclassifies it from an
        # AdapterError (exit 2) to a DomainError (exit 1), the same caller-mistake shape
        # as the directory case. Path.is_file() itself would swallow a permission-denied
        # OSError and return False, silently misreporting an infrastructure problem as a
        # caller mistake — so this stats the path directly to keep that case an
        # AdapterError (RegctlError) instead.
        try:
            st = blob_path.stat()
        except (FileNotFoundError, NotADirectoryError) as e:
            raise ArtifactBlobPathError(
                f"put_artifact: blob_path does not exist: {blob_path}"
            ) from e
        except OSError as e:
            raise RegctlError(f"put_artifact: cannot access blob_path {blob_path}: {e}") from e
        if not stat.S_ISREG(st.st_mode):
            raise ArtifactBlobPathError(
                f"put_artifact: blob_path is not a regular file: {blob_path}"
            )
        # regctl splits each --annotation token on the *first* '=', so an empty key or a
        # key containing '=' pushes a successful, silently wrong manifest (verified: key
        # "a=b" value "c" becomes annotation {"a": "b=c"}; key "" becomes {"": "v"}). A
        # value containing '=' is fine — it just becomes part of the value after the
        # first split — and a value containing '\n' round-trips verbatim into the JSON
        # annotation value, so neither is rejected here.
        for key in annotations:
            if not key or "=" in key:
                raise ArtifactAnnotationError(
                    f"put_artifact: invalid annotation key {key!r} "
                    "(must be non-empty and must not contain '=')"
                )
        args = [
            "artifact",
            "put",
            "--artifact-type",
            artifact_type,
            "--file-media-type",
            media_type,
            "--file",
            str(blob_path),
            # `artifact put <ref>` (by tag) prints nothing on success — verified against
            # regctl v0.11.5. --format is what makes it print the resulting manifest
            # digest, which is the whole point of this method's return value.
            "--format",
            "{{ .Manifest.GetDescriptor.Digest }}",
        ]
        # Sorted so the invocation is reproducible for a given annotation set. annotate()
        # and put_referrer() don't sort theirs: each has one or two call sites that build
        # the dict inline from a fixed set of fields, so their order is already stable run
        # to run. put_artifact's caller may assemble annotations from less controlled
        # metadata, so sorting here is what actually guarantees a byte-identical argv.
        for key in sorted(annotations):
            args += ["--annotation", f"{key}={annotations[key]}"]
        args.append(image_ref)
        out = self._run(args).strip()
        if not _DIGEST_RE.fullmatch(out):
            raise RegctlError(f"put_artifact: expected a manifest digest from regctl, got {out!r}")
        return out

    def _run(self, args: list[str], *, stdin: str | None = None) -> str:
        try:
            r = subprocess.run(  # noqa: S603
                [self._resolve(), *args],
                check=False,
                capture_output=True,
                text=True,
                timeout=300,
                input=stdin,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise RegctlError(str(e)) from e
        except UnicodeDecodeError as e:
            # `str(e)` names a byte and a position, never the text, so it is always writable.
            raise RegctlError(f"regctl {' '.join(args)} printed invalid UTF-8: {e}") from e
        if r.returncode != 0:
            raise RegctlError(f"regctl {' '.join(args)} failed: {r.stderr.strip()}")
        return r.stdout
