import httpx
import pytest

from rl_pilot.client import ApiClient, ApiError


def client_answering(status, body=None):
    """Un client dont l'API répond toujours `status` (sans réseau)."""

    def answer(request):
        return httpx.Response(status, json=body if body is not None else {})

    http = httpx.Client(base_url="http://exemple", transport=httpx.MockTransport(answer))
    return ApiClient(base_url="http://exemple", http=http)


def test_a_successful_answer_is_returned_as_json():
    api = client_answering(200, {"status": "ok", "runs": 3})

    assert api.health() == {"status": "ok", "runs": 3}


def test_an_error_answer_becomes_an_api_error_with_its_code():
    with pytest.raises(ApiError, match="404"):
        client_answering(404).episode(999)


def test_an_unreachable_api_becomes_an_api_error():
    api = ApiClient(base_url="http://127.0.0.1:9", timeout=1.0)  # port fermé

    with pytest.raises(ApiError, match="injoignable"):
        api.health()


@pytest.mark.parametrize(
    ("call", "method", "path"),
    [
        (lambda api: api.play([0.0] * 8), "POST", "/play"),
        (lambda api: api.create_episode(5), "POST", "/episodes"),
        (lambda api: api.episode(3), "GET", "/episodes/3"),
        (lambda api: api.video(3), "GET", "/episodes/3/video"),
        (lambda api: api.evaluate(10, 1000), "POST", "/evaluations"),
        (lambda api: api.runs(), "GET", "/runs"),
        (lambda api: api.stats(), "GET", "/stats"),
        (lambda api: api.decisions("altitude"), "GET", "/stats/decisions"),
        (lambda api: api.clear(), "DELETE", "/runs"),
    ],
)
def test_each_client_method_calls_its_route(call, method, path):
    seen = []

    def answer(request):
        seen.append((request.method, request.url.path))
        return httpx.Response(200, json={})

    http = httpx.Client(base_url="http://exemple", transport=httpx.MockTransport(answer))

    call(ApiClient(base_url="http://exemple", http=http))

    assert seen == [(method, path)]
