from typing import Any

import pytest

from knock.domain.mirror_policy import TransformStep
from knock.domain.transforms.render import validate_transform_steps
from knock.errors import PolicyValidationError


def _step(name: str, params: dict[str, Any]) -> TransformStep:
    return TransformStep(name=name, params=params)


def test_accepts_the_three_known_steps() -> None:
    validate_transform_steps(
        [
            _step("injectCA", {"certs": ["corp", "partner"]}),
            _step("rewritePackageSources", {"mirror": "corp"}),
            _step("setTimezone", {"zone": "Europe/Paris"}),
        ]
    )


def test_empty_is_valid() -> None:
    validate_transform_steps([])


def test_rejects_unknown_step_name() -> None:
    with pytest.raises(PolicyValidationError, match="unknown transform step 'enableFips'"):
        validate_transform_steps([_step("enableFips", {})])


def test_rejects_injectca_not_a_list() -> None:
    with pytest.raises(PolicyValidationError, match="injectCA"):
        validate_transform_steps([_step("injectCA", {"certs": "corp"})])


def test_rejects_injectca_empty_list() -> None:
    with pytest.raises(PolicyValidationError, match="injectCA"):
        validate_transform_steps([_step("injectCA", {"certs": []})])


def test_rejects_injectca_unknown_param() -> None:
    with pytest.raises(PolicyValidationError, match="injectCA"):
        validate_transform_steps([_step("injectCA", {"certz": ["corp"]})])


def test_rejects_rewrite_non_string_mirror() -> None:
    with pytest.raises(PolicyValidationError, match="rewritePackageSources"):
        validate_transform_steps([_step("rewritePackageSources", {"mirror": ["corp"]})])


def test_rejects_set_timezone_missing_zone() -> None:
    with pytest.raises(PolicyValidationError, match="setTimezone"):
        validate_transform_steps([_step("setTimezone", {})])


_REWRITE = ("rewritePackageSources", {"mirror": "corp"})
_UPGRADE = ("upgradePackages", {})


def _remediate(*steps: TransformStep, after: tuple[TransformStep, ...] = ()) -> None:
    validate_transform_steps(list(steps), role="remediate", preceding=after)


def test_accepts_upgrade_after_rewrite_in_the_remediation() -> None:
    _remediate(_step(*_REWRITE), _step(*_UPGRADE))


def test_accepts_upgrade_when_the_transform_rewrites_the_sources() -> None:
    _remediate(_step(*_UPGRADE), after=(_step(*_REWRITE), _step("setTimezone", {"zone": "UTC"})))


def test_rejects_upgrade_before_rewrite() -> None:
    # Upgrading first would fetch from the image's public repositories, not the mirror.
    with pytest.raises(PolicyValidationError) as e:
        _remediate(_step(*_UPGRADE), _step(*_REWRITE))
    assert "upgradePackages" in str(e.value) and "rewritePackageSources" in str(e.value)


def test_rejects_upgrade_without_rewrite() -> None:
    with pytest.raises(PolicyValidationError) as e:
        _remediate(_step(*_UPGRADE), after=(_step("injectCA", {"certs": ["corp"]}),))
    assert "upgradePackages" in str(e.value) and "rewritePackageSources" in str(e.value)


def test_rejects_a_second_upgrade_placed_before_the_rewrite() -> None:
    with pytest.raises(PolicyValidationError, match="rewritePackageSources"):
        _remediate(_step(*_UPGRADE), _step(*_REWRITE), _step(*_UPGRADE))


def test_upgrade_under_transform_points_to_remediate() -> None:
    with pytest.raises(PolicyValidationError, match="remediate:"):
        validate_transform_steps([_step(*_REWRITE), _step(*_UPGRADE)])


def test_rejects_a_transform_step_under_remediate() -> None:
    with pytest.raises(PolicyValidationError, match="not allowed under `remediate:`"):
        _remediate(_step("setTimezone", {"zone": "UTC"}))


def test_rejects_the_former_epoch_and_names_the_order() -> None:
    with pytest.raises(PolicyValidationError, match="remediation order"):
        _remediate(_step(*_REWRITE), _step("upgradePackages", {"epoch": "2026-10-10"}))


def test_rejects_any_other_upgrade_param() -> None:
    with pytest.raises(PolicyValidationError, match="upgradePackages"):
        _remediate(_step(*_REWRITE), _step("upgradePackages", {"force": True}))


# --- hardening steps (hardening-steps change) ---


def test_accepts_the_hardening_steps_under_transform() -> None:
    validate_transform_steps(
        [
            _step("dropSetuid", {}),
            _step("setHealthcheck", {"command": ["redis-cli", "ping"], "interval": "30s"}),
            _step("setLabels", {"labels": {"org.opencontainers.image.title": "redis"}}),
        ]
    )


def test_rejects_any_drop_setuid_parameter() -> None:
    with pytest.raises(PolicyValidationError, match="dropSetuid"):
        validate_transform_steps([_step("dropSetuid", {"paths": ["/usr/bin"]})])


@pytest.mark.parametrize(
    "params",
    [
        {"command": ["redis-cli", "ping\n"]},
        {"command": []},
        {"command": ["x"], "interval": "30"},
        {"command": ["x"], "timeout": "5 s"},
        {"command": ["x"], "retries": 0},
    ],
)
def test_rejects_malformed_healthcheck(params: dict[str, Any]) -> None:
    with pytest.raises(PolicyValidationError, match="setHealthcheck"):
        validate_transform_steps([_step("setHealthcheck", params)])


@pytest.mark.parametrize(
    "key",
    [
        "org.opencontainers.image.revision",
        "org.opencontainers.image.base.name",
        "org.opencontainers.image.base.digest",
        "org.opencontainers.image.created",
    ],
)
def test_rejects_a_label_key_knock_stamps(key: str) -> None:
    with pytest.raises(PolicyValidationError) as e:
        validate_transform_steps([_step("setLabels", {"labels": {key: "x"}})])
    assert key in str(e.value)
    assert "stamped by knock" in str(e.value)


@pytest.mark.parametrize(
    ("key", "where"),
    [
        ("org.opencontainers.image.source", r"spec\.template\.metadata\.annotations"),
        ("io.regis", r"spec\.declarations\.analyzers"),
        ("io.regis.endoflife.product", r"spec\.declarations\.analyzers"),
    ],
)
def test_sends_an_operator_key_where_the_policy_declares_it(key: str, where: str) -> None:
    with pytest.raises(PolicyValidationError, match=where) as e:
        validate_transform_steps([_step("setLabels", {"labels": {key: "x"}})])
    assert key in str(e.value)
    assert "stamped by knock" not in str(e.value)


def test_accepts_a_label_that_only_looks_like_a_template_key() -> None:
    validate_transform_steps([_step("setLabels", {"labels": {"io.regisfoo": "x"}})])


@pytest.mark.parametrize(
    "labels",
    [{}, {"Title": "x"}, {"a..b": "x"}, {".a": "x"}, {"a b": "x"}, {"a": "x\ny"}],
)
def test_rejects_malformed_labels(labels: dict[str, str]) -> None:
    with pytest.raises(PolicyValidationError, match="setLabels"):
        validate_transform_steps([_step("setLabels", {"labels": labels})])


# --- behavior-altering steps (hardening-steps change) ---


@pytest.mark.parametrize("user", ["65532:65532", "app", "1000", "nobody:nogroup"])
def test_accepts_set_user_last(user: str) -> None:
    validate_transform_steps([_step("dropSetuid", {}), _step("setUser", {"user": user})])


@pytest.mark.parametrize("user", ["0", "root", "0:0", "root:root", "a b", "x\nRUN y", "", "x" * 65])
def test_rejects_a_root_equivalent_or_unsafe_user(user: str) -> None:
    with pytest.raises(PolicyValidationError, match="setUser"):
        validate_transform_steps([_step("setUser", {"user": user})])


def test_rejects_two_set_user_steps() -> None:
    with pytest.raises(PolicyValidationError, match="setUser"):
        validate_transform_steps([_step("setUser", {"user": "a"}), _step("setUser", {"user": "b"})])


def test_rejects_set_user_that_is_not_last() -> None:
    with pytest.raises(PolicyValidationError, match="last step"):
        validate_transform_steps([_step("setUser", {"user": "app"}), _step("dropSetuid", {})])


@pytest.mark.parametrize("name", ["libssl3", "g++", "python3.11", "lib-foo_bar"])
def test_accepts_package_names(name: str) -> None:
    validate_transform_steps([_step("removePackages", {"packages": [name]})])


@pytest.mark.parametrize("name", ["curl;id", "a b", "Curl", "x" * 129, "", "-curl"])
def test_rejects_a_package_name_outside_the_alphabet(name: str) -> None:
    with pytest.raises(PolicyValidationError, match="removePackages"):
        validate_transform_steps([_step("removePackages", {"packages": [name]})])


def test_rejects_an_empty_package_list() -> None:
    with pytest.raises(PolicyValidationError, match="removePackages"):
        validate_transform_steps([_step("removePackages", {"packages": []})])


# --- setUser under remediate (utilisateur-reparable change) ---

_SET_USER = ("setUser", {"user": "65534:65534"})


def test_accepts_set_user_last_in_the_remediation() -> None:
    _remediate(_step(*_REWRITE), _step(*_UPGRADE), _step(*_SET_USER))


def test_rejects_a_step_after_set_user_in_the_remediation() -> None:
    with pytest.raises(PolicyValidationError, match="transform, then remediation"):
        _remediate(_step(*_REWRITE), _step(*_SET_USER), _step(*_UPGRADE))


def test_rejects_set_user_in_both_the_transform_and_the_remediation() -> None:
    with pytest.raises(PolicyValidationError, match="setUser"):
        _remediate(_step(*_SET_USER), after=(_step(*_REWRITE), _step(*_SET_USER)))
