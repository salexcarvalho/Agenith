from agenith.ai.infrastructure.encryption import CredentialCipher, mask

_KEY = "WMN9QxatbmH1nnSqSeujCQMaXQww4JZwhdscfFgSypE="


class TestCredentialCipher:
    def test_encrypt_decrypt_round_trip(self):
        cipher = CredentialCipher(_KEY)
        plaintext = "sk-abcdefghijklmnopqrstuvwxyz"
        ciphertext = cipher.encrypt(plaintext)
        assert ciphertext != plaintext.encode()
        assert cipher.decrypt(ciphertext) == plaintext

    def test_masked_display_never_contains_full_value(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz"
        masked = mask(secret)
        assert secret not in masked
        assert masked.endswith(secret[-4:])
        assert masked != secret

    def test_mask_short_value_fully_redacted(self):
        assert mask("abc") == "***"
