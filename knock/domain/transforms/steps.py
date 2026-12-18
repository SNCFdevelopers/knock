"""The built-in transform-step vocabulary. Each step is a pure compiler."""

from __future__ import annotations

import json
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from knock.domain.mirror_policy import OCI_SOURCE, REGIS_NAMESPACE
from knock.domain.transforms.base import (
    ContextFile,
    Fragment,
    ResolvedResource,
    ResourceRef,
    TransformStepCompiler,
)

CA_DIR = "/usr/local/share/ca-certificates"

# A source that declares one of these runs its transform steps as root already: nothing to
# switch, nothing to restore. `setUser` refuses them: the step exists to leave root.
ROOT_EQUIVALENT = frozenset({"", "root", "0", "0:0", "root:root"})

# A plain `name` or `uid[:gid]`. `fullmatch`, not `match` with `$`: a trailing newline must
# not slip through, since it would end the USER instruction and start another.
SAFE_USER = re.compile(r"[A-Za-z0-9._-]{1,64}(:[A-Za-z0-9._-]{1,64})?")


class _InjectCAParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    certs: list[str] = Field(min_length=1)


class InjectCA(TransformStepCompiler[_InjectCAParams]):
    name = "injectCA"
    params_model = _InjectCAParams

    def resource_refs(self, params: _InjectCAParams) -> tuple[ResourceRef, ...]:
        return tuple(ResourceRef("caCert", c) for c in params.certs)

    def fragment(
        self, params: _InjectCAParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        files: list[ContextFile] = []
        names: list[str] = []
        for r in resources:
            assert r.filename is not None and r.content is not None  # caCert always resolves both
            files.append(ContextFile(path=r.filename, content=r.content))
            names.append(r.filename)
        return Fragment(
            instructions=(
                f"COPY {' '.join(names)} {CA_DIR}/",
                "RUN update-ca-certificates",
            ),
            context_files=tuple(files),
        )


def _host_swap(mirror: str, strip_path: str | None) -> str:
    """The sed expression that points each source URL at `mirror`.

    Without `strip_path`, only the scheme and host are replaced and the original path is
    kept (`http://cdn/alpine/v3.23/main` becomes `<mirror>/alpine/v3.23/main`). With it,
    a leading path equal to `strip_path` is dropped as well, for a mirror that serves the
    tree at its root (`<mirror>/v3.23/main`); a URL whose path does not start with it keeps
    its path. One expression, so the mirror URL just written is never rewritten again.
    """
    if strip_path is None:
        return f"s#https?://[^/]+#{mirror}#g"
    # The config validator admits only [A-Za-z0-9._-] segments; `.` is the one ERE
    # metacharacter among them.
    prefix = strip_path.replace(".", "\\.")
    # The prefix must end a path segment: followed by `/`, by the blank that ends a one-line
    # apt entry (`.../ubuntu noble main`), or by the end of the line. That character is kept.
    return f"s#https?://[^/[:space:]]+({prefix})?([/[:space:]]|$)#{mirror}\\2#g"


class _RewritePackageSourcesParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mirror: str = Field(min_length=1)


class RewritePackageSources(TransformStepCompiler[_RewritePackageSourcesParams]):
    name = "rewritePackageSources"
    params_model = _RewritePackageSourcesParams

    def resource_refs(self, params: _RewritePackageSourcesParams) -> tuple[ResourceRef, ...]:
        return (ResourceRef("packageMirror", params.mirror),)

    def fragment(
        self, params: _RewritePackageSourcesParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        (m,) = resources
        rewrites: list[str] = []
        if m.apt:
            swap = _host_swap(m.apt, m.apt_strip_path)
            rewrites.append(
                f"if [ -f /etc/apt/sources.list ]; then sed -ri '{swap}' /etc/apt/sources.list; fi"
            )
            rewrites.append(
                f"if ls /etc/apt/sources.list.d/*.list >/dev/null 2>&1; then "
                f"sed -ri '{swap}' /etc/apt/sources.list.d/*.list; fi"
            )
            # deb822 (Debian 12 / Ubuntu 24.04+): the host lives in the `URIs:` field as a
            # plain URL, so the same host-swap sed applies; `Signed-By:` is a path, not http(s).
            rewrites.append(
                f"if ls /etc/apt/sources.list.d/*.sources >/dev/null 2>&1; then "
                f"sed -ri '{swap}' /etc/apt/sources.list.d/*.sources; fi"
            )
        if m.apk:
            swap = _host_swap(m.apk, m.apk_strip_path)
            rewrites.append(
                f"if [ -f /etc/apk/repositories ]; then sed -ri '{swap}' /etc/apk/repositories; fi"
            )
        instructions = ("RUN set -eux; " + "; ".join(rewrites),) if rewrites else ()
        return Fragment(instructions=instructions)


class _SetTimezoneParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    zone: str = Field(min_length=1)


class SetTimezone(TransformStepCompiler[_SetTimezoneParams]):
    name = "setTimezone"
    params_model = _SetTimezoneParams

    def fragment(
        self, params: _SetTimezoneParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        z = params.zone
        return Fragment(
            instructions=(
                f"RUN ln -snf /usr/share/zoneinfo/{z} /etc/localtime && echo {z} > /etc/timezone",
                f"ENV TZ={z}",
            )
        )


# `epoch` is interpolated into a RUN instruction, so it is a trust boundary: nothing outside
# this alphabet is ever rendered. The plan's remediation order is validated against it too.
EPOCH_PATTERN = r"^[A-Za-z0-9._-]{1,64}$"

_DOCKER_CLEAN = "/etc/apt/apt.conf.d/docker-clean"
_DOCKER_CLEAN_ASIDE = "/tmp/knock-docker-clean"  # noqa: S108 — a path inside the build, not ours
_KEEP_CACHE = "/etc/apt/apt.conf.d/knock-keep-cache"


class _UpgradePackagesParams(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    epoch: str = Field(pattern=EPOCH_PATTERN)


class _UpgradePackagesPolicyParams(BaseModel):
    """A policy declares the step bare: the epoch comes with the plan's remediation order."""

    model_config = ConfigDict(extra="forbid")


class UpgradePackages(TransformStepCompiler[_UpgradePackagesParams]):
    """Upgrade every installed OS package from the repositories the image points at.

    A remediation step: applied only to an operation the plan orders remediated. The policy
    must run `rewritePackageSources` first (enforced at validation), so those repositories are
    the internal mirror. `epoch` comes with the order and is written into the RUN text, so the
    layer cache cannot serve a previous upgrade.
    """

    name = "upgradePackages"
    params_model = _UpgradePackagesParams
    policy_params_model = _UpgradePackagesPolicyParams

    def fragment(
        self, params: _UpgradePackagesParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        apt = "; ".join(
            (
                "export DEBIAN_FRONTEND=noninteractive",
                # Official Debian/Ubuntu images delete downloaded .deb files after each
                # install, which would empty the shared cache mount. Set that aside for the
                # upgrade and put it back, so the image keeps its own apt configuration.
                f"if [ -f {_DOCKER_CLEAN} ]; then mv {_DOCKER_CLEAN} {_DOCKER_CLEAN_ASIDE}; fi",
                f"echo 'Binary::apt::APT::Keep-Downloaded-Packages \"true\";' > {_KEEP_CACHE}",
                # `apt-get update` exits 0 when a repository cannot be reached, and the
                # upgrade then finds nothing to do: the build would succeed with nothing
                # upgraded. Error-Mode=any makes any fetch failure fatal. Some older apt
                # releases ignore the option (Debian 10's does), so also start from no index
                # and require one afterwards.
                "rm -rf /var/lib/apt/lists/*",
                "apt-get -o APT::Update::Error-Mode=any update",
                "ls /var/lib/apt/lists/*Release >/dev/null 2>&1 || "
                '{ echo "upgradePackages: no package index fetched" >&2; exit 1; }',
                # Ubuntu holds some fixes back as phased updates; a repair must not skip them.
                # The option is ignored on Debian.
                "apt-get -o APT::Get::Always-Include-Phased-Updates=true -y upgrade",
                f"rm -f {_KEEP_CACHE}",
                f"if [ -f {_DOCKER_CLEAN_ASIDE} ]; then "
                f"mv {_DOCKER_CLEAN_ASIDE} {_DOCKER_CLEAN}; fi",
                "rm -rf /var/lib/apt/lists/*",
            )
        )
        run = (
            "RUN --mount=type=cache,target=/var/cache/apt,sharing=locked set -eux; "
            f': "knock-upgrade-epoch={params.epoch}"; '
            f"if command -v apt-get >/dev/null 2>&1; then {apt}; "
            "elif command -v apk >/dev/null 2>&1; then apk upgrade --no-cache; "
            # Closed vocabulary: an image this step cannot upgrade fails the build, so the
            # signed lineage never claims an upgrade that did not happen.
            'else echo "upgradePackages: no apt-get or apk in image" >&2; exit 1; fi'
        )
        return Fragment(instructions=(run,))


class _DropSetuidParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DropSetuid(TransformStepCompiler[_DropSetuidParams]):
    """Clear the setuid and setgid bits on every regular file of the root filesystem."""

    name = "dropSetuid"
    params_model = _DropSetuidParams

    def fragment(
        self, params: _DropSetuidParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        # -xdev keeps it off BuildKit's own mounts; ug-s touches no other bit.
        return Fragment(
            instructions=("RUN find / -xdev -type f -perm /6000 -exec chmod ug-s {} +",)
        )


_DURATION = r"^[0-9]+(ms|s|m|h)$"


def _no_newline(values: list[str]) -> list[str]:
    # The exec form is JSON-encoded, so a newline would survive quoting; refuse it anyway:
    # nothing with a newline belongs in an image config.
    if any("\n" in v for v in values):
        raise ValueError("a command element must not contain a newline")
    return values


class _SetHealthcheckParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command: list[str] = Field(min_length=1)
    interval: str | None = Field(default=None, pattern=_DURATION)
    timeout: str | None = Field(default=None, pattern=_DURATION)
    retries: int | None = Field(default=None, ge=1)

    _command_lines = field_validator("command")(_no_newline)


class SetHealthcheck(TransformStepCompiler[_SetHealthcheckParams]):
    """Declare an exec-form HEALTHCHECK: config only, no layer."""

    name = "setHealthcheck"
    params_model = _SetHealthcheckParams

    def fragment(
        self, params: _SetHealthcheckParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        opts = [
            f"--{k}={v}"
            for k, v in (
                ("interval", params.interval),
                ("timeout", params.timeout),
                ("retries", params.retries),
            )
            if v is not None
        ]
        line = " ".join(["HEALTHCHECK", *opts, "CMD", json.dumps(params.command)])
        return Fragment(instructions=(line,))


# A conservative subset of the OCI annotation-key grammar: lower-case dotted/dashed words.
_LABEL_KEY = re.compile(r"^[a-z0-9]+([._-][a-z0-9]+)*$")

# The keys knock stamps (domain/stamp.py): a policy must not contradict the provenance.
# `image.source` is not one of them for an image: see `_is_template_key`.
STAMPED_LABEL_KEYS = frozenset(
    {
        "org.opencontainers.image.revision",
        "org.opencontainers.image.base.name",
        "org.opencontainers.image.base.digest",
        "org.opencontainers.image.created",
    }
)


def _declared_elsewhere(key: str) -> str | None:
    """Where a policy declares `key` instead: as a config label, regis and scanners would read
    it as the producer's word, not the operator's."""
    if key == OCI_SOURCE:
        return "`spec.template.metadata.annotations`"
    if f"{key}.".startswith(f"{REGIS_NAMESPACE}."):
        return "`spec.declarations.analyzers`"
    return None


class _SetLabelsParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    labels: dict[str, str] = Field(min_length=1)

    @field_validator("labels")
    @classmethod
    def _keys_and_values(cls, labels: dict[str, str]) -> dict[str, str]:
        for key, value in labels.items():
            if key in STAMPED_LABEL_KEYS:
                raise ValueError(f"label {key!r} is stamped by knock and cannot be set by a policy")
            if (where := _declared_elsewhere(key)) is not None:
                raise ValueError(
                    f"label {key!r} would be read as the image producer's: declare it in "
                    f"{where} instead"
                )
            if not _LABEL_KEY.match(key):
                raise ValueError(f"label key {key!r} is not a lower-case dotted name")
            if "\n" in value:
                raise ValueError(f"label {key!r}: the value must not contain a newline")
        return labels


class SetLabels(TransformStepCompiler[_SetLabelsParams]):
    """Declare config labels, except the ones knock stamps or a template declares."""

    name = "setLabels"
    params_model = _SetLabelsParams

    def fragment(
        self, params: _SetLabelsParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        # Sorted, so the same map always renders (and versions) the same.
        pairs = " ".join(
            f"{json.dumps(k)}={json.dumps(v)}" for k, v in sorted(params.labels.items())
        )
        return Fragment(instructions=(f"LABEL {pairs}",))


class _SetUserParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user: str

    @field_validator("user")
    @classmethod
    def _non_root_and_safe(cls, user: str) -> str:
        if user in ROOT_EQUIVALENT:
            raise ValueError(f"user {user!r} is root-equivalent; setUser exists to leave root")
        if not SAFE_USER.fullmatch(user):
            raise ValueError(f"user {user[:80]!r} is not a plain name or uid[:gid]")
        return user


class SetUser(TransformStepCompiler[_SetUserParams]):
    """Run the rebuilt image as `user` instead of the user its source declared.

    Behavior-altering: the last step of its list (enforced at validation), so every other
    transform instruction still runs as root, and `render` lets it replace the restore of
    the source user.
    """

    name = "setUser"
    params_model = _SetUserParams
    alters_behavior = True

    def fragment(self, params: _SetUserParams, resources: tuple[ResolvedResource, ...]) -> Fragment:
        return Fragment(instructions=(f"USER {params.user}",))


# Interpolated into a RUN instruction, so a trust boundary: the Debian and Alpine package-name
# alphabets, nothing a shell would read.
_PACKAGE_NAME = r"^[a-z0-9][a-z0-9+._-]{0,127}$"


class _RemovePackagesParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    packages: list[str] = Field(min_length=1)

    @field_validator("packages")
    @classmethod
    def _names(cls, packages: list[str]) -> list[str]:
        for name in packages:
            if not re.match(_PACKAGE_NAME, name):
                raise ValueError(f"package name {name[:80]!r} is not a lower-case package name")
        return packages


class RemovePackages(TransformStepCompiler[_RemovePackagesParams]):
    """Purge exactly the named OS packages through apt or apk, and nothing else.

    Behavior-altering. Fails loudly when a name is not installed, when the removal would
    drag a package that is not named (a reverse dependency: the simulated removal is
    checked first), or when the image has neither apt-get nor apk. Needs no repository.
    """

    name = "removePackages"
    params_model = _RemovePackagesParams
    alters_behavior = True

    def fragment(
        self, params: _RemovePackagesParams, resources: tuple[ResolvedResource, ...]
    ) -> Fragment:
        names = " ".join(params.packages)
        only_named = " ".join(f"-e {n}" for n in params.packages)
        not_installed = '|| { echo "removePackages: $p is not installed" >&2; exit 1; }; done; '
        drags = (
            f'if [ -n "$extra" ]; then echo "removePackages: removing {names} would also remove:" '
            '"$extra" >&2; exit 1; fi; '
        )
        apt = (
            f"for p in {names}; do "
            "dpkg-query -W -f='${Status}' \"$p\" 2>/dev/null | grep -qx 'install ok installed' "
            + not_installed
            + f"extra=$(apt-get -s purge {names} | awk '/^(Purg|Remv) /{{print $2}}' "
            f"| grep -vx {only_named} || true); "
            + drags
            + f"DEBIAN_FRONTEND=noninteractive apt-get -y purge {names}"
        )
        # apk purges orphaned dependencies with the package (the simulate lists them), and
        # silently KEEPS, exit 0, a package something still requires: the simulate is the
        # oracle both ways, and a named package it would not purge fails the build.
        apk = (
            f"for p in {names}; do "
            'apk info -e "$p" >/dev/null 2>&1 '
            + not_installed
            + f"purged=$(apk del -s {names} 2>/dev/null | awk '/Purging /{{print $3}}'); "
            f"extra=$(echo \"$purged\" | grep -vx {only_named} -e '' || true); "
            + drags
            + f"for p in {names}; do "
            'echo "$purged" | grep -qx "$p" '
            '|| { echo "removePackages: $p would not be removed:" '
            "\"$(apk info -r \"$p\" 2>/dev/null | awk 'NR>1 && NF' | tr '\\n' ' ')\" >&2; "
            "exit 1; }; done; " + f"apk del {names}"
        )
        run = (
            "RUN set -eu; "
            f"if command -v apt-get >/dev/null 2>&1; then {apt}; "
            f"elif command -v apk >/dev/null 2>&1; then {apk}; "
            'else echo "removePackages: no apt-get or apk in image" >&2; exit 1; fi'
        )
        return Fragment(instructions=(run,))
