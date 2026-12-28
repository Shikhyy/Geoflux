from scripts.start_demo import demo_environment, research_registry_path


def test_demo_environment_connects_web_and_isolates_synthetic_runs(tmp_path):
    env = demo_environment(tmp_path, 8765, 3000)
    assert env["GEOFLUX_DATA_DIR"] == str(tmp_path / "data/demo")
    assert env["GEOFLUX_CONTEXT_FIXTURE"] == "1"
    assert env["NEXT_PUBLIC_GEOFLUX_API_BASE"] == "http://127.0.0.1:8765"
    assert env["GEOFLUX_REGISTRY"] == str(tmp_path / "reports/demo-runtime/research.sqlite")
    assert "http://127.0.0.1:3000" in env["GEOFLUX_CORS_ORIGINS"]


def test_live_context_keeps_prices_synthetic_and_enables_public_providers(tmp_path, monkeypatch):
    monkeypatch.delenv("FRED_API_KEY", raising=False)
    env = demo_environment(tmp_path, 8765, 3000, live_context=True)
    assert env["GEOFLUX_DATA_DIR"] == str(tmp_path / "data/demo")
    assert env["GEOFLUX_CONTEXT_FIXTURE"] == "0"
    assert set(env["GEOFLUX_CONTEXT_PROVIDERS"].split(",")) == {
        "gdelt",
        "worldbank",
        "cftc",
        "defillama",
        "polymarket",
    }
    monkeypatch.setenv("FRED_API_KEY", "test-only")
    assert "fred" in demo_environment(tmp_path, 8765, 3000, True)["GEOFLUX_CONTEXT_PROVIDERS"]


def test_research_data_disables_synthetic_context_fixtures(tmp_path):
    env = demo_environment(tmp_path, 8765, 3000, research_data=True)
    assert env["GEOFLUX_CONTEXT_FIXTURE"] == "0"
    assert "GEOFLUX_CONTEXT_PROVIDERS" not in env


def test_research_registry_is_scoped_to_strategy_config_fingerprint(tmp_path):
    config = tmp_path / "strategy.yaml"
    config.write_text("version: 1.1.0\n")
    first = research_registry_path(tmp_path, config)
    config.write_text("version: 1.2.0\n")
    second = research_registry_path(tmp_path, config)
    assert first != second
    assert first.parent.parent == tmp_path / "reports" / "research-runtime"
