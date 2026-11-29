import unittest
from unittest.mock import MagicMock, patch

from crawler.webhook import enviar_webhook, idempotencia


class TestWebhookRetryPolicy(unittest.TestCase):
    @patch("crawler.webhook.requests.post")
    def test_429_respeita_retry_after(self, post):
        r1 = MagicMock(ok=False, status_code=429, headers={"Retry-After": "0"})
        r2 = MagicMock(ok=True, status_code=200)
        post.side_effect = [r1, r2]
        ok = enviar_webhook("https://example.com/h", None, {"a": 1})
        self.assertTrue(ok)
        self.assertEqual(post.call_count, 2)

    @patch("crawler.webhook.requests.post")
    def test_400_nao_reenvia(self, post):
        post.return_value = MagicMock(ok=False, status_code=400)
        ok = enviar_webhook("https://example.com/h", None, {"a": 1})
        self.assertFalse(ok)
        post.assert_called_once()

    def test_idempotencia_estavel(self):
        self.assertEqual(idempotencia({"a": 1}), idempotencia({"a": 1}))


if __name__ == "__main__":
    unittest.main()