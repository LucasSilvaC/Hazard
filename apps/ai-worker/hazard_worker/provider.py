import http.client
import json
import os
import socket
from urllib.parse import urlparse


class ProviderError(Exception):
    def __init__(self, code, retryable=False, raw_content=None, usage=None):
        super().__init__(code)
        self.code = code
        self.retryable = retryable
        self.raw_content = raw_content
        self.usage = usage


class OllamaTransport:
    def __init__(self, base_url="http://localhost:11434", timeout_seconds=120):
        parsed = urlparse(base_url)
        loopback = (
            parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            and parsed.username is None and parsed.password is None and parsed.path in {"", "/"}
            and not (parsed.params or parsed.query or parsed.fragment)
        )
        docker_ollama = (
            base_url == "http://host.docker.internal:11434"
            and os.environ.get("HAZARD_ALLOW_DOCKER_OLLAMA") == "1"
        )
        if not (loopback or docker_ollama):
            raise ValueError("Ollama adapter requires an HTTP loopback endpoint or the opted-in Docker Desktop Ollama endpoint")
        if not 0 < timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be in (0, 600]")
        self.base_url = base_url
        self.host = "127.0.0.1" if parsed.hostname == "localhost" else parsed.hostname
        self.port = parsed.port or 11434
        self.timeout_seconds = timeout_seconds

    def request(self, path, payload=None):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout_seconds)
        try:
            body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            connection.request("GET" if payload is None else "POST", path, body,
                               {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ProviderError(f"http_{response.status}", response.status == 429 or response.status >= 500)
            encoded = response.read(8_388_609)
            if len(encoded) > 8_388_608:
                raise ProviderError("response_too_large")
            parsed = json.loads(encoded)
            if not isinstance(parsed, dict) or "error" in parsed:
                raise ProviderError("invalid_provider_response")
            return parsed
        except (socket.timeout, TimeoutError) as error:
            raise ProviderError("timeout", retryable=True) from error
        except (OSError, http.client.HTTPException) as error:
            raise ProviderError("connection_error", retryable=True) from error
        except (ValueError, UnicodeError) as error:
            raise ProviderError("invalid_provider_json") from error
        finally:
            connection.close()

    def describe(self, model, expected_digest=None):
        models = self.request("/api/tags").get("models", [])
        installed = next((entry for entry in models if entry.get("name") == model), None)
        if installed is None:
            raise ProviderError("model_not_installed")
        details = self.request("/api/show", {"model": model})
        if (installed.get("remote_model") or installed.get("remote_host")
                or details.get("remote_model") or details.get("remote_host") or "cloud" in model.lower()):
            raise ProviderError("remote_model_forbidden")
        digest = installed.get("digest", "")
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ProviderError("missing_model_digest")
        if expected_digest and digest != expected_digest:
            raise ProviderError("model_digest_mismatch")
        return {"provider": "ollama", "model": model, "digest": digest,
                "server_version": self.request("/api/version").get("version"),
                "details": installed.get("details", {})}

    def verify_model(self, model, digest):
        models = self.request("/api/tags").get("models", [])
        installed = next((entry for entry in models if entry.get("name") == model), None)
        if installed is None or installed.get("digest") != digest:
            raise ProviderError("model_digest_mismatch")
        if installed.get("remote_model") or installed.get("remote_host") or "cloud" in model.lower():
            raise ProviderError("remote_model_forbidden")
