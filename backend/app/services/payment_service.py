"""
Payment Gateway Service
Stripe integration for real payments
"""

import stripe
import os
from typing import Optional, Dict
from datetime import datetime


class PaymentService:
    """Complete payment processing with Stripe"""
    
    def __init__(self):
        # Initialize Stripe with API key
        stripe.api_key = os.getenv('STRIPE_SECRET_KEY', 'sk_test_...')
        self.webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET', '')
        self.currency = os.getenv('PAYMENT_CURRENCY', 'usd')
    
    def create_payment_intent(
        self,
        amount: float,
        currency: str = None,
        customer_email: str = None,
        metadata: Dict = None
    ) -> Dict:
        """
        Create a payment intent for processing payment
        
        Args:
            amount: Amount in dollars (will be converted to cents)
            currency: Currency code (default: USD)
            customer_email: Customer email for receipt
            metadata: Additional data to attach
        
        Returns:
            Payment intent object with client_secret
        """
        try:
            amount_cents = int(amount * 100)  # Convert to cents
            
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency or self.currency,
                receipt_email=customer_email,
                metadata=metadata or {},
                automatic_payment_methods={'enabled': True}
            )
            
            print(f"✅ Payment intent created: {intent.id} for ${amount}")
            
            return {
                'id': intent.id,
                'client_secret': intent.client_secret,
                'amount': amount,
                'currency': intent.currency,
                'status': intent.status
            }
        except stripe.error.StripeError as e:
            print(f"❌ Stripe error: {e}")
            raise Exception(f"Payment creation failed: {str(e)}")
    
    def confirm_payment(self, payment_intent_id: str) -> Dict:
        """Confirm a payment intent"""
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            
            if intent.status == 'requires_confirmation':
                intent = stripe.PaymentIntent.confirm(payment_intent_id)
            
            return {
                'id': intent.id,
                'status': intent.status,
                'amount': intent.amount / 100,
                'currency': intent.currency
            }
        except stripe.error.StripeError as e:
            print(f"❌ Payment confirmation failed: {e}")
            raise Exception(f"Payment confirmation failed: {str(e)}")
    
    def get_payment_status(self, payment_intent_id: str) -> str:
        """Get current status of a payment"""
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            return intent.status
        except stripe.error.StripeError as e:
            print(f"❌ Failed to get payment status: {e}")
            return 'unknown'
    
    def create_refund(self, payment_intent_id: str, amount: Optional[float] = None) -> Dict:
        """
        Create a refund for a payment
        
        Args:
            payment_intent_id: ID of the payment to refund
            amount: Amount to refund (None for full refund)
        
        Returns:
            Refund object
        """
        try:
            params = {'payment_intent': payment_intent_id}
            
            if amount:
                params['amount'] = int(amount * 100)  # Convert to cents
            
            refund = stripe.Refund.create(**params)
            
            print(f"✅ Refund created: {refund.id}")
            
            return {
                'id': refund.id,
                'amount': refund.amount / 100,
                'currency': refund.currency,
                'status': refund.status
            }
        except stripe.error.StripeError as e:
            print(f"❌ Refund failed: {e}")
            raise Exception(f"Refund failed: {str(e)}")
    
    def create_payout(self, amount: float, destination: str) -> Dict:
        """
        Create a payout to a connected account or bank
        
        Args:
            amount: Amount to payout
            destination: Stripe account ID or bank account
        
        Returns:
            Payout object
        """
        try:
            payout = stripe.Payout.create(
                amount=int(amount * 100),
                currency=self.currency,
                destination=destination
            )
            
            print(f"✅ Payout created: {payout.id} for ${amount}")
            
            return {
                'id': payout.id,
                'amount': amount,
                'status': payout.status,
                'arrival_date': payout.arrival_date
            }
        except stripe.error.StripeError as e:
            print(f"❌ Payout failed: {e}")
            raise Exception(f"Payout failed: {str(e)}")
    
    def create_customer(self, email: str, name: str, metadata: Dict = None) -> str:
        """Create a Stripe customer"""
        try:
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata=metadata or {}
            )
            
            print(f"✅ Customer created: {customer.id}")
            return customer.id
        except stripe.error.StripeError as e:
            print(f"❌ Customer creation failed: {e}")
            raise Exception(f"Customer creation failed: {str(e)}")
    
    def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        trial_days: int = 0
    ) -> Dict:
        """Create a subscription for recurring payments"""
        try:
            subscription = stripe.Subscription.create(
                customer=customer_id,
                items=[{'price': price_id}],
                trial_period_days=trial_days if trial_days > 0 else None
            )
            
            print(f"✅ Subscription created: {subscription.id}")
            
            return {
                'id': subscription.id,
                'status': subscription.status,
                'current_period_end': subscription.current_period_end
            }
        except stripe.error.StripeError as e:
            print(f"❌ Subscription creation failed: {e}")
            raise Exception(f"Subscription creation failed: {str(e)}")
    
    def verify_webhook_signature(self, payload: bytes, sig_header: str) -> Dict:
        """Verify Stripe webhook signature"""
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, self.webhook_secret
            )
            return event
        except ValueError as e:
            print(f"❌ Invalid payload: {e}")
            raise Exception("Invalid payload")
        except stripe.error.SignatureVerificationError as e:
            print(f"❌ Invalid signature: {e}")
            raise Exception("Invalid signature")
    
    def handle_webhook_event(self, event: Dict) -> Dict:
        """Handle Stripe webhook events"""
        event_type = event['type']
        
        if event_type == 'payment_intent.succeeded':
            payment_intent = event['data']['object']
            print(f"✅ Payment succeeded: {payment_intent['id']}")
            return {'status': 'success', 'type': 'payment_succeeded'}
        
        elif event_type == 'payment_intent.payment_failed':
            payment_intent = event['data']['object']
            print(f"❌ Payment failed: {payment_intent['id']}")
            return {'status': 'failed', 'type': 'payment_failed'}
        
        elif event_type == 'refund.created':
            refund = event['data']['object']
            print(f"✅ Refund created: {refund['id']}")
            return {'status': 'success', 'type': 'refund_created'}
        
        elif event_type == 'payout.paid':
            payout = event['data']['object']
            print(f"✅ Payout completed: {payout['id']}")
            return {'status': 'success', 'type': 'payout_completed'}
        
        else:
            print(f"ℹ️ Unhandled event type: {event_type}")
            return {'status': 'ignored', 'type': event_type}
    
    def create_checkout_session(
        self,
        success_url: str,
        cancel_url: str,
        line_items: list,
        customer_email: str = None
    ) -> Dict:
        """Create a Stripe Checkout session"""
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=line_items,
                mode='payment',
                success_url=success_url,
                cancel_url=cancel_url,
                customer_email=customer_email
            )
            
            print(f"✅ Checkout session created: {session.id}")
            
            return {
                'id': session.id,
                'url': session.url
            }
        except stripe.error.StripeError as e:
            print(f"❌ Checkout session creation failed: {e}")
            raise Exception(f"Checkout creation failed: {str(e)}")


# Global payment service instance
payment_service = PaymentService()
