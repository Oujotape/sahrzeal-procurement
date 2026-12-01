from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SECRET = "x" * 40


class TestPasswords:
    def test_hash_and_verify_roundtrip(self):
        stored = hash_password("minha-senha")
        assert verify_password("minha-senha", stored)

    def test_wrong_password_is_rejected(self):
        stored = hash_password("minha-senha")
        assert not verify_password("outra-senha", stored)

    def test_hash_does_not_contain_plain_password(self):
        assert "minha-senha" not in hash_password("minha-senha")

    def test_same_password_generates_different_hashes(self):
        assert hash_password("abc") != hash_password("abc")

    @pytest.mark.parametrize(
        "malformed",
        ["", "texto-qualquer", "scrypt$1$2", "bcrypt$a$b$c$d$e", "scrypt$x$y$z$!!$!!"],
    )
    def test_malformed_hash_returns_false_instead_of_raising(self, malformed):
        assert verify_password("qualquer", malformed) is False

    def test_unicode_password(self):
        stored = hash_password("sênha-açaí-🔐")
        assert verify_password("sênha-açaí-🔐", stored)
        assert not verify_password("senha-acai", stored)


class TestTokens:
    def test_roundtrip_returns_subject(self):
        token = create_access_token("42", SECRET, expires_minutes=5)
        assert decode_access_token(token, SECRET)["sub"] == "42"

    def test_extra_claims_cannot_override_subject(self):
        token = create_access_token("42", SECRET, 5, extra_claims={"sub": "1", "x": "y"})
        payload = decode_access_token(token, SECRET)
        assert payload["sub"] == "42"
        assert payload["x"] == "y"

    def test_expired_token_is_rejected(self):
        past = datetime.now(UTC) - timedelta(hours=2)
        token = create_access_token("42", SECRET, expires_minutes=1, now=past)
        with pytest.raises(TokenError):
            decode_access_token(token, SECRET)

    def test_wrong_secret_is_rejected(self):
        token = create_access_token("42", SECRET, 5)
        with pytest.raises(TokenError):
            decode_access_token(token, "y" * 40)

    def test_tampered_token_is_rejected(self):
        token = create_access_token("42", SECRET, 5)
        header, payload, signature = token.split(".")
        tampered = ".".join([header, payload + "A", signature])
        with pytest.raises(TokenError):
            decode_access_token(tampered, SECRET)

    def test_garbage_is_rejected(self):
        with pytest.raises(TokenError):
            decode_access_token("isto-nao-e-um-jwt", SECRET)

    def test_alg_none_token_is_rejected(self):
        payload = {"sub": "42", "exp": datetime.now(UTC) + timedelta(minutes=5)}
        unsigned = jwt.encode(payload, key="", algorithm="none")
        with pytest.raises(TokenError):
            decode_access_token(unsigned, SECRET)

    def test_token_without_expiration_is_rejected(self):
        token = jwt.encode({"sub": "42"}, SECRET, algorithm="HS256")
        with pytest.raises(TokenError):
            decode_access_token(token, SECRET)
