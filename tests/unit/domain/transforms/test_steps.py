import shutil
import subprocess

import pytest

from knock.domain.transforms.base import ContextFile, Fragment, ResolvedResource, ResourceRef
from knock.domain.transforms.steps import (
    InjectCA,
    RewritePackageSources,
    SetTimezone,
    UpgradePackages,
)


def _cert(name: str, content: str) -> ResolvedResource:
    return ResolvedResource(kind="caCert", name=name, filename=f"{name}.crt", content=content)


def test_inject_ca_resource_refs_one_per_cert() -> None:
    p = InjectCA.params_model(certs=["corp", "partner"])
    assert InjectCA().resource_refs(p) == (
        ResourceRef("caCert", "corp"),
        ResourceRef("caCert", "partner"),
    )


def test_inject_ca_fragment_copies_and_updates_trust_store() -> None:
    p = InjectCA.params_model(certs=["corp", "partner"])
    resources = (_cert("corp", "PEM1"), _cert("partner", "PEM2"))
    frag = InjectCA().fragment(p, resources)
    assert frag == Fragment(
        instructions=(
            "COPY corp.crt partner.crt /usr/local/share/ca-certificates/",
            "RUN update-ca-certificates",
        ),
        context_files=(
            ContextFile(path="corp.crt", content="PEM1"),
            ContextFile(path="partner.crt", content="PEM2"),
        ),
    )


def _mirror(
    apt: str | None = None,
    apk: str | None = None,
    apt_strip_path: str | None = None,
    apk_strip_path: str | None = None,
) -> ResolvedResource:
    return ResolvedResource(
        kind="packageMirror",
        name="corp",
        apt=apt,
        apk=apk,
        apt_strip_path=apt_strip_path,
        apk_strip_path=apk_strip_path,
    )


def _sed_expression(run: str, target: str) -> str:
    """The sed expression the RUN line applies to `target`."""
    marker = "sed -ri '"
    for part in run.split("; "):
        if part.endswith(f"{target}; fi") or part.endswith(target):
            start = part.index(marker) + len(marker)
            return part[start : part.index("'", start)]
    raise AssertionError(f"no sed on {target} in {run!r}")


def _apply(expression: str, text: str) -> str:
    """Run the rendered sed expression on `text`, as the rebuild does."""
    if shutil.which("sed") is None:
        pytest.skip("sed not installed")
    # `-E` on stdin rather than the rendered `-ri`: BSD sed (macOS) reads `-i`'s next
    # argument as a backup suffix; the expression is the same.
    out = subprocess.run(
        ["sed", "-E", expression], input=text.encode(), capture_output=True, check=True
    )
    return out.stdout.decode()


def test_rewrite_resource_refs_one_mirror() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    assert RewritePackageSources().resource_refs(p) == (ResourceRef("packageMirror", "corp"),)


def test_rewrite_fragment_apt_and_apk() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    frag = RewritePackageSources().fragment(p, (_mirror(apt="https://m", apk="https://m"),))
    assert frag.context_files == ()
    (run,) = frag.instructions
    assert run.startswith("RUN set -eux; ")
    assert "/etc/apt/sources.list" in run
    assert "/etc/apt/sources.list.d/*.list" in run
    assert "/etc/apt/sources.list.d/*.sources" in run  # deb822 (Debian 12 / Ubuntu 24.04+)
    assert "/etc/apk/repositories" in run
    assert "s#https?://[^/]+#https://m#g" in run


def test_rewrite_fragment_deb822_uses_same_host_swap() -> None:
    # deb822 .sources carries the host in a plain `URIs:` URL, so the SAME host-swap sed
    # applies; it must be guarded like the *.list rewrite and reuse the apt mirror value.
    p = RewritePackageSources.params_model(mirror="corp")
    frag = RewritePackageSources().fragment(p, (_mirror(apt="https://m"),))
    (run,) = frag.instructions
    assert "ls /etc/apt/sources.list.d/*.sources" in run
    assert "sed -ri 's#https?://[^/]+#https://m#g' /etc/apt/sources.list.d/*.sources" in run


def test_rewrite_fragment_apt_only_omits_apk() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    frag = RewritePackageSources().fragment(p, (_mirror(apt="https://m"),))
    (run,) = frag.instructions
    assert "/etc/apt/sources.list" in run
    assert "/etc/apk/repositories" not in run


def test_rewrite_apk_keeps_the_original_path_without_strip_path() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    (run,) = RewritePackageSources().fragment(p, (_mirror(apk="http://m.example/os"),)).instructions
    out = _apply(
        _sed_expression(run, "/etc/apk/repositories"),
        "https://dl-cdn.alpinelinux.org/alpine/v3.23/main\n",
    )
    assert out == "http://m.example/os/alpine/v3.23/main\n"


def test_rewrite_apk_strips_the_path_a_root_mirror_does_not_serve() -> None:
    # Regression for #375: a mirror serving `v3.23/main` at its root got
    # `<mirror>/alpine/v3.23/main` and `apk upgrade` failed on a 404.
    p = RewritePackageSources.params_model(mirror="corp")
    resources = (_mirror(apk="http://m.example/os/alpine", apk_strip_path="/alpine"),)
    (run,) = RewritePackageSources().fragment(p, resources).instructions
    out = _apply(
        _sed_expression(run, "/etc/apk/repositories"),
        "https://dl-cdn.alpinelinux.org/alpine/v3.23/main\n"
        "https://dl-cdn.alpinelinux.org/alpine/v3.23/community\n"
        "https://other.example/alpinex/edge/testing\n",
    )
    assert out == (
        "http://m.example/os/alpine/v3.23/main\n"
        "http://m.example/os/alpine/v3.23/community\n"
        # a path that does not start with the strip path keeps it
        "http://m.example/os/alpine/alpinex/edge/testing\n"
    )


def test_rewrite_apt_strip_path_applies_to_every_apt_file() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    resources = (_mirror(apt="https://m.example/ubuntu-mirror", apt_strip_path="/ubuntu"),)
    (run,) = RewritePackageSources().fragment(p, resources).instructions
    for target in (
        "/etc/apt/sources.list",
        "/etc/apt/sources.list.d/*.list",
        "/etc/apt/sources.list.d/*.sources",
    ):
        out = _apply(
            _sed_expression(run, target),
            "deb http://archive.ubuntu.com/ubuntu noble main\n"
            "URIs: http://security.ubuntu.com/ubuntu/\n",
        )
        assert out == (
            "deb https://m.example/ubuntu-mirror noble main\n"
            "URIs: https://m.example/ubuntu-mirror/\n"
        )


def test_rewrite_strip_path_escapes_its_dots() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    resources = (_mirror(apk="https://m", apk_strip_path="/a.b"),)
    (run,) = RewritePackageSources().fragment(p, resources).instructions
    assert _sed_expression(run, "/etc/apk/repositories") == (
        "s#https?://[^/[:space:]]+(/a\\.b)?([/[:space:]]|$)#https://m\\2#g"
    )


def test_rewrite_strip_path_of_one_manager_leaves_the_other_alone() -> None:
    p = RewritePackageSources.params_model(mirror="corp")
    resources = (_mirror(apt="https://m", apk="https://m", apk_strip_path="/alpine"),)
    (run,) = RewritePackageSources().fragment(p, resources).instructions
    assert _sed_expression(run, "/etc/apt/sources.list") == "s#https?://[^/]+#https://m#g"


def test_set_timezone_has_no_resource_refs() -> None:
    p = SetTimezone.params_model(zone="Europe/Paris")
    assert SetTimezone().resource_refs(p) == ()


def test_set_timezone_fragment_is_pure_no_context() -> None:
    p = SetTimezone.params_model(zone="Europe/Paris")
    frag = SetTimezone().fragment(p, ())
    assert frag.context_files == ()
    assert frag.instructions == (
        "RUN ln -snf /usr/share/zoneinfo/Europe/Paris /etc/localtime "
        "&& echo Europe/Paris > /etc/timezone",
        "ENV TZ=Europe/Paris",
    )


def _upgrade_run(epoch: str = "2026-10-10") -> str:
    p = UpgradePackages.params_model(epoch=epoch)
    frag = UpgradePackages().fragment(p, ())
    assert frag.context_files == ()
    (run,) = frag.instructions  # one RUN: update and upgrade must share a layer
    return run


def test_upgrade_packages_needs_no_resources() -> None:
    p = UpgradePackages.params_model(epoch="2026-10-10")
    assert UpgradePackages().resource_refs(p) == ()


def test_upgrade_packages_is_one_run_with_the_epoch_marker() -> None:
    run = _upgrade_run("2026-10-10")
    assert run.startswith(
        "RUN --mount=type=cache,target=/var/cache/apt,sharing=locked set -eux; "
        ': "knock-upgrade-epoch=2026-10-10"; '
    )
    # A new epoch must change the instruction text, or BuildKit serves the cached layer.
    assert _upgrade_run("2026-10-11") != run


def test_upgrade_packages_apt_branch() -> None:
    run = _upgrade_run()
    apt = run[run.index("if command -v apt-get") : run.index("elif command -v apk")]
    assert "export DEBIAN_FRONTEND=noninteractive" in apt
    assert "apt-get -o APT::Get::Always-Include-Phased-Updates=true -y upgrade" in apt
    assert apt.rstrip("; ").endswith("rm -rf /var/lib/apt/lists/*")
    # docker-clean would empty the cache mount: set aside for the upgrade, restored after it.
    aside = apt.index("mv /etc/apt/apt.conf.d/docker-clean /tmp/knock-docker-clean")
    upgrade = apt.index("-y upgrade")
    restore = apt.index("mv /tmp/knock-docker-clean /etc/apt/apt.conf.d/docker-clean")
    assert aside < upgrade < restore
    # The keep-cache snippet is knock's, and does not survive into the image.
    added = apt.index("> /etc/apt/apt.conf.d/knock-keep-cache")
    removed = apt.index("rm -f /etc/apt/apt.conf.d/knock-keep-cache")
    assert added < upgrade < removed


def test_upgrade_packages_fails_when_the_package_index_cannot_be_fetched() -> None:
    run = _upgrade_run()
    apt = run[run.index("if command -v apt-get") : run.index("elif command -v apk")]
    # By default `apt-get update` exits 0 when a repository cannot be reached: the upgrade
    # then finds nothing to do and the build succeeds without upgrading anything.
    update = apt.index("apt-get -o APT::Update::Error-Mode=any update")
    # Debian 10's apt ignores that option: start from no index, require one afterwards.
    wipe = apt.index("rm -rf /var/lib/apt/lists/*")
    guard = apt.index(
        "ls /var/lib/apt/lists/*Release >/dev/null 2>&1 || "
        '{ echo "upgradePackages: no package index fetched" >&2; exit 1; }'
    )
    upgrade = apt.index("-y upgrade")
    assert wipe < update < guard < upgrade


def test_upgrade_packages_apk_branch() -> None:
    run = _upgrade_run()
    apk = run[run.index("elif command -v apk") : run.index("else ")]
    assert "apk upgrade --no-cache" in apk


def test_upgrade_packages_fails_loudly_without_a_package_manager() -> None:
    run = _upgrade_run()
    assert run.endswith('else echo "upgradePackages: no apt-get or apk in image" >&2; exit 1; fi')


def test_upgrade_packages_never_emits_a_syntax_directive() -> None:
    # A `# syntax=` line would make buildkitd pull the frontend image from a public registry.
    assert "syntax=" not in _upgrade_run()


# --- hardening steps (hardening-steps change) ---


def test_drop_setuid_clears_the_bits_without_crossing_mounts() -> None:
    from knock.domain.transforms.steps import DropSetuid

    frag = DropSetuid().fragment(DropSetuid.params_model(), ())
    assert frag == Fragment(
        instructions=("RUN find / -xdev -type f -perm /6000 -exec chmod ug-s {} +",)
    )
    assert DropSetuid().resource_refs(DropSetuid.params_model()) == ()


def test_set_healthcheck_minimal_is_exec_form_json() -> None:
    from knock.domain.transforms.steps import SetHealthcheck

    p = SetHealthcheck.params_model(command=["redis-cli", "ping"])
    frag = SetHealthcheck().fragment(p, ())
    assert frag == Fragment(instructions=('HEALTHCHECK CMD ["redis-cli", "ping"]',))


def test_set_healthcheck_full_params_in_a_fixed_order() -> None:
    from knock.domain.transforms.steps import SetHealthcheck

    p = SetHealthcheck.params_model(
        command=["sh", "-c", 'curl -f "http://localhost/"'], interval="30s", timeout="5s", retries=3
    )
    (line,) = SetHealthcheck().fragment(p, ()).instructions
    assert line == (
        "HEALTHCHECK --interval=30s --timeout=5s --retries=3 "
        'CMD ["sh", "-c", "curl -f \\"http://localhost/\\""]'
    )


def test_set_labels_is_one_label_with_sorted_json_encoded_pairs() -> None:
    from knock.domain.transforms.steps import SetLabels

    p = SetLabels.params_model(
        labels={
            "org.opencontainers.image.title": "redis",
            "org.opencontainers.image.description": 'in-memory "store"',
        }
    )
    (line,) = SetLabels().fragment(p, ()).instructions
    assert line == (
        'LABEL "org.opencontainers.image.description"="in-memory \\"store\\"" '
        '"org.opencontainers.image.title"="redis"'
    )


# --- behavior-altering steps (hardening-steps change) ---


def test_set_user_is_behavior_altering_and_renders_one_user_line() -> None:
    from knock.domain.transforms.steps import SetUser

    assert SetUser.alters_behavior is True
    p = SetUser.params_model(user="65532:65532")
    assert SetUser().fragment(p, ()) == Fragment(instructions=("USER 65532:65532",))


_REMOVE_RUN = (
    "RUN set -eu; "
    "if command -v apt-get >/dev/null 2>&1; then "
    "for p in curl wget; do "
    "dpkg-query -W -f='${Status}' \"$p\" 2>/dev/null | grep -qx 'install ok installed' "
    '|| { echo "removePackages: $p is not installed" >&2; exit 1; }; done; '
    "extra=$(apt-get -s purge curl wget | awk '/^(Purg|Remv) /{print $2}' "
    "| grep -vx -e curl -e wget || true); "
    'if [ -n "$extra" ]; then echo "removePackages: removing curl wget would also remove:" '
    '"$extra" >&2; exit 1; fi; '
    "DEBIAN_FRONTEND=noninteractive apt-get -y purge curl wget; "
    "elif command -v apk >/dev/null 2>&1; then "
    "for p in curl wget; do "
    'apk info -e "$p" >/dev/null 2>&1 '
    '|| { echo "removePackages: $p is not installed" >&2; exit 1; }; done; '
    "purged=$(apk del -s curl wget 2>/dev/null | awk '/Purging /{print $3}'); "
    "extra=$(echo \"$purged\" | grep -vx -e curl -e wget -e '' || true); "
    'if [ -n "$extra" ]; then echo "removePackages: removing curl wget would also remove:" '
    '"$extra" >&2; exit 1; fi; '
    "for p in curl wget; do "
    'echo "$purged" | grep -qx "$p" '
    '|| { echo "removePackages: $p would not be removed:" '
    "\"$(apk info -r \"$p\" 2>/dev/null | awk 'NR>1 && NF' | tr '\\n' ' ')\" >&2; exit 1; }; done; "
    "apk del curl wget; "
    'else echo "removePackages: no apt-get or apk in image" >&2; exit 1; fi'
)


def test_remove_packages_is_behavior_altering_and_one_guarded_run() -> None:
    from knock.domain.transforms.steps import RemovePackages

    assert RemovePackages.alters_behavior is True
    p = RemovePackages.params_model(packages=["curl", "wget"])
    assert RemovePackages().fragment(p, ()) == Fragment(instructions=(_REMOVE_RUN,))
