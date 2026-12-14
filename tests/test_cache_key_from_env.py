"""Cache keys resolved from the Buildkite job environment."""

import json

import pytest

from plugin_config import load_config

HOSTNAME_VAR = "BUILDKITE_AGENT_META_DATA_HOSTNAME"
HOSTNAME = "${BUILDKITE_AGENT_META_DATA_HOSTNAME}"


@pytest.fixture
def load_keys(tmp_path):
    def load(hostname=None, **options):
        env = {
            "BUILDKITE_PIPELINE_SLUG": "quasardb-devel-build",
            "BUILDKITE_JOB_ID": "test-job",
            "BUILDKITE_BRANCH": "feature",
            "BUILDKITE_PLUGIN_CONFIGURATION": json.dumps({"path": ".cache", **options}),
        }
        if hostname is not None:
            env[HOSTNAME_VAR] = hostname
        return load_config(env, tmp_path / "checkout", tmp_path / "plugin")

    return load


@pytest.mark.parametrize("hostname", ["mac-mini", "mac-studio"])
def test_primary_and_fallback_cache_identities_are_host_scoped(load_keys, hostname):
    config = load_keys(
        hostname,
        key=f"macos-debug-feature-{HOSTNAME}",
        **{"restore-key": f"macos-debug-master-{HOSTNAME}"},
    )
    assert config.identity.rsplit("/", 1)[-1] == f"key=macos-debug-feature-{hostname}"
    fallback = config.cache_prefix("", config.restore_key)
    assert fallback.rsplit("/", 1)[-1] == f"key=macos-debug-master-{hostname}"


@pytest.mark.parametrize("option", ["key", "restore-key"])
@pytest.mark.parametrize("hostname", [None, ""], ids=["missing", "empty"])
def test_hostname_is_required_by_either_key(load_keys, option, hostname):
    with pytest.raises(ValueError):
        load_keys(hostname, **{option: HOSTNAME})


@pytest.mark.parametrize("option", ["key", "restore-key"])
@pytest.mark.parametrize("placeholder", ["${unsupported}", "${BUILDKITE_BRANCH}"])
def test_unsupported_placeholders_are_rejected(load_keys, option, placeholder):
    with pytest.raises(ValueError):
        load_keys("mac-mini", **{option: f"{HOSTNAME}-{placeholder}"})


def test_literal_and_omitted_keys_keep_their_values(load_keys):
    config = load_keys(key="macos-debug-feature")
    assert config.key == "macos-debug-feature"
    assert config.restore_key is None
    assert load_keys().key is None


def test_hostname_is_substituted_once(load_keys):
    config = load_keys("${BUILDKITE_BRANCH}", key=f"build-{HOSTNAME}")
    assert config.key == "build-${BUILDKITE_BRANCH}"
