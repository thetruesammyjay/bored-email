import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List

from models import EmailSummary, DigestReport, Config

logger = logging.getLogger(__name__)


class EmailComposer:
    """
    Composes and sends email digests with beautiful HTML formatting.
    
    Creates professional, responsive email templates with priority-based
    organization and clear visual hierarchy.
    """
    
    def __init__(self, config: Config):
        """
        Initialize the email composer.
        
        Args:
            config: Application configuration
        """
        self.config = config
        logger.info("Email composer initialized")
    
    def create_digest_report(
        self, 
        summaries: List[EmailSummary], 
        period: str
    ) -> DigestReport:
        """
        Create a digest report from email summaries.
        
        Args:
            summaries: List of EmailSummary objects
            period: Either "morning" or "evening"
            
        Returns:
            DigestReport object
        """
        high_priority_count = sum(
            1 for summary in summaries 
            if summary.priority == "High"
        )
        
        report = DigestReport(
            period=period,
            email_count=len(summaries),
            high_priority_count=high_priority_count,
            summaries=summaries
        )
        
        logger.info(
            f"Created {period} digest report: "
            f"{len(summaries)} emails, {high_priority_count} high priority"
        )
        
        return report
    
    def format_html_email(self, digest: DigestReport) -> str:
        """
        Format the digest as a beautiful HTML email.
        
        Args:
            digest: DigestReport to format
            
        Returns:
            HTML string
        """
        period_name = "Morning" if digest.period == "morning" else "Evening"
        today = digest.date.strftime("%A, %B %d, %Y")
        
        # Build the HTML email
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{period_name} Email Digest</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #f5f5f5;
            color: #333;
        }}
        .container {{
            max-width: 800px;
            margin: 20px auto;
            background-color: #ffffff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }}
        .header {{
            padding: 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
            font-size: 28px;
            font-weight: 600;
        }}
        .header p {{
            margin: 5px 0;
            opacity: 0.9;
            font-size: 14px;
        }}
        .stats {{
            display: flex;
            gap: 20px;
            margin-top: 15px;
            padding-top: 15px;
            border-top: 1px solid rgba(255, 255, 255, 0.2);
        }}
        .stat {{
            background: rgba(255, 255, 255, 0.15);
            padding: 10px 15px;
            border-radius: 6px;
            font-size: 14px;
        }}
        .stat strong {{
            font-size: 20px;
            display: block;
            margin-bottom: 3px;
        }}
        .content {{
            padding: 30px;
        }}
        .empty-state {{
            text-align: center;
            padding: 60px 30px;
            color: #666;
        }}
        .empty-state-icon {{
            font-size: 48px;
            margin-bottom: 15px;
        }}
        .section-title {{
            font-size: 20px;
            font-weight: 600;
            margin: 30px 0 20px 0;
            padding-bottom: 10px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .section-title:first-child {{
            margin-top: 0;
        }}
        .section-title.high {{
            color: #e74c3c;
            border-bottom-color: #e74c3c;
        }}
        .section-title.medium {{
            color: #f39c12;
            border-bottom-color: #f39c12;
        }}
        .section-title.low {{
            color: #27ae60;
            border-bottom-color: #27ae60;
        }}
        .email-card {{
            margin-bottom: 20px;
            padding: 20px;
            border-left: 4px solid #ccc;
            background-color: #fafafa;
            border-radius: 0 6px 6px 0;
            transition: transform 0.2s;
        }}
        .email-card:hover {{
            transform: translateX(5px);
        }}
        .email-card.high {{
            border-left-color: #e74c3c;
            background-color: #fef5f5;
        }}
        .email-card.medium {{
            border-left-color: #f39c12;
            background-color: #fef9f3;
        }}
        .email-card.low {{
            border-left-color: #27ae60;
            background-color: #f4faf7;
        }}
        .email-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 12px;
        }}
        .email-sender {{
            font-weight: 600;
            color: #2c3e50;
            font-size: 14px;
        }}
        .email-time {{
            color: #7f8c8d;
            font-size: 12px;
        }}
        .email-subject {{
            font-size: 16px;
            font-weight: 600;
            margin: 8px 0;
            color: #2c3e50;
        }}
        .priority-tag {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-top: 8px;
        }}
        .priority-high {{
            background-color: #e74c3c;
            color: white;
        }}
        .priority-medium {{
            background-color: #f39c12;
            color: white;
        }}
        .priority-low {{
            background-color: #27ae60;
            color: white;
        }}
        .section {{
            margin-top: 15px;
        }}
        .section-label {{
            font-weight: 600;
            font-size: 13px;
            color: #555;
            margin-bottom: 8px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        ul {{
            margin: 0;
            padding-left: 20px;
        }}
        li {{
            margin-bottom: 6px;
            line-height: 1.5;
            color: #444;
        }}
        .action-items {{
            margin-top: 15px;
        }}
        .action-items .section-label {{
            color: #e74c3c;
        }}
        .action-items li {{
            color: #c0392b;
            font-weight: 500;
        }}
        .footer {{
            padding: 20px 30px;
            background-color: #f8f9fa;
            border-top: 1px solid #e9ecef;
            text-align: center;
            font-size: 12px;
            color: #6c757d;
        }}
        @media only screen and (max-width: 600px) {{
            .container {{
                margin: 0;
                border-radius: 0;
            }}
            .header {{
                padding: 20px;
            }}
            .content {{
                padding: 20px;
            }}
            .stats {{
                flex-direction: column;
                gap: 10px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📧 {period_name} Email Digest</h1>
            <p>{today}</p>
            <div class="stats">
                <div class="stat">
                    <strong>{digest.email_count}</strong>
                    <span>Total Emails</span>
                </div>
                <div class="stat">
                    <strong>{digest.high_priority_count}</strong>
                    <span>High Priority</span>
                </div>
            </div>
        </div>
        
        <div class="content">
"""
        
        # Handle empty digest
        if not digest.summaries:
            html += """
            <div class="empty-state">
                <div class="empty-state-icon">✨</div>
                <h2>Inbox Zero!</h2>
                <p>No new emails during this period. Enjoy the peace! 🎉</p>
            </div>
"""
        else:
            # Group emails by priority
            high_priority = [s for s in digest.summaries if s.priority == "High"]
            medium_priority = [s for s in digest.summaries if s.priority == "Medium"]
            low_priority = [s for s in digest.summaries if s.priority == "Low"]
            
            # High priority section
            if high_priority:
                html += '<h2 class="section-title high">⚠️ High Priority</h2>\n'
                for summary in high_priority:
                    html += self._format_email_card_html(summary)
            
            # Medium priority section
            if medium_priority:
                html += '<h2 class="section-title medium">📌 Medium Priority</h2>\n'
                for summary in medium_priority:
                    html += self._format_email_card_html(summary)
            
            # Low priority section
            if low_priority:
                html += '<h2 class="section-title low">📋 Low Priority</h2>\n'
                for summary in low_priority:
                    html += self._format_email_card_html(summary)
        
        # Close HTML
        html += """
        </div>
        
        <div class="footer">
            <p>Generated by Bored Email Digest System</p>
            <p>This is an automated digest. Please do not reply to this email.</p>
        </div>
    </div>
</body>
</html>
"""
        
        return html
    
    def _format_email_card_html(self, summary: EmailSummary) -> str:
        """
        Format a single email summary as an HTML card.
        
        Args:
            summary: EmailSummary to format
            
        Returns:
            HTML string for the email card
        """
        priority_class = summary.priority.lower()
        time_str = summary.date.strftime("%I:%M %p")
        
        html = f"""
        <div class="email-card {priority_class}">
            <div class="email-header">
                <div class="email-sender">{self._escape_html(summary.sender)}</div>
                <div class="email-time">{time_str}</div>
            </div>
            <div class="email-subject">{self._escape_html(summary.subject)}</div>
            <span class="priority-tag priority-{priority_class}">{summary.priority}</span>
            
            <div class="section">
                <div class="section-label">Key Points</div>
                <ul>
"""
        
        # Add key points
        for point in summary.key_points:
            html += f"                <li>{self._escape_html(point)}</li>\n"
        
        html += """
                </ul>
            </div>
"""
        
        # Add action items if present
        if summary.action_items:
            html += """
            <div class="action-items">
                <div class="section-label">⚡ Action Required</div>
                <ul>
"""
            for action in summary.action_items:
                html += f"                <li>{self._escape_html(action)}</li>\n"
            
            html += """
                </ul>
            </div>
"""
        
        html += "        </div>\n"
        
        return html
    
    def _escape_html(self, text: str) -> str:
        """
        Escape HTML special characters.
        
        Args:
            text: Text to escape
            
        Returns:
            Escaped text
        """
        return (text
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;"))
    
    def send_email(self, digest: DigestReport) -> bool:
        """
        Send the digest email to all recipients.
        
        Args:
            digest: DigestReport to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        period_name = "Morning" if digest.period == "morning" else "Evening"
        today = digest.date.strftime("%B %d, %Y")
        
        logger.info(f"Preparing to send {period_name} digest to {len(self.config.team_recipients)} recipients")
        
        try:
            # Create message container
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"📧 {period_name} Email Digest - {today}"
            msg['From'] = self.config.gmail_user
            msg['To'] = ", ".join(self.config.team_recipients)
            
            # Create HTML email body
            html_body = self.format_html_email(digest)
            msg.attach(MIMEText(html_body, 'html'))
            
            # Connect to Gmail SMTP server and send
            logger.debug("Connecting to SMTP server...")
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.config.gmail_user, self.config.gmail_app_password)
                server.sendmail(
                    self.config.gmail_user,
                    self.config.team_recipients,
                    msg.as_string()
                )
            
            logger.info(f"✓ {period_name} digest sent successfully to {len(self.config.team_recipients)} recipients")
            return True
        
        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {str(e)}")
            logger.error("Please check your Gmail credentials and app password")
            return False
        
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error while sending email: {str(e)}")
            return False
        
        except Exception as e:
            logger.error(f"Unexpected error sending email: {str(e)}")
            return False