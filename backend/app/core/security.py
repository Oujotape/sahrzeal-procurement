"""Hash de senhas e tokens JWT.

Funções puras (sem acesso a configuração ou banco) para serem fáceis de testar.

Decisão: o hash usa `scrypt` da biblioteca padrão do Python, um algoritmo de
derivação de chave com custo de memória aceito pela OWASP. Isso evita uma
dependência extra e mantém o formato do hash autodescritivo
(`scrypt$N$r$p$salt$hash`), o que permite aumentar o custo no futuro.
"""

import base64
import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_DKLEN = 32
_MAXMEM = 64 * 1024 * 1024


class TokenError(Exception):
    """Token sem validade: malformado, expirado ou com assinatura inválida."""


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_DKLEN,
        maxmem=_MAXMEM,
    )
    return "$".join(
        ["scrypt", str(_SCRYPT_N), str(_SCRYPT_R), str(_SCRYPT_P), _b64(salt), _b64(digest)]
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Compara em tempo constante. Hash malformado retorna False, nunca levanta erro."""
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        expected = _unb64(digest_b64)
        candidate = hashlib.scrypt(
            password.encode("utf-8"),
            salt=_unb64(salt_b64),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
            maxmem=_MAXMEM,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, expected)


def create_access_token(
    subject: str,
    secret: str,
    expires_minutes: int,
    algorithm: str = "HS256",
    extra_claims: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> str:
    issued_at = now or datetime.now(UTC)
    payload: dict[str, Any] = dict(extra_claims or {})
    payload.update(
        {
            "sub": subject,
            "iat": issued_at,
            "exp": issued_at + timedelta(minutes=expires_minutes),
        }
    )
    return jwt.encode(payload, secret, algorithm=algorithm)


def decode_access_token(token: str, secret: str, algorithm: str = "HS256") -> dict[str, Any]:
    # `algorithms` fixo impede ataques de troca de algoritmo (ex.: alg=none).
    try:
        return jwt.decode(
            token,
            secret,
            algorithms=[algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Token inválido ou expirado") from exc
