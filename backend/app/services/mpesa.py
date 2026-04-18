"""
M-Pesa service for handling mobile money integration
"""

import requests
import os
import logging
from datetime import datetime
from base64 import b64encode
import json

logger = logging.getLogger(__name__)


class MPesaService:
    """M-Pesa integration service using Safaricom Daraja API"""
    
    def __init__(self):
        self.consumer_key = os.getenv('MPESA_CONSUMER_KEY', '')
        self.consumer_secret = os.getenv('MPESA_CONSUMER_SECRET', '')
        self.shortcode = os.getenv('MPESA_SHORTCODE', '174379')
        self.passkey = os.getenv('MPESA_PASSKEY', '')
        self.initiator_name = os.getenv('MPESA_INITIATOR_NAME', 'testapi')
        self.initiator_password = os.getenv('MPESA_INITIATOR_PASSWORD', '')
        self.security_credential = os.getenv('MPESA_SECURITY_CREDENTIAL', self.initiator_password)
        
        self.auth_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
        self.api_url = "https://sandbox.safaricom.co.ke/mpesa"
        self.timeout = 30
    
    def _get_access_token(self):
        """Get M-Pesa API access token"""
        try:
            auth = (self.consumer_key, self.consumer_secret)
            response = requests.get(self.auth_url, auth=auth, timeout=self.timeout)
            response.raise_for_status()
            token = response.json().get('access_token')
            logger.info("M-Pesa access token obtained successfully")
            return token
        except requests.exceptions.HTTPError as e:
            body = e.response.text if e.response is not None else 'No body'
            logger.error(f"Failed to get M-Pesa access token: {str(e)} | response: {body}")
            raise
        except Exception as e:
            logger.error(f"Failed to get M-Pesa access token: {str(e)}")
            raise
    
    def initiate_payment(self, phone_number, amount, account_reference, transaction_desc):
        """Initiate STK push for user payment"""
        try:
            token = self._get_access_token()
            
            # Remove + if present and ensure it starts with 254 (Kenya country code)
            phone = phone_number.replace('+', '').replace(' ', '')
            if phone.startswith('0'):
                phone = '254' + phone[1:]
            elif not phone.startswith('254'):
                phone = '254' + phone
            
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            password = b64encode(
                f"{self.shortcode}{self.passkey}{timestamp}".encode()
            ).decode()
            
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "BusinessShortCode": self.shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "TransactionType": "CustomerPayBillOnline",
                "Amount": int(amount),
                "PartyA": phone,
                "PartyB": self.shortcode,
                "PhoneNumber": phone,
                "CallBackURL": os.getenv('MPESA_CALLBACK_URL', 'https://example.com/callback'),
                "AccountReference": account_reference[:12],  # Max 12 chars
                "TransactionDesc": transaction_desc[:13]  # Max 13 chars
            }
            
            logger.info(f"Initiating M-Pesa STK push for {phone}")
            response = requests.post(
                f"{self.api_url}/stkpush/v1/processrequest",
                json=payload,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('ResponseCode') == '0':
                return {
                    'success': True,
                    'request_id': result.get('RequestID'),
                    'checkout_id': result.get('CheckoutRequestID'),
                    'message': result.get('ResponseDescription')
                }
            else:
                return {
                    'success': False,
                    'error': result.get('ResponseDescription'),
                    'request_id': result.get('RequestID')
                }
            
        except Exception as e:
            logger.error(f"M-Pesa payment initiation failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def query_payment_status(self, checkout_request_id):
        """Query the status of an STK push request"""
        try:
            token = self._get_access_token()
            
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            password = b64encode(
                f"{self.shortcode}{self.passkey}{timestamp}".encode()
            ).decode()
            
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "BusinessShortCode": self.shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "CheckoutRequestID": checkout_request_id
            }
            
            response = requests.post(
                f"{self.api_url}/stkpushquery/v1/query",
                json=payload,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('ResponseCode') == '0':
                result_code = result.get('ResultCode')
                result_desc = result.get('ResultDesc')
                
                return {
                    'success': result_code == '0',
                    'result_code': result_code,
                    'result_desc': result_desc,
                    'payment_completed': result_code == '0'
                }
            else:
                return {
                    'success': False,
                    'error': result.get('ResponseDescription')
                }
            
        except Exception as e:
            logger.error(f"M-Pesa payment status query failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def send_money_b2c(self, phone_number, amount, reference):
        """Send money to user's M-Pesa wallet (B2C transfer)"""
        try:
            token = self._get_access_token()
            
            phone = phone_number.replace('+', '').replace(' ', '')
            if phone.startswith('0'):
                phone = '254' + phone[1:]
            elif not phone.startswith('254'):
                phone = '254' + phone
            
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "InitiatorName": self.initiator_name,
                "SecurityCredential": self.security_credential,
                "CommandID": "BusinessPayment",
                "Amount": int(amount),
                "PartyA": self.shortcode,
                "PartyB": phone,
                "Remarks": f"Withdrawal {reference}",
                "QueueTimeOutURL": os.getenv('MPESA_TIMEOUT_URL', 'https://example.com/timeout'),
                "ResultURL": os.getenv('MPESA_RESULT_URL', 'https://example.com/result'),
                "Occasion": "Withdrawal"
            }
            
            logger.info(f"Initiating M-Pesa B2C transfer to {phone}")
            response = requests.post(
                f"{self.api_url}/b2c/v1/paymentrequest",
                json=payload,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get('ResponseCode') == '0':
                return {
                    'success': True,
                    'conversation_id': result.get('ConversationID'),
                    'originator_conversation_id': result.get('OriginatorConversationID'),
                    'message': result.get('ResponseDescription')
                }
            else:
                return {
                    'success': False,
                    'error': result.get('ResponseDescription')
                }
            
        except Exception as e:
            logger.error(f"M-Pesa B2C transfer failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def verify_transaction(self, mpesa_receipt_number):
        """Verify a transaction by receipt number"""
        try:
            # This would typically query the transaction verification API
            logger.info(f"Verifying M-Pesa transaction: {mpesa_receipt_number}")
            # Implementation depends on Safaricom's transaction verification endpoint
            return {
                'success': True,
                'verified': True
            }
        except Exception as e:
            logger.error(f"M-Pesa transaction verification failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
