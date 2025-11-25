import os
import sys
import argparse
import logging
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from models import Config
from email_fetcher import EmailFetcher
from email_summarizer import EmailSummarizer
from email_composer import EmailComposer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("email_digest.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EmailDigestApp:
    """
    Main application class that orchestrates the email digest process.
    
    This class coordinates between the EmailFetcher, EmailSummarizer, and
    EmailComposer to create and send automated email digests.
    """
    
    def __init__(self, env_path: str = ".env", use_api: bool = False):
        """
        Initialize the application with configuration.
        
        Args:
            env_path: Path to the .env configuration file
            use_api: Whether to use Gmail API (True) or IMAP (False)
        """
        self.config = self._load_config(env_path)
        self.use_api = use_api
        self.fetcher = EmailFetcher(self.config, use_api=use_api)
        self.summarizer = EmailSummarizer(self.config)
        self.composer = EmailComposer(self.config)
        self.scheduler = BlockingScheduler()
        
        logger.info(f"EmailDigestApp initialized with {'Gmail API' if use_api else 'IMAP'}")
    
    def _load_config(self, env_path: str) -> Config:
        """
        Load configuration from .env file.
        
        Args:
            env_path: Path to the .env file
            
        Returns:
            Config object with all application settings
            
        Raises:
            ValueError: If required environment variables are missing
        """
        try:
            # Load environment variables
            if os.path.exists(env_path):
                load_dotenv(env_path)
                logger.info(f"Loaded environment from {env_path}")
            else:
                load_dotenv()
                logger.warning(f".env file not found at {env_path}, using system environment")
            
            # Parse team recipients
            team_recipients_str = os.getenv("TEAM_RECIPIENTS", "")
            if not team_recipients_str:
                raise ValueError("TEAM_RECIPIENTS not set in environment")
            
            team_recipients = [
                email.strip() 
                for email in team_recipients_str.split(",") 
                if email.strip()
            ]
            
            # Validate required fields
            required_vars = ["GMAIL_USER", "GMAIL_APP_PASSWORD", "OPENAI_API_KEY"]
            missing_vars = [var for var in required_vars if not os.getenv(var)]
            
            if missing_vars:
                raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
            
            # Create and return config
            return Config(
                gmail_user=os.getenv("GMAIL_USER"),
                gmail_app_password=os.getenv("GMAIL_APP_PASSWORD"),
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                team_recipients=team_recipients,
                morning_cutoff_hours=int(os.getenv("MORNING_CUTOFF_HOURS", "12")),
                evening_cutoff_hours=int(os.getenv("EVENING_CUTOFF_HOURS", "12")),
                morning_schedule=os.getenv("MORNING_SCHEDULE", "0 7 * * *"),
                evening_schedule=os.getenv("EVENING_SCHEDULE", "0 21 * * *"),
                openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                max_emails_per_digest=int(os.getenv("MAX_EMAILS_PER_DIGEST", "50"))
            )
            
        except ValueError as e:
            logger.error(f"Configuration error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error loading configuration: {str(e)}")
            raise
    
    def process_morning_digest(self) -> bool:
        """
        Process and send the morning email digest.
        
        Returns:
            True if digest was sent successfully, False otherwise
        """
        logger.info("=" * 50)
        logger.info("Starting morning email digest process")
        logger.info("=" * 50)
        
        try:
            # Fetch emails
            emails = self.fetcher.fetch_emails(self.config.morning_cutoff_hours)
            logger.info(f"Fetched {len(emails)} emails for morning digest")
            
            # Handle case with no emails
            if not emails:
                logger.info("No emails to process for morning digest")
                # Still send an empty digest to confirm system is working
                digest = self.composer.create_digest_report([], "morning")
                self.composer.send_email(digest)
                return True
            
            # Summarize emails
            logger.info("Generating AI summaries...")
            summaries = self.summarizer.summarize_emails(emails)
            logger.info(f"Generated {len(summaries)} summaries")
            logger.info(f"Priority breakdown: "
                       f"High={sum(1 for s in summaries if s.priority == 'High')}, "
                       f"Medium={sum(1 for s in summaries if s.priority == 'Medium')}, "
                       f"Low={sum(1 for s in summaries if s.priority == 'Low')}")
            
            # Create and send digest
            digest = self.composer.create_digest_report(summaries, "morning")
            success = self.composer.send_email(digest)
            
            if success:
                logger.info("✓ Morning digest email sent successfully")
            else:
                logger.error("✗ Failed to send morning digest email")
            
            return success
            
        except Exception as e:
            logger.error(f"Error processing morning digest: {str(e)}", exc_info=True)
            return False
    
    def process_evening_digest(self) -> bool:
        """
        Process and send the evening email digest.
        
        Returns:
            True if digest was sent successfully, False otherwise
        """
        logger.info("=" * 50)
        logger.info("Starting evening email digest process")
        logger.info("=" * 50)
        
        try:
            # Fetch emails
            emails = self.fetcher.fetch_emails(self.config.evening_cutoff_hours)
            logger.info(f"Fetched {len(emails)} emails for evening digest")
            
            # Handle case with no emails
            if not emails:
                logger.info("No emails to process for evening digest")
                # Still send an empty digest to confirm system is working
                digest = self.composer.create_digest_report([], "evening")
                self.composer.send_email(digest)
                return True
            
            # Summarize emails
            logger.info("Generating AI summaries...")
            summaries = self.summarizer.summarize_emails(emails)
            logger.info(f"Generated {len(summaries)} summaries")
            logger.info(f"Priority breakdown: "
                       f"High={sum(1 for s in summaries if s.priority == 'High')}, "
                       f"Medium={sum(1 for s in summaries if s.priority == 'Medium')}, "
                       f"Low={sum(1 for s in summaries if s.priority == 'Low')}")
            
            # Create and send digest
            digest = self.composer.create_digest_report(summaries, "evening")
            success = self.composer.send_email(digest)
            
            if success:
                logger.info("✓ Evening digest email sent successfully")
            else:
                logger.error("✗ Failed to send evening digest email")
            
            return success
            
        except Exception as e:
            logger.error(f"Error processing evening digest: {str(e)}", exc_info=True)
            return False
    
    def schedule_jobs(self):
        """Schedule the morning and evening digest jobs using cron triggers."""
        try:
            # Schedule morning digest
            self.scheduler.add_job(
                self.process_morning_digest,
                CronTrigger.from_crontab(self.config.morning_schedule),
                id='morning_digest',
                name='Morning Email Digest',
                replace_existing=True
            )
            
            # Schedule evening digest
            self.scheduler.add_job(
                self.process_evening_digest,
                CronTrigger.from_crontab(self.config.evening_schedule),
                id='evening_digest',
                name='Evening Email Digest',
                replace_existing=True
            )
            
            logger.info(f"✓ Scheduled morning digest: {self.config.morning_schedule}")
            logger.info(f"✓ Scheduled evening digest: {self.config.evening_schedule}")
            
        except Exception as e:
            logger.error(f"Error scheduling jobs: {str(e)}")
            raise
    
    def run_once(self, period: str = "morning") -> bool:
        """
        Run the digest process once for testing.
        
        Args:
            period: Either "morning" or "evening"
            
        Returns:
            True if successful, False otherwise
        """
        period = period.lower()
        
        if period == "morning":
            return self.process_morning_digest()
        elif period == "evening":
            return self.process_evening_digest()
        else:
            logger.error(f"Invalid period: {period}. Must be 'morning' or 'evening'")
            return False
    
    def start(self):
        """Start the scheduler and run the application continuously."""
        try:
            self.schedule_jobs()
            
            logger.info("=" * 50)
            logger.info("Email Digest Application Started")
            logger.info("=" * 50)
            logger.info("Press Ctrl+C to stop")
            logger.info("")
            
            # Display next run times
            for job in self.scheduler.get_jobs():
                next_run = job.next_run_time
                logger.info(f"Next {job.name}: {next_run}")
            
            logger.info("")
            
            self.scheduler.start()
            
        except (KeyboardInterrupt, SystemExit):
            logger.info("\nShutdown requested by user")
            self.scheduler.shutdown()
            logger.info("Scheduler stopped gracefully")
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            sys.exit(1)


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(
        description="Bored Email - Intelligent Email Digest System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                              # Run with scheduled digests
  python main.py --run-once --period morning  # Test morning digest once
  python main.py --use-api                    # Use Gmail API instead of IMAP
  python main.py --env custom/.env            # Use custom config file
        """
    )
    
    parser.add_argument(
        "--env",
        default=".env",
        help="Path to .env configuration file (default: .env)"
    )
    
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Run digest once and exit (useful for testing)"
    )
    
    parser.add_argument(
        "--period",
        default="morning",
        choices=["morning", "evening"],
        help="Which digest to run when using --run-once (default: morning)"
    )
    
    parser.add_argument(
        "--use-api",
        action="store_true",
        help="Use Gmail API instead of IMAP (requires credentials.json)"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Bored Email v1.0.0"
    )
    
    args = parser.parse_args()
    
    # Set debug logging if requested
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")
    
    try:
        # Initialize application
        app = EmailDigestApp(args.env, use_api=args.use_api)
        
        # Run once or start scheduler
        if args.run_once:
            logger.info(f"Running in test mode: {args.period} digest")
            success = app.run_once(args.period)
            sys.exit(0 if success else 1)
        else:
            app.start()
            
    except KeyboardInterrupt:
        logger.info("\nShutdown requested")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()