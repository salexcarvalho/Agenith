from agenith.ai.domain.provider_registry import is_supported_provider, validate_key_format

VALID_KEYS = {
    "openai": "sk-" + "a" * 30,
    "anthropic": "sk-ant-" + "a" * 30,
    "google": "AIza" + "a" * 35,
    "nvidia": "nvapi-" + "a" * 30,
}


class TestProviderRegistry:
    def test_all_four_providers_supported(self):
        for provider in ("openai", "anthropic", "google", "nvidia"):
            assert is_supported_provider(provider)

    def test_unknown_provider_not_supported(self):
        assert not is_supported_provider("azure_openai")

    def test_valid_formats_accepted(self):
        for provider, key in VALID_KEYS.items():
            assert validate_key_format(provider, key), provider

    def test_malformed_formats_rejected(self):
        assert not validate_key_format("openai", "not-a-key")
        assert not validate_key_format("anthropic", "sk-abcdefghijklmnop")  # missing ant- infix
        assert not validate_key_format("google", "wrong-prefix")
        assert not validate_key_format("nvidia", "abc")

    def test_unknown_provider_format_rejected(self):
        assert not validate_key_format("azure_openai", VALID_KEYS["openai"])
