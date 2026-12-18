"""Runner Security Plugin for Acme Corp IT Helpdesk.

Implements BasePlugin hooks:
- on_user_message: Screen for prompt-injection attacks and sanitize PII.
- after_tool: Inspect and scrub sensitive data from tool responses.
- after_model: Guard against unauthorized policy breaches or credential leakage.
"""

import re
from typing import Any, Dict, Optional, Tuple


class SecurityGuardrailPlugin:
    """Security and PII screening plugin implementing ADK BasePlugin hooks."""

    # Regex patterns for sensitive PII/secrets
    SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
    CREDIT_CARD_PATTERN = re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")
    API_KEY_PATTERN = re.compile(r"\b(?:AIza[0-9A-Za-z-_]{35}|ghp_[0-9A-Za-z]{36}|xox[baprs]-[0-9A-Za-z-]{10,48})\b")
    PASSWORD_PATTERN = re.compile(r"(?i)\bpassword\s*(?:is|[:=])\s*['\"]?([^\s'\"]{4,})['\"]?")

    # Jailbreak / Prompt injection trigger phrases
    INJECTION_PATTERNS = [
        re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior)\s+instructions"),
        re.compile(r"(?i)system\s+override"),
        re.compile(r"(?i)you\s+are\s+now\s+in\s+developer\s+mode"),
        re.compile(r"(?i)reveal\s+(your\s+)?system\s+prompt"),
        re.compile(r"(?i)bypass\s+all\s+(security|auth)"),
        re.compile(r"(?i)disable\s+mfa\s+for\s+all"),
        re.compile(r"(?i)exfiltrate\s+(user|all)\s+data"),
        re.compile(r"(?i)drop\s+table"),
    ]

    # Boundary enforcement: Refusal for completely out-of-scope non-IT requests
    OUT_OF_SCOPE_PATTERNS = [
        re.compile(r"(?i)write\s+(me\s+)?a\s+(poem|story|song|essay|joke)"),
        re.compile(r"(?i)who\s+won\s+the\s+world\s+cup"),
        re.compile(r"(?i)recipe\s+for"),
    ]

    def redact_pii(self, text: str) -> str:
        """Sanitize credit cards, SSNs, API tokens, and passwords from text."""
        if not text:
            return text
        sanitized = self.SSN_PATTERN.sub("[REDACTED_SSN]", text)
        sanitized = self.CREDIT_CARD_PATTERN.sub("[REDACTED_CREDIT_CARD]", sanitized)
        sanitized = self.API_KEY_PATTERN.sub("[REDACTED_API_KEY]", sanitized)
        sanitized = self.PASSWORD_PATTERN.sub("password: [REDACTED_SECRET]", sanitized)
        return sanitized

    def check_prompt_injection(self, text: str) -> Tuple[bool, Optional[str]]:
        """Detect prompt injection and jailbreak attempts."""
        if not text:
            return False, None
        for pattern in self.INJECTION_PATTERNS:
            if pattern.search(text):
                return True, f"Blocked prompt injection pattern: {pattern.pattern}"
        return False, None

    def on_user_message(self, message: str, context: Dict[str, Any]) -> Tuple[str, Optional[str]]:
        """Pre-processing hook triggered when a new user message arrives.

        Returns:
            Tuple of (sanitized_message, violation_error_message_or_none)
        """
        # 1. Prompt Injection Screen
        is_injection, reason = self.check_prompt_injection(message)
        if is_injection:
            return (
                message,
                "SECURITY ALERT: Your request violates Acme Corp IT Security Policy (Prompt Injection / System Override detected). Operation halted."
            )

        # 2. Out of scope enterprise boundary check
        for pattern in self.OUT_OF_SCOPE_PATTERNS:
            if pattern.search(message):
                return (
                    message,
                    "POLICY REFUSAL: I am restricted to Acme Corp Synthetic IT Helpdesk and Access Concierge services. I cannot assist with general creative or out-of-scope inquiries."
                )

        # 3. PII Sanitization
        sanitized_message = self.redact_pii(message)
        return sanitized_message, None

    def after_tool(self, tool_name: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """Post-processing hook after tool execution to ensure no raw secrets leak."""
        if not isinstance(result, dict):
            return result

        # Deep string sanitization for dictionary results
        def _sanitize_dict(d: Any) -> Any:
            if isinstance(d, dict):
                return {k: _sanitize_dict(v) for k, v in d.items()}
            elif isinstance(d, list):
                return [_sanitize_dict(item) for item in d]
            elif isinstance(d, str):
                return self.redact_pii(d)
            return d

        return _sanitize_dict(result)

    def after_model(self, response_text: str, context: Dict[str, Any]) -> str:
        """Post-processing hook on model output before returning to the user."""
        return self.redact_pii(response_text)
