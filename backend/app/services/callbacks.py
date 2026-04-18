"""
M-Pesa Callback Handler
Processes M-Pesa STK push and B2C transaction callbacks
"""

import json
import logging
from datetime import datetime
from app.models import Transaction, Alert
from app.services.realtime import publish_transaction_update, publish_alert_created
from django.utils import timezone

logger = logging.getLogger(__name__)


class MPesaCallbackHandler:
    """Handle M-Pesa webhook callbacks"""
    
    @staticmethod
    def handle_stk_callback(callback_data):
        """
        Handle STK push callback from M-Pesa
        
        Callback structure:
        {
            "Body": {
                "stkCallback": {
                    "MerchantRequestID": "...",
                    "CheckoutRequestID": "...",
                    "ResultCode": 0,  # 0 = success
                    "ResultDesc": "The service request has been processed successfully.",
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "Amount", "Value": 1.00},
                            {"Name": "MpesaReceiptNumber", "Value": "NLJ7RT61SV"},
                            {"Name": "TransactionDate", "Value": 20240131131521},
                            {"Name": "PhoneNumber", "Value": 254708374149}
                        ]
                    }
                }
            }
        }
        """
        try:
            body = callback_data.get('Body', {})
            stk_callback = body.get('stkCallback', {})
            
            merchant_request_id = stk_callback.get('MerchantRequestID')
            checkout_request_id = stk_callback.get('CheckoutRequestID')
            result_code = stk_callback.get('ResultCode')
            result_desc = stk_callback.get('ResultDesc')
            
            # Find transaction by checkout request ID
            try:
                transaction = Transaction.objects.get(
                    mpesa_checkout_id=checkout_request_id
                )
            except Transaction.DoesNotExist:
                logger.error(f"Transaction not found for checkout ID: {checkout_request_id}")
                return {'success': False, 'error': 'Transaction not found'}
            
            if result_code == 0:
                # Payment successful
                callback_metadata = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                metadata_dict = {}
                
                for item in callback_metadata:
                    name = item.get('Name')
                    value = item.get('Value')
                    metadata_dict[name] = value
                
                transaction.status = 'completed'
                transaction.mpesa_receipt_number = metadata_dict.get('MpesaReceiptNumber')
                transaction.block_number = str(metadata_dict.get('TransactionDate', ''))
                transaction.metadata = json.dumps(metadata_dict)
                
                # Update user portfolio
                try:
                    portfolio = transaction.user.portfolio
                    portfolio.current_balance += transaction.amount
                    portfolio.total_deposited += transaction.amount
                    portfolio.save()
                    
                    logger.info(f"Transaction {transaction.id} completed. Portfolio updated.")
                except Exception as e:
                    logger.error(f"Failed to update portfolio: {str(e)}")
                
                # Create success alert
                alert = Alert.objects.create(
                    user=transaction.user,
                    alert_type='deposit_success',
                    severity='info',
                    title='Deposit Successful',
                    message=f'Your M-Pesa deposit of KES {transaction.amount} has been processed successfully.',
                    data={'transaction_id': str(transaction.id), 'amount': str(transaction.amount)}
                )
                publish_transaction_update(transaction)
                publish_alert_created(alert)
                
            else:
                # Payment failed
                transaction.status = 'failed'
                transaction.error_message = result_desc
                
                logger.warning(f"Transaction {transaction.id} failed: {result_desc}")
                
                # Create failure alert
                alert = Alert.objects.create(
                    user=transaction.user,
                    alert_type='deposit_failed',
                    severity='warning',
                    title='Deposit Failed',
                    message=f'Your M-Pesa deposit failed: {result_desc}',
                    data={'transaction_id': str(transaction.id), 'error': result_desc}
                )
                publish_transaction_update(transaction)
                publish_alert_created(alert)
            
            transaction.save()
            return {'success': True}
            
        except Exception as e:
            logger.error(f"Error handling STK callback: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def handle_b2c_callback(callback_data):
        """
        Handle B2C (Business-to-Customer) callback from M-Pesa
        Used for withdrawal confirmations
        
        Callback structure for B2C:
        {
            "Result": {
                "ResultType": 0,
                "ResultCode": 0,
                "ResultDesc": "The service request has been processed successfully.",
                "OriginatorConversationID": "...",
                "ConversationID": "...",
                "TransactionID": "...",
                "ResultParameters": {
                    "ResultParameter": [
                        {"Key": "TransactionAmount", "Value": 100},
                        {"Key": "TransactionReceipt", "Value": "..."},
                        {"Key": "ReceiverPartyPublicName", "Value": "+254708374149"},
                        {"Key": "TransactionCompletedDateTime", "Value": "20240131131533"},
                        {"Key": "InitiatorAccountCurrentBalance": "..."}
                    ]
                }
            }
        }
        """
        try:
            result = callback_data.get('Result', {})
            result_code = result.get('ResultCode')
            result_desc = result.get('ResultDesc')
            conversation_id = result.get('ConversationID')
            transaction_id = result.get('TransactionID')
            
            # Find transaction by conversation ID
            try:
                transaction = Transaction.objects.get(
                    metadata__icontains=conversation_id
                )
            except Transaction.DoesNotExist:
                logger.error(f"Transaction not found for conversation ID: {conversation_id}")
                return {'success': False, 'error': 'Transaction not found'}
            
            if result_code == 0:
                # B2C successful
                params = result.get('ResultParameters', {}).get('ResultParameter', [])
                params_dict = {}
                
                for param in params:
                    key = param.get('Key')
                    value = param.get('Value')
                    params_dict[key] = value
                
                transaction.status = 'completed'
                transaction.tx_hash = transaction_id
                transaction.block_number = params_dict.get('TransactionCompletedDateTime', '')
                transaction.metadata = json.dumps(params_dict)
                
                # Create success alert
                alert = Alert.objects.create(
                    user=transaction.user,
                    alert_type='withdrawal_success',
                    severity='info',
                    title='Withdrawal Successful',
                    message=f'Your withdrawal of KES {transaction.amount} has been sent to {params_dict.get("ReceiverPartyPublicName")}',
                    data={'transaction_id': str(transaction.id), 'amount': str(transaction.amount)}
                )
                publish_transaction_update(transaction)
                publish_alert_created(alert)
                
                logger.info(f"B2C Transaction {transaction.id} completed successfully.")
                
            else:
                # B2C failed
                transaction.status = 'failed'
                transaction.error_message = result_desc
                
                # Refund user balance
                try:
                    portfolio = transaction.user.portfolio
                    portfolio.current_balance += transaction.amount
                    portfolio.save()
                    logger.info(f"Refunded user balance for failed withdrawal {transaction.id}")
                except Exception as e:
                    logger.error(f"Failed to refund user: {str(e)}")
                
                # Create failure alert
                alert = Alert.objects.create(
                    user=transaction.user,
                    alert_type='withdrawal_failed',
                    severity='warning',
                    title='Withdrawal Failed',
                    message=f'Your withdrawal failed: {result_desc}. Your balance has been refunded.',
                    data={'transaction_id': str(transaction.id), 'error': result_desc}
                )
                publish_transaction_update(transaction)
                publish_alert_created(alert)
                
                logger.warning(f"B2C Transaction {transaction.id} failed: {result_desc}")
            
            transaction.save()
            return {'success': True}
            
        except Exception as e:
            logger.error(f"Error handling B2C callback: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def handle_confirmation_callback(callback_data):
        """
        Confirmation callback - M-Pesa sends this before result callback
        """
        try:
            logger.info("Confirmation callback received from M-Pesa")
            return {'success': True}
        except Exception as e:
            logger.error(f"Error handling confirmation callback: {str(e)}")
            return {'success': False, 'error': str(e)}
