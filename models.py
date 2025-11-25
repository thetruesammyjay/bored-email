from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import List, Optional
from datetime import datetime, timezone


class EmailMessage(BaseModel):
    """
    Represents a single email message fetched from Gmail.
    
    Attributes:
        message_id: Unique identifier for the email
        sender: Email address of the sender
        recipients: List of recipient email addresses
        subject: Email subject line
        body: Full email body text
        date: Timestamp when email was received
        labels: Gmail labels/categories (API only)
        attachments: List of attachment filenames
    """
    message_id: str
    sender: EmailStr
    recipients: List[EmailStr]
    subject: str
    body: str
    date: datetime
    labels: Optional[List[str]] = Field(default_factory=list)
    attachments: Optional[List[str]] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "message_id": "abc123",
                "sender": "sender@example.com",
                "recipients": ["recipient@example.com"],
                "subject": "Project Update",
                "body": "Here's the latest update on our project...",
                "date": "2025-01-15T10:30:00Z",
                "labels": ["INBOX", "IMPORTANT"],
                "attachments": ["report.pdf"]
            }
        }


class EmailSummary(BaseModel):
    """
    Represents the AI-generated summary of an email.
    
    Attributes:
        message_id: ID of the original email
        sender: Email address of the sender
        subject: Email subject line
        key_points: Main points extracted from the email (2-5 items)
        action_items: Tasks that need attention
        priority: Urgency level (High/Medium/Low)
        date: Timestamp of the original email
    """
    message_id: str
    sender: EmailStr
    subject: str
    key_points: List[str] = Field(
        ..., 
        description="Main points from the email",
        min_length=1,
        max_length=10
    )
    action_items: List[str] = Field(
        default_factory=list,
        description="Required actions from the email",
        max_length=10
    )
    priority: str = Field(
        ..., 
        description="Priority classification: High, Medium, or Low"
    )
    date: datetime
    
    @field_validator('priority')
    @classmethod
    def validate_priority(cls, v: str) -> str:
        """Ensure priority is one of the valid values."""
        valid_priorities = ['High', 'Medium', 'Low']
        if v not in valid_priorities:
            raise ValueError(f'Priority must be one of: {", ".join(valid_priorities)}')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "message_id": "abc123",
                "sender": "boss@company.com",
                "subject": "Q4 Report Needed",
                "key_points": [
                    "Q4 financial report due by end of day",
                    "Include revenue projections and expenses"
                ],
                "action_items": [
                    "Complete Q4 financial report",
                    "Send to board members before 5 PM"
                ],
                "priority": "High",
                "date": "2025-01-15T10:30:00Z"
            }
        }


class DigestReport(BaseModel):
    """
    Represents the compiled digest of email summaries.
    
    Attributes:
        report_id: Unique identifier for this digest
        period: Time period (morning/evening)
        date: Timestamp when digest was generated
        email_count: Total number of emails in digest
        high_priority_count: Number of high-priority emails
        summaries: List of email summaries included
    """
    report_id: str = Field(
        default_factory=lambda: f"digest-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    )
    period: str = Field(..., description="Time period: 'morning' or 'evening'")
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    email_count: int = Field(..., ge=0, description="Total number of emails")
    high_priority_count: int = Field(..., ge=0, description="Number of high-priority emails")
    summaries: List[EmailSummary] = Field(default_factory=list)
    
    @field_validator('period')
    @classmethod
    def validate_period(cls, v: str) -> str:
        """Ensure period is either morning or evening."""
        valid_periods = ['morning', 'evening']
        if v.lower() not in valid_periods:
            raise ValueError(f'Period must be one of: {", ".join(valid_periods)}')
        return v.lower()
    
    @field_validator('high_priority_count')
    @classmethod
    def validate_high_priority_count(cls, v: int, info) -> int:
        """Ensure high priority count doesn't exceed total email count."""
        # Note: In Pydantic v2, we use info.data instead of values
        email_count = info.data.get('email_count', 0)
        if v > email_count:
            raise ValueError('High priority count cannot exceed email count')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "report_id": "digest-20250115-070000",
                "period": "morning",
                "date": "2025-01-15T07:00:00Z",
                "email_count": 15,
                "high_priority_count": 3,
                "summaries": []
            }
        }


class Config(BaseModel):
    """
    Application configuration settings.
    
    Attributes:
        gmail_user: Gmail account email address
        gmail_app_password: Gmail app-specific password
        openai_api_key: OpenAI API key for GPT
        team_recipients: List of email addresses to receive digests
        morning_cutoff_hours: Hours to look back for morning digest
        evening_cutoff_hours: Hours to look back for evening digest
        morning_schedule: Cron schedule for morning digest
        evening_schedule: Cron schedule for evening digest
        openai_model: OpenAI model to use (e.g., gpt-4, gpt-4o-mini)
        max_emails_per_digest: Maximum emails to include in one digest
    """
    gmail_user: EmailStr
    gmail_app_password: str = Field(..., min_length=16)
    openai_api_key: str = Field(..., min_length=20)
    team_recipients: List[EmailStr] = Field(..., min_length=1)
    morning_cutoff_hours: int = Field(default=12, ge=1, le=24)
    evening_cutoff_hours: int = Field(default=12, ge=1, le=24)
    morning_schedule: str = Field(default="0 7 * * *")
    evening_schedule: str = Field(default="0 21 * * *")
    openai_model: str = Field(default="gpt-4o-mini")
    max_emails_per_digest: int = Field(default=50, ge=1, le=100)
    
    @field_validator('morning_schedule', 'evening_schedule')
    @classmethod
    def validate_cron_schedule(cls, v: str) -> str:
        """Basic validation of cron schedule format."""
        parts = v.split()
        if len(parts) != 5:
            raise ValueError('Cron schedule must have 5 parts: minute hour day month weekday')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "gmail_user": "your.email@gmail.com",
                "gmail_app_password": "abcd efgh ijkl mnop",
                "openai_api_key": "sk-proj-...",
                "team_recipients": ["team@company.com"],
                "morning_cutoff_hours": 12,
                "evening_cutoff_hours": 12,
                "morning_schedule": "0 7 * * *",
                "evening_schedule": "0 21 * * *",
                "openai_model": "gpt-4o-mini",
                "max_emails_per_digest": 50
            }
        }