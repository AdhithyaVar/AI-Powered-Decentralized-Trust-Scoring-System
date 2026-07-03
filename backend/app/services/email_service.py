"""
Email Service
Complete email functionality for notifications and alerts
"""

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import smtplib
from typing import List, Optional
from jinja2 import Template
import os


class EmailService:
    """Complete email service with templates and attachments"""
    
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.sender_email = os.getenv('SENDER_EMAIL', 'noreply@trustscore.com')
        self.sender_password = os.getenv('SENDER_PASSWORD', '')
        self.sender_name = os.getenv('SENDER_NAME', 'Trust Scoring System')
    
    def _create_connection(self):
        """Create SMTP connection"""
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            if self.sender_password:
                server.login(self.sender_email, self.sender_password)
            return server
        except Exception as e:
            print(f"❌ Email connection failed: {e}")
            return None
    
    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List[str]] = None
    ) -> bool:
        """Send email with optional HTML and attachments"""
        
        message = MIMEMultipart('alternative')
        message['From'] = f"{self.sender_name} <{self.sender_email}>"
        message['To'] = to_email
        message['Subject'] = subject
        
        # Add plain text and HTML versions
        message.attach(MIMEText(body, 'plain'))
        if html_body:
            message.attach(MIMEText(html_body, 'html'))
        
        # Add attachments
        if attachments:
            for filepath in attachments:
                try:
                    with open(filepath, 'rb') as f:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename={os.path.basename(filepath)}'
                        )
                        message.attach(part)
                except Exception as e:
                    print(f"⚠️ Failed to attach {filepath}: {e}")
        
        # Send email
        server = self._create_connection()
        if not server:
            print(f"📧 Email not sent (no SMTP config): {to_email}")
            return False
        
        try:
            server.send_message(message)
            server.quit()
            print(f"✅ Email sent to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Failed to send email to {to_email}: {e}")
            return False
    
    # Email templates
    
    def send_welcome_email(self, to_email: str, username: str, user_type: str):
        """Send welcome email to new users"""
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #4F46E5;">Welcome to Trust Scoring System!</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>Thank you for registering as a <strong>{user_type}</strong>.</p>
            <p>Your account has been successfully created. You can now:</p>
            <ul>
                <li>Build your trust score</li>
                <li>Connect with {'clients' if user_type == 'freelancer' else 'freelancers'}</li>
                <li>Manage projects securely</li>
            </ul>
            <p>Get started by logging in: <a href="http://localhost:3000/login">Login Now</a></p>
            <p>Best regards,<br><strong>Trust Scoring Team</strong></p>
        </body>
        </html>
        """
        
        body = f"Welcome {username}! Thank you for joining Trust Scoring System as a {user_type}."
        
        return self.send_email(
            to_email=to_email,
            subject="Welcome to Trust Scoring System!",
            body=body,
            html_body=html_body
        )
    
    def send_trust_score_update(self, to_email: str, username: str, old_score: float, new_score: float):
        """Notify user about trust score change"""
        change = new_score - old_score
        emoji = "📈" if change > 0 else "📉"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #4F46E5;">{emoji} Trust Score Updated</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>Your trust score has been updated:</p>
            <div style="background: #F3F4F6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <p style="font-size: 24px; margin: 0;">
                    <span style="color: #6B7280;">{old_score:.1f}</span> 
                    → 
                    <span style="color: {'#10B981' if change > 0 else '#EF4444'}; font-weight: bold;">{new_score:.1f}</span>
                </p>
                <p style="color: {'#10B981' if change > 0 else '#EF4444'}; margin: 5px 0 0 0;">
                    {'+' if change > 0 else ''}{change:.1f} points
                </p>
            </div>
            <p>Keep up the great work!</p>
            <p><a href="http://localhost:3000/trust-score">View Details</a></p>
        </body>
        </html>
        """
        
        return self.send_email(
            to_email=to_email,
            subject=f"{emoji} Your Trust Score Updated: {new_score:.1f}",
            body=f"Your trust score updated from {old_score} to {new_score}",
            html_body=html_body
        )
    
    def send_project_notification(self, to_email: str, username: str, project_title: str, status: str):
        """Notify about project status change"""
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #4F46E5;">Project Update</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>Project status has been updated:</p>
            <div style="background: #F3F4F6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Project:</strong> {project_title}</p>
                <p><strong>Status:</strong> <span style="color: #4F46E5;">{status.upper()}</span></p>
            </div>
            <p><a href="http://localhost:3000/projects">View Project</a></p>
        </body>
        </html>
        """
        
        return self.send_email(
            to_email=to_email,
            subject=f"Project Update: {project_title}",
            body=f"Project '{project_title}' status: {status}",
            html_body=html_body
        )
    
    def send_payment_notification(self, to_email: str, username: str, amount: float, project_title: str):
        """Notify about payment received"""
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #10B981;">💰 Payment Received</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>Great news! You've received a payment.</p>
            <div style="background: #F3F4F6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Amount:</strong> <span style="color: #10B981; font-size: 24px; font-weight: bold;">${amount:.2f}</span></p>
                <p><strong>Project:</strong> {project_title}</p>
            </div>
            <p><a href="http://localhost:3000/dashboard">View Dashboard</a></p>
        </body>
        </html>
        """
        
        return self.send_email(
            to_email=to_email,
            subject=f"💰 Payment Received: ${amount:.2f}",
            body=f"You received ${amount:.2f} for project '{project_title}'",
            html_body=html_body
        )
    
    def send_dispute_notification(self, to_email: str, username: str, dispute_id: int, status: str):
        """Notify about dispute resolution"""
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #4F46E5;">Dispute Update</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>Your dispute has been updated:</p>
            <div style="background: #F3F4F6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Dispute ID:</strong> #{dispute_id}</p>
                <p><strong>Status:</strong> {status}</p>
            </div>
            <p><a href="http://localhost:3000/disputes/{dispute_id}">View Dispute</a></p>
        </body>
        </html>
        """
        
        return self.send_email(
            to_email=to_email,
            subject=f"Dispute #{dispute_id} Update",
            body=f"Dispute #{dispute_id} status: {status}",
            html_body=html_body
        )
    
    def send_password_reset(self, to_email: str, username: str, reset_token: str):
        """Send password reset email"""
        reset_link = f"http://localhost:3000/reset-password?token={reset_token}"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #4F46E5;">Password Reset Request</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>We received a request to reset your password.</p>
            <p>Click the button below to reset your password:</p>
            <p style="margin: 30px 0;">
                <a href="{reset_link}" style="background: #4F46E5; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">
                    Reset Password
                </a>
            </p>
            <p style="color: #6B7280; font-size: 14px;">
                This link will expire in 1 hour.<br>
                If you didn't request this, please ignore this email.
            </p>
        </body>
        </html>
        """
        
        return self.send_email(
            to_email=to_email,
            subject="Reset Your Password",
            body=f"Reset your password: {reset_link}",
            html_body=html_body
        )


# Global email service instance
email_service = EmailService()
