import logging
import json
import time
from typing import List
import openai
from openai import OpenAI

from models import EmailMessage, EmailSummary, Config

logger = logging.getLogger(__name__)


class EmailSummarizer:
    """
    Uses OpenAI to analyze and summarize emails.
    
    Extracts key points, action items, and assigns priority levels
    to help users quickly understand what's important.
    """
    
    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds
    
    def __init__(self, config: Config):
        """
        Initialize the email summarizer.
        
        Args:
            config: Application configuration with OpenAI settings
        """
        self.config = config
        self.client = OpenAI(api_key=config.openai_api_key)
        self.model = config.openai_model
        
        logger.info(f"Email summarizer initialized with model: {self.model}")
    
    def summarize_email(self, email: EmailMessage) -> EmailSummary:
        """
        Summarize a single email using OpenAI.
        
        Args:
            email: EmailMessage object to summarize
            
        Returns:
            EmailSummary object with extracted information
            
        Raises:
            Exception: If OpenAI API call fails after retries
        """
        logger.debug(f"Summarizing email from {email.sender}: {email.subject}")
        
        # Construct the prompt
        prompt = self._build_prompt(email)
        
        # Call OpenAI API with retry logic
        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    response_format={"type": "json_object"},
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are an expert email analyst. Your job is to summarize "
                                "emails concisely, extract actionable items, and determine priority. "
                                "Be direct and focus only on what matters. Extract 2-5 key points "
                                "maximum. Identify clear action items if any exist. "
                                "Assess priority based on urgency, importance, and potential impact."
                            )
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=0.3,  # Lower temperature for more consistent results
                    max_tokens=500
                )
                
                # Parse the response
                summary_content = response.choices[0].message.content
                summary_data = self._parse_summary(summary_content)
                
                # Create and return EmailSummary
                return EmailSummary(
                    message_id=email.message_id,
                    sender=email.sender,
                    subject=email.subject,
                    key_points=summary_data.get("key_points", []),
                    action_items=summary_data.get("action_items", []),
                    priority=summary_data.get("priority", "Low"),
                    date=email.date
                )
            
            except openai.RateLimitError as e:
                if attempt < self.MAX_RETRIES - 1:
                    logger.warning(f"Rate limit hit (attempt {attempt + 1}), waiting...")
                    time.sleep(self.RETRY_DELAY * (attempt + 1))  # Exponential backoff
                else:
                    logger.error(f"Rate limit exceeded after {self.MAX_RETRIES} attempts")
                    raise
            
            except openai.APIError as e:
                if attempt < self.MAX_RETRIES - 1:
                    logger.warning(f"API error (attempt {attempt + 1}): {str(e)}")
                    time.sleep(self.RETRY_DELAY)
                else:
                    logger.error(f"API error after {self.MAX_RETRIES} attempts: {str(e)}")
                    raise
            
            except Exception as e:
                logger.error(f"Unexpected error summarizing email: {str(e)}")
                raise
        
        # This should never be reached due to raise in loops, but just in case
        raise Exception("Failed to summarize email after all retries")
    
    def _build_prompt(self, email: EmailMessage) -> str:
        """
        Build the prompt for OpenAI summarization.
        
        Args:
            email: EmailMessage to create prompt for
            
        Returns:
            Formatted prompt string
        """
        # Truncate very long emails to avoid token limits
        max_body_length = 3000
        body = email.body[:max_body_length]
        if len(email.body) > max_body_length:
            body += "\n...[email truncated]"
        
        prompt = f"""
Analyze this email and provide a structured summary.

FROM: {email.sender}
SUBJECT: {email.subject}
DATE: {email.date.strftime('%Y-%m-%d %H:%M')}
BODY:
{body}

Provide your analysis in the following JSON format:
{{
    "key_points": [
        "First key point from the email",
        "Second key point",
        "Third key point (if applicable)"
    ],
    "action_items": [
        "Clear action item if any exists",
        "Another action item (if applicable)"
    ],
    "priority": "High|Medium|Low"
}}

Priority Guidelines:
- High: Urgent deadlines, critical issues, important requests requiring immediate action
- Medium: Time-sensitive but not urgent, important information, moderate requests
- Low: FYI, newsletters, updates with no immediate action needed

Key Points Guidelines:
- Extract 2-5 most important points only
- Be concise and specific
- Focus on actionable information and key decisions
- Ignore pleasantries and unnecessary details

Action Items Guidelines:
- Only include clear, actionable tasks
- Be specific about what needs to be done
- Empty array if no actions required
"""
        return prompt
    
    def _parse_summary(self, summary_content: str) -> dict:
        """
        Parse the OpenAI response into structured data.
        
        Args:
            summary_content: JSON string from OpenAI
            
        Returns:
            Dictionary with key_points, action_items, and priority
        """
        try:
            summary_data = json.loads(summary_content)
            
            # Validate and clean the data
            key_points = summary_data.get("key_points", [])
            action_items = summary_data.get("action_items", [])
            priority = summary_data.get("priority", "Low")
            
            # Ensure key_points is a list and not empty
            if not isinstance(key_points, list):
                key_points = [str(key_points)]
            if not key_points:
                key_points = ["No key points extracted"]
            
            # Ensure action_items is a list
            if not isinstance(action_items, list):
                action_items = [str(action_items)] if action_items else []
            
            # Validate priority
            valid_priorities = ["High", "Medium", "Low"]
            if priority not in valid_priorities:
                logger.warning(f"Invalid priority '{priority}', defaulting to Low")
                priority = "Low"
            
            return {
                "key_points": key_points,
                "action_items": action_items,
                "priority": priority
            }
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {str(e)}")
            logger.debug(f"Response content: {summary_content}")
            
            # Return fallback data
            return {
                "key_points": ["Failed to parse email summary"],
                "action_items": [],
                "priority": "Low"
            }
    
    def summarize_emails(self, emails: List[EmailMessage]) -> List[EmailSummary]:
        """
        Summarize a list of emails.
        
        Args:
            emails: List of EmailMessage objects
            
        Returns:
            List of EmailSummary objects, sorted by priority and date
        """
        if not emails:
            logger.info("No emails to summarize")
            return []
        
        logger.info(f"Summarizing {len(emails)} emails...")
        
        summaries = []
        failed_count = 0
        
        for idx, email in enumerate(emails, 1):
            try:
                logger.debug(f"Processing email {idx}/{len(emails)}")
                summary = self.summarize_email(email)
                summaries.append(summary)
                
                # Small delay to avoid rate limiting
                if idx < len(emails):
                    time.sleep(0.5)
            
            except Exception as e:
                logger.error(
                    f"Failed to summarize email {email.message_id} "
                    f"from {email.sender}: {str(e)}"
                )
                failed_count += 1
                
                # Create a fallback summary
                fallback_summary = EmailSummary(
                    message_id=email.message_id,
                    sender=email.sender,
                    subject=email.subject,
                    key_points=[f"Error processing email: {email.subject}"],
                    action_items=[],
                    priority="Low",
                    date=email.date
                )
                summaries.append(fallback_summary)
        
        if failed_count > 0:
            logger.warning(f"Failed to summarize {failed_count} out of {len(emails)} emails")
        
        # Sort summaries by priority (High > Medium > Low), then by date (newest first)
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        summaries.sort(
            key=lambda x: (priority_order.get(x.priority, 3), -x.date.timestamp())
        )
        
        logger.info(
            f"Successfully summarized {len(summaries)} emails - "
            f"High: {sum(1 for s in summaries if s.priority == 'High')}, "
            f"Medium: {sum(1 for s in summaries if s.priority == 'Medium')}, "
            f"Low: {sum(1 for s in summaries if s.priority == 'Low')}"
        )
        
        return summaries