"""Unit tests for Cloudflare Email Service REST API adapter and timeout reconciliation."""
from __future__ import annotations

from unittest.mock import MagicMock, patch
import pytest
import requests

from siteapp.integrations.email_provider import AmbiguousDeliveryTimeout, send_transactional_email


def test_cloudflare_email_rest_api_success(settings):
    settings.EMAIL_PROVIDER = "cloudflare"
    settings.EMAIL_FROM_ADDRESS = "no-reply@virtualcemetery.org"
    settings.CLOUDFLARE_ACCOUNT_ID = "acc_test_12345"
    settings.CLOUDFLARE_EMAIL_API_TOKEN = "cfut_fake_test_token_only"

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "success": True,
        "errors": [],
        "result": {
            "message_id": "<cf-msg-001@virtualcemetery.org>",
            "delivered": ["family@example.org"],
            "permanent_bounces": [],
            "queued": [],
            "suppressed_recipients": [],
        },
    }

    with patch("siteapp.integrations.email_provider.requests.post", return_value=mock_resp) as mock_post:
        msg_id = send_transactional_email(
            to_email="family@example.org",
            to_name="Elena",
            subject="Steward invitation",
            body="Hello Elena",
            idempotency_key="vc-idem-1",
        )

    assert msg_id == "<cf-msg-001@virtualcemetery.org>"
    called_url = mock_post.call_args.args[0]
    assert called_url == "https://api.cloudflare.com/client/v4/accounts/acc_test_12345/email/sending/send"
    assert mock_post.call_args.kwargs["headers"]["Authorization"] == "Bearer cfut_fake_test_token_only"
    assert mock_post.call_args.kwargs["json"]["from"] == "no-reply@virtualcemetery.org"
    assert mock_post.call_args.kwargs["json"]["to"] == "family@example.org"
    assert mock_post.call_args.kwargs["json"]["headers"]["X-VC-Idempotency-Key"] == "vc-idem-1"


def test_cloudflare_email_rest_api_timeout_raises_ambiguous(settings):
    settings.EMAIL_PROVIDER = "cloudflare"
    settings.CLOUDFLARE_ACCOUNT_ID = "acc_test_12345"
    settings.CLOUDFLARE_EMAIL_API_TOKEN = "cfut_fake_test_token_only"

    with patch(
        "siteapp.integrations.email_provider.requests.post",
        side_effect=requests.Timeout("timed out"),
    ):
        with pytest.raises(AmbiguousDeliveryTimeout):
            send_transactional_email(
                to_email="family@example.org",
                to_name="Elena",
                subject="Test",
                body="Test",
                idempotency_key="vc-idem-2",
            )
