# app/services/malum_client.py
"""
Malum.co payment gateway client.
Handles payment creation and webhook verification.
"""
import os
import hmac
import hashlib
import json
import logging
from typing import Optional, Dict, Any
from urllib.parse import urljoin, urlencode

import requests
from flask import current_app

logger = logging.getLogger(__name__)

# Malum API Configuration (Loaded from environment)
MALUM_BASE_URL = "https://malum.co/api"
MALUM_BUSINESS_ID = os.environ.get("MALUM_BUSINESS_ID")
MALUM_SECRET_KEY = os.environ.get("MALUM_SECRET_KEY")
MALUM_WEBHOOK_KEY = os.environ.get("MALUM_WEBHOOK_KEY")

# Your app configuration
APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:5000")
MALUM_SUCCESS_ENDPOINT = os.environ.get("MALUM_SUCCESS_ENDPOINT", "/payment/success")
MALUM_CANCEL_ENDPOINT = os.environ.get("MALUM_CANCEL_ENDPOINT", "/payment/cancel")
MALUM_WEBHOOK_ENDPOINT = os.environ.get("MALUM_WEBHOOK_ENDPOINT", "/webhooks/malum")


class MalumClientError(Exception):
    """Custom exception for Malum API errors."""
    pass


class MalumClient:
    """Client for interacting with the Malum payment API."""

    def __init__(self):
        """Initialize client with credentials from environment."""
        self.business_id = MALUM_BUSINESS_ID
        self.secret_key = MALUM_SECRET_KEY
        self.webhook_key = MALUM_WEBHOOK_KEY
        self.app_base_url = APP_BASE_URL.rstrip('/')

        if not self.business_id or not self.secret_key:
            logger.error("MALUM_BUSINESS_ID or MALUM_SECRET_KEY is not set in environment.")
            raise ValueError("Malum API credentials are missing.")

    def _build_redirect_url(self, endpoint: str, order_id: str) -> str:
        """Builds redirect URL with order_id parameter."""
        query_params = urlencode({"order_id": str(order_id)})
        return f"{self.app_base_url}{endpoint}?{query_params}"

    def _get_headers(self) -> Dict[str, str]:
        """
        Generates the required headers for Malum API authentication.
        Per Malum docs for /v2/payment/create:
        The Authorization header must be: MALUM {BUSINESS_ID}:{SECRET_KEY}
        """
        auth_value = f"{self.business_id}:{self.secret_key}"
        return {
            "Authorization": f"MALUM {auth_value}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def create_payment(self, order) -> Dict[str, Any]:
        """
        Creates a payment transaction on Malum and returns the checkout URL.
        Includes order_id in both metadata and redirect URLs.

        Args:
            order: Your application's Order model object.

        Returns:
            Dict containing at least:
                - 'checkout_url': URL to redirect user to Malum checkout
                - 'transaction_id': Malum's transaction ID for reference
                - 'raw': The raw response from Malum

        Raises:
            MalumClientError: If the API request fails.
        """
        # Build URLs with order_id parameter
        success_url = self._build_redirect_url(MALUM_SUCCESS_ENDPOINT, order.id)
        cancel_url = self._build_redirect_url(MALUM_CANCEL_ENDPOINT, order.id)
        webhook_url = f"{self.app_base_url}{MALUM_WEBHOOK_ENDPOINT}"

        logger.debug(f"Success URL: {success_url}")
        logger.debug(f"Cancel URL: {cancel_url}")
        logger.debug(f"Webhook URL: {webhook_url}")

        # Endpoint from Malum docs: https://malum.co/api/v2/payment/create
        endpoint = "/v2/payment/create"
        url = urljoin(MALUM_BASE_URL, endpoint)

        # Prepare metadata - Malum expects a string (max 255 chars)
        base_metadata = {
            "order_id": str(order.id),
            "internal_reference": f"ORDER-{order.id}",
            "user_id": str(order.user_id) if hasattr(order, 'user_id') and order.user_id else "guest"
        }
        metadata_str = json.dumps(base_metadata)

        # Ensure amount is correctly formatted
        amount = order.total
        if hasattr(order, 'total_cents'):
            amount = float(order.total_cents) / 100.0
        
        payload = {
            "amount": round(float(amount), 2),
            "currency": str(getattr(order, 'currency', 'USD')).upper(),
            "customer_email": order.email,
            "success_url": success_url,
            "cancel_url": cancel_url,
            "webhook_url": webhook_url,
            "buyer_pays_fees": False,
            "metadata": metadata_str[:255],  # Ensure it doesn't exceed 255 chars
        }

        logger.info(
            "Creating Malum payment for order %s, amount: %s %s",
            order.id, payload["amount"], payload["currency"]
        )

        try:
            headers = self._get_headers()
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            result = response.json()

            # Expected success structure from Malum
            if result.get("status") != "success" or "link" not in result:
                error_msg = result.get('error', 'Unknown error')
                logger.error("Malum payment creation failed: %s", error_msg)
                raise MalumClientError(f"Malum payment creation failed: {error_msg}")

            # Save Malum transaction ID to order if it has the field
            if hasattr(order, 'malum_payment_id'):
                order.malum_payment_id = result.get("transaction_id")
                # You'll need to save this to your database in your route

            # Return normalized response
            normalized = {
                "checkout_url": result["link"],
                "transaction_id": result.get("transaction_id"),
                "raw": result,
            }

            logger.info(
                "Malum payment created successfully for order %s. Transaction ID: %s",
                order.id, normalized["transaction_id"]
            )
            return normalized

        except requests.exceptions.RequestException as e:
            logger.error("Network/HTTP error creating Malum payment for order %s: %s", order.id, e)
            raise MalumClientError(f"Failed to communicate with Malum: {e}")
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            logger.error("Error processing Malum response for order %s: %s", order.id, e)
            raise MalumClientError(f"Invalid response from Malum: {e}")

    def verify_webhook_signature(self, headers: Dict, body: bytes) -> bool:
        """
        Verifies the authenticity of a webhook request from Malum.
        """
        if not self.webhook_key:
            logger.error("MALUM_WEBHOOK_KEY is not set. Cannot verify webhook.")
            return False

        # Try common signature header names
        signature_header = None
        possible_headers = [
            'X-Malum-Signature',
            'x-malum-signature',
            'X-Signature',
            'x-signature',
            'Signature',
        ]
        
        for header in possible_headers:
            if header in headers:
                signature_header = headers[header]
                logger.debug(f"Found signature in header: {header}")
                break
        
        if not signature_header:
            logger.warning("Webhook request is missing signature header.")
            return False

        try:
            # Generate expected signature using HMAC-SHA256
            expected_signature = hmac.new(
                key=self.webhook_key.encode("utf-8"),
                msg=body,
                digestmod=hashlib.sha256,
            ).hexdigest()

            # Handle prefixes like "sha256="
            signature_to_check = signature_header.strip()
            if signature_to_check.startswith("sha256="):
                signature_to_check = signature_to_check[7:]
            
            # Constant-time comparison to prevent timing attacks
            is_valid = hmac.compare_digest(
                expected_signature.encode("utf-8"),
                signature_to_check.encode("utf-8")
            )

            if not is_valid:
                logger.warning(
                    f"Invalid webhook signature. Expected: {expected_signature[:16]}..., "
                    f"Got: {signature_to_check[:16]}..."
                )
            
            return is_valid

        except Exception as e:
            logger.error(f"Error during webhook signature verification: {e}")
            return False


# Global client instance for easy import
try:
    malum_client = MalumClient()
    logger.info("Malum client initialized successfully")
except ValueError as e:
    logger.warning(f"Malum client not fully initialized (missing credentials): {e}")
    malum_client = None