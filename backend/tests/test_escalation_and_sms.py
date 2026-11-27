from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from services.escalation import check_fast_path_escalation, evaluate_escalation
from services.post_call_sms import generate_sms_checklist, send_twilio_sms


def test_fast_path_escalation_detection():
    # Ordinary scheme query -> No escalation
    normal_text = "Citizen: Mujhe kisan credit card ke baare me janna hai."
    assert check_fast_path_escalation(normal_text) is None

    # Bribery / corruption complaint -> Triggers escalation
    bribe_text = "Citizen: Officer ne mujhse rishwat mangi hai kaam karne ke liye."
    result = check_fast_path_escalation(bribe_text)
    assert result is not None
    assert result.escalate is True
    assert result.urgency == "high"
    assert "rishwat" in result.reason


@pytest.mark.asyncio
async def test_evaluate_escalation_non_critical():
    # Ordinary welfare transcript
    transcript = "user: Main UP se hoon.\nmodel: Aapki umar kya hai?\nuser: 35 saal."
    result = await evaluate_escalation(transcript)
    assert result.escalate is False
    assert result.urgency in ["low", "medium"]


@pytest.mark.asyncio
async def test_generate_sms_checklist_fallback_and_structure():
    mock_schemes = [
        {
            "scheme_name": "Relief to Family of Missing Fishermen",
            "benefits": "Financial assistance of Rs. 1,50,000",
            "documents": "FIR copy, Family certificate",
            "application": "Apply at Fisheries Department",
        }
    ]

    checklist = await generate_sms_checklist(mock_schemes, preferred_language="hi")
    assert len(checklist.sms_text) > 0
    assert len(checklist.sms_text) <= 320
    assert "Fishermen" in checklist.sms_text or "Sahayak" in checklist.sms_text


def test_send_twilio_sms_mock():
    with patch("services.post_call_sms.TwilioClient") as mock_client_cls:
        mock_client = MagicMock()
        mock_message = MagicMock()
        mock_message.sid = "SM12345"
        mock_client.messages.create.return_value = mock_message
        mock_client_cls.return_value = mock_client

        with patch("services.post_call_sms.get_settings") as mock_settings:
            settings_obj = MagicMock()
            settings_obj.twilio_account_sid = "AC123"
            settings_obj.twilio_auth_token = "token123"
            settings_obj.twilio_phone_number = "+1234567890"
            mock_settings.return_value = settings_obj

            sid = send_twilio_sms("+919876543210", "Test SMS body")
            assert sid == "SM12345"
            mock_client.messages.create.assert_called_once_with(
                body="Test SMS body",
                from_="+1234567890",
                to="+919876543210",
            )
