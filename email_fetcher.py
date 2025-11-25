import os
import base64
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import List, Optional
import email
from email.header import decode_header
import email.utils

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import imaplib

from models import EmailMessage, Config

logger = logging.getLogger(__name__)


class EmailFetcher:
    """
    Fetches emails from Gmail using either Gmail API or IMAP protocol.
    
    Supports both modern Gmail API (OAuth2) and traditional IMAP (app password).
    Includes retry logic and comprehensive error handling.
    """
    
    # Gmail API scopes
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
    
    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds
    
    def __init__(self, config: Config, use_api: bool = False):
        """
        Initialize the email fetcher.
        
        Args:
            config: Application configuration
            use_api: If True, use Gmail API; if False, use IMAP
        """
        self.config = config
        self.use_api = use_api
        self.service = None
        
        if use_api:
            self._setup_gmail_api()
            logger.info("Email fetcher initialized with Gmail API")
        else:
            logger.info("Email fetcher initialized with IMAP")
    
    def _decode_text(self, text_bytes, charset: Optional[str] = None) -> str:
        """
        Decode text with multiple encoding fallbacks.
        
        Args:
            text_bytes: Bytes to decode
            charset: Preferred charset
            
        Returns:
            Decoded string
        """
        if isinstance(text_bytes, str):
            return text_bytes
        
        # Build list of encodings to try
        encodings = [charset] if charset else []
        encodings.extend(['utf-8', 'latin-1', 'iso-8859-1', 'windows-1252', 'ascii'])
        
        # Remove None and duplicate values
        encodings = list(dict.fromkeys(enc for enc in encodings if enc))
        
        # Try each encoding
        for encoding in encodings:
            try:
                return text_bytes.decode(encoding)
            except (UnicodeDecodeError, LookupError, AttributeError):
                continue
        
        # Last resort: use replacement character for invalid bytes
        logger.warning("Failed to decode with all encodings, using 'replace' mode")
        return text_bytes.decode('utf-8', errors='replace')
    
    def _setup_gmail_api(self):
        """
        Set up Gmail API credentials and build service.
        
        Raises:
            FileNotFoundError: If credentials.json is not found
            Exception: If authentication fails
        """
        try:
            creds = None
            
            # Load existing token
            if os.path.exists('token.json'):
                creds = Credentials.from_authorized_user_file('token.json', self.SCOPES)
            
            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    logger.info("Refreshing expired credentials")
                    creds.refresh(Request())
                else:
                    if not os.path.exists('credentials.json'):
                        raise FileNotFoundError(
                            "credentials.json not found. "
                            "Please download it from Google Cloud Console."
                        )
                    
                    logger.info("Starting OAuth flow for new credentials")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        'credentials.json', 
                        self.SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                
                # Save credentials for future use
                with open('token.json', 'w') as token:
                    token.write(creds.to_json())
                    logger.info("Saved new credentials to token.json")
            
            # Build Gmail API service
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail API service initialized successfully")
            
        except FileNotFoundError as e:
            logger.error(str(e))
            raise
        except Exception as e:
            logger.error(f"Failed to setup Gmail API: {str(e)}")
            raise
    
    def _extract_email_body(self, msg) -> str:
        """
        Extract email body from email message with proper encoding handling.
        
        Args:
            msg: Email message object
            
        Returns:
            Extracted email body text
        """
        body = ""
        
        try:
            if msg.is_multipart():
                # Handle multipart messages
                for part in msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition", ""))
                    
                    # Skip attachments
                    if "attachment" in content_disposition:
                        continue
                    
                    # Get text content (prefer plain text over HTML)
                    if content_type == "text/plain":
                        try:
                            payload = part.get_payload(decode=True)
                            if payload:
                                charset = part.get_content_charset()
                                body = self._decode_text(payload, charset)
                                # If we found plain text, use it and stop
                                if body.strip():
                                    break
                        except Exception as e:
                            logger.debug(f"Error decoding plain text part: {str(e)}")
                    
                    elif content_type == "text/html" and not body:
                        # Only use HTML if we haven't found plain text yet
                        try:
                            payload = part.get_payload(decode=True)
                            if payload:
                                charset = part.get_content_charset()
                                body = self._decode_text(payload, charset)
                        except Exception as e:
                            logger.debug(f"Error decoding HTML part: {str(e)}")
            else:
                # Handle non-multipart messages
                try:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        charset = msg.get_content_charset()
                        body = self._decode_text(payload, charset)
                except Exception as e:
                    logger.warning(f"Error decoding email body: {str(e)}")
        
        except Exception as e:
            logger.error(f"Error extracting email body: {str(e)}")
        
        return body.strip()
    
    def fetch_recent_emails_api(self, hours_back: int) -> List[EmailMessage]:
        """
        Fetch emails from the past N hours using Gmail API.
        
        Args:
            hours_back: Number of hours to look back
            
        Returns:
            List of EmailMessage objects
        """
        if not self.service:
            raise ValueError("Gmail API service not initialized")
        
        logger.info(f"Fetching emails from last {hours_back} hours using Gmail API")
        
        try:
            # Calculate time window
            time_back = datetime.now(timezone.utc) - timedelta(hours=hours_back)
            query = f"after:{int(time_back.timestamp())}"
            
            # Get message list with retry logic
            for attempt in range(self.MAX_RETRIES):
                try:
                    results = self.service.users().messages().list(
                        userId='me',
                        q=query,
                        maxResults=self.config.max_emails_per_digest
                    ).execute()
                    break
                except HttpError as e:
                    if attempt < self.MAX_RETRIES - 1:
                        logger.warning(f"API request failed (attempt {attempt + 1}), retrying...")
                        time.sleep(self.RETRY_DELAY)
                    else:
                        raise
            
            messages = results.get('messages', [])
            logger.info(f"Found {len(messages)} messages")
            
            if not messages:
                return []
            
            email_messages = []
            
            for idx, msg in enumerate(messages, 1):
                try:
                    logger.debug(f"Processing message {idx}/{len(messages)}: {msg['id']}")
                    
                    # Get full message details
                    msg_details = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()
                    
                    # Extract headers
                    headers = {
                        h['name'].lower(): h['value'] 
                        for h in msg_details['payload']['headers']
                    }
                    
                    subject = headers.get('subject', '(No Subject)')
                    sender = headers.get('from', 'unknown')
                    date_str = headers.get('date', '')
                    
                    # Parse date
                    try:
                        email_date = email.utils.parsedate_to_datetime(date_str)
                        if email_date.tzinfo is None:
                            email_date = email_date.replace(tzinfo=timezone.utc)
                    except Exception as e:
                        logger.debug(f"Failed to parse date '{date_str}': {e}")
                        email_date = datetime.now(timezone.utc)
                    
                    # Extract recipients
                    to_field = headers.get('to', '')
                    recipients = [
                        addr.strip() 
                        for addr in to_field.split(',') 
                        if addr.strip()
                    ]
                    
                    # Extract body
                    body = ""
                    try:
                        payload = msg_details['payload']
                        
                        if 'parts' in payload:
                            # Multipart message
                            for part in payload['parts']:
                                if part['mimeType'] == 'text/plain':
                                    body_data = part['body'].get('data', '')
                                    if body_data:
                                        decoded_bytes = base64.urlsafe_b64decode(body_data)
                                        body = self._decode_text(decoded_bytes)
                                        if body.strip():
                                            break
                            
                            # Fallback to HTML if no plain text found
                            if not body:
                                for part in payload['parts']:
                                    if part['mimeType'] == 'text/html':
                                        body_data = part['body'].get('data', '')
                                        if body_data:
                                            decoded_bytes = base64.urlsafe_b64decode(body_data)
                                            body = self._decode_text(decoded_bytes)
                                            break
                        else:
                            # Simple message
                            body_data = payload['body'].get('data', '')
                            if body_data:
                                decoded_bytes = base64.urlsafe_b64decode(body_data)
                                body = self._decode_text(decoded_bytes)
                    
                    except Exception as e:
                        logger.warning(f"Error extracting body from {msg['id']}: {str(e)}")
                    
                    # Create EmailMessage object
                    email_messages.append(
                        EmailMessage(
                            message_id=msg['id'],
                            sender=sender,
                            recipients=recipients,
                            subject=subject,
                            body=body,
                            date=email_date,
                            labels=msg_details.get('labelIds', [])
                        )
                    )
                
                except Exception as e:
                    logger.error(f"Error processing email {msg['id']}: {str(e)}")
                    continue
            
            logger.info(f"Successfully processed {len(email_messages)} emails")
            return email_messages
        
        except Exception as e:
            logger.error(f"Failed to fetch emails via API: {str(e)}")
            return []
    
    def fetch_recent_emails_imap(self, hours_back: int) -> List[EmailMessage]:
        """
        Fetch emails from the past N hours using IMAP protocol.
        
        Args:
            hours_back: Number of hours to look back
            
        Returns:
            List of EmailMessage objects
        """
        logger.info(f"Fetching emails from last {hours_back} hours using IMAP")
        emails = []
        mail = None
        
        try:
            # Connect to Gmail IMAP server
            mail = imaplib.IMAP4_SSL('imap.gmail.com', 993)
            mail.login(self.config.gmail_user, self.config.gmail_app_password)
            mail.select('inbox')
            
            logger.debug("Successfully connected to IMAP server")
            
            # Calculate time window
            time_back = datetime.now(timezone.utc) - timedelta(hours=hours_back)
            date_string = time_back.strftime('%d-%b-%Y')
            
            # Search for emails
            status, messages = mail.search(None, f'(SINCE {date_string})')
            
            if status != "OK":
                logger.error("Failed to search for emails")
                return emails
            
            email_ids = messages[0].split()
            
            if not email_ids:
                logger.info("No emails found in the specified time range")
                return emails
            
            # Limit to max emails (get most recent)
            email_ids = email_ids[-min(len(email_ids), self.config.max_emails_per_digest):]
            logger.info(f"Found {len(email_ids)} messages to process")
            
            for idx, e_id in enumerate(email_ids, 1):
                try:
                    logger.debug(f"Processing message {idx}/{len(email_ids)}")
                    
                    # Fetch the email
                    status, msg_data = mail.fetch(e_id, '(RFC822)')
                    
                    if status != "OK":
                        logger.warning(f"Failed to fetch email with ID {e_id}")
                        continue
                    
                    for response in msg_data:
                        if not isinstance(response, tuple):
                            continue
                        
                        # Parse the email
                        msg = email.message_from_bytes(response[1])
                        
                        # Extract and decode subject
                        subject = ""
                        subject_header = msg['Subject']
                        if subject_header:
                            for decoded_text, charset in decode_header(subject_header):
                                if isinstance(decoded_text, bytes):
                                    subject += self._decode_text(decoded_text, charset)
                                else:
                                    subject += str(decoded_text or '')
                        
                        # Extract sender
                        sender = msg['From'] or 'unknown'
                        
                        # Parse date
                        date_str = msg['Date']
                        try:
                            email_date = email.utils.parsedate_to_datetime(date_str)
                            if email_date.tzinfo is None:
                                email_date = email_date.replace(tzinfo=timezone.utc)
                        except Exception as e:
                            logger.debug(f"Failed to parse date: {e}")
                            email_date = datetime.now(timezone.utc)
                        
                        # Extract recipients
                        to_header = msg['To']
                        recipients = []
                        if to_header:
                            recipients = [
                                r.strip() 
                                for r in to_header.split(',') 
                                if r.strip()
                            ]
                        
                        # Extract body
                        body = self._extract_email_body(msg)
                        
                        # Extract attachments
                        attachments = []
                        if msg.is_multipart():
                            for part in msg.walk():
                                content_disposition = part.get("Content-Disposition", "")
                                if "attachment" in content_disposition:
                                    filename = part.get_filename()
                                    if filename:
                                        attachments.append(filename)
                        
                        # Create EmailMessage object
                        email_obj = EmailMessage(
                            message_id=e_id.decode(),
                            sender=sender,
                            recipients=recipients,
                            subject=subject,
                            body=body,
                            date=email_date,
                            attachments=attachments
                        )
                        
                        emails.append(email_obj)
                        break  # Only process first part of response
                
                except Exception as e:
                    logger.error(f"Error processing email {e_id}: {str(e)}")
                    continue
            
            logger.info(f"Successfully processed {len(emails)} emails")
        
        except imaplib.IMAP4.error as e:
            logger.error(f"IMAP authentication error: {str(e)}")
            logger.error("Please check your Gmail credentials and app password")
        except Exception as e:
            logger.error(f"Error in IMAP email fetching: {str(e)}")
        finally:
            # Always close and logout
            if mail:
                try:
                    mail.close()
                    mail.logout()
                except:
                    pass
        
        return emails
    
    def fetch_emails(self, hours_back: int) -> List[EmailMessage]:
        """
        Main method to fetch emails using either API or IMAP.
        
        Args:
            hours_back: Number of hours to look back
            
        Returns:
            List of EmailMessage objects
        """
        try:
            if self.use_api:
                return self.fetch_recent_emails_api(hours_back)
            else:
                return self.fetch_recent_emails_imap(hours_back)
        except Exception as e:
            logger.error(f"Error fetching emails: {str(e)}")
            return []