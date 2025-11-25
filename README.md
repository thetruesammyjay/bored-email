# 📧 Bored Email - Intelligent Email Digest System

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An intelligent email digest system that automatically fetches, summarizes, and sends beautifully formatted email digests using AI. Never miss important emails again!

## ✨ Features

-  **AI-Powered Summaries**: Uses OpenAI GPT to intelligently summarize emails
-  **Priority Classification**: Automatically categorizes emails by urgency (High/Medium/Low)
-  **Action Item Extraction**: Identifies and highlights actionable items
-  **Automated Scheduling**: Configurable morning and evening digest delivery
-  **Beautiful HTML Emails**: Professional, responsive email templates
-  **Secure**: Uses OAuth2 for Gmail API or app passwords for IMAP
-  **Comprehensive Logging**: Track all operations with detailed logs

## 📋 Table of Contents

- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [How It Works](#how-it-works)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## 🏗 Architecture

```mermaid
flowchart TD
    A[DigestEmailApp] --> B[Scheduler]
    A --> C[EmailFetcher]
    A --> D[EmailSummarizer]
    A --> E[EmailComposer]
    
    C --> F{Fetch Method}
    F -->|API| G[Gmail API]
    F -->|IMAP| H[IMAP Server]
    
    D --> I[OpenAI GPT]
    
    E --> J[HTML Template]
    E --> K[SMTP Server]
    
    B -.->|Morning 7 AM| C
    B -.->|Evening 9 PM| C
```

### Component Overview

- **EmailFetcher**: Retrieves emails using Gmail API or IMAP
- **EmailSummarizer**: Uses OpenAI to generate concise summaries with action items
- **EmailComposer**: Creates beautifully formatted HTML digest emails
- **Scheduler**: Automates digest generation at configured times

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- Gmail account
- OpenAI API key

### Step 1: Clone the Repository

```bash
git clone https://github.com/thetruesammyjay/bored-email.git
cd bored-email
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Gmail Setup

#### Option A: Gmail API (Recommended)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download credentials as `credentials.json` and place in project root

#### Option B: IMAP with App Password

1. Enable 2-factor authentication on your Gmail account
2. Generate an [App Password](https://myaccount.google.com/apppasswords)
3. Use this password in your `.env` file

### Step 5: OpenAI Setup

1. Get your API key from [OpenAI Platform](https://platform.openai.com/api-keys)
2. Add it to your `.env` file

## ⚙️ Configuration

Create a `.env` file in the project root:

```env
# Gmail Configuration
GMAIL_USER=your.email@gmail.com
GMAIL_APP_PASSWORD=your_app_password_here

# OpenAI Configuration
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4o-mini

# Team Recipients (comma-separated)
TEAM_RECIPIENTS=recipient1@example.com,recipient2@example.com

# Schedule Configuration (Cron format)
MORNING_SCHEDULE=0 7 * * *   # 7 AM daily
EVENING_SCHEDULE=0 21 * * *  # 9 PM daily

# Digest Configuration
MORNING_CUTOFF_HOURS=12      # Look back 12 hours for morning digest
EVENING_CUTOFF_HOURS=12      # Look back 12 hours for evening digest
MAX_EMAILS_PER_DIGEST=50     # Maximum emails to include
```

### Cron Schedule Format

```
* * * * *
│ │ │ │ │
│ │ │ │ └─── Day of week (0-6, Sunday=0)
│ │ │ └───── Month (1-12)
│ │ └─────── Day of month (1-31)
│ └───────── Hour (0-23)
└─────────── Minute (0-59)
```

**Examples:**
- `0 7 * * *` - Every day at 7:00 AM
- `0 21 * * 1-5` - Every weekday at 9:00 PM
- `0 */6 * * *` - Every 6 hours

## 📖 Usage

### Run Once (Testing)

```bash
# Test morning digest
python main.py --run-once --period morning

# Test evening digest
python main.py --run-once --period evening
```

### Run Scheduled (Production)

```bash
python main.py
```

### Using Gmail API

```bash
python main.py --use-api
```

### Custom Configuration File

```bash
python main.py --env /path/to/custom/.env
```

## 🔄 How It Works

### 1. Email Fetching

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant EF as EmailFetcher
    participant G as Gmail
    
    S->>EF: Trigger fetch (7 AM/9 PM)
    EF->>G: Request emails (last 12 hours)
    G-->>EF: Return email list
    EF-->>S: Filtered emails
```

The fetcher retrieves emails from the past N hours using either:
- **Gmail API**: Modern, OAuth-based authentication
- **IMAP**: Traditional email protocol with app passwords

### 2. AI Summarization

```mermaid
sequenceDiagram
    participant ES as EmailSummarizer
    participant AI as OpenAI GPT
    
    ES->>AI: Send email content
    AI-->>ES: Return summary JSON
    Note over ES: Extract key points<br/>action items, priority
```

Each email is analyzed to extract:
- **Key Points**: 2-5 most important details
- **Action Items**: Tasks that need attention
- **Priority**: High/Medium/Low classification

### 3. Digest Composition

The composer creates a beautiful HTML email with:
- Priority-based sections (High → Medium → Low)
- Color-coded priority indicators
- Responsive design for mobile devices
- Summary statistics (total emails, high-priority count)

### 4. Delivery

The digest is sent via SMTP to all configured recipients.

## 📊 Sample Output

Here's what your team receives:

```
Morning Email Digest - November 25, 2025
Total emails: 15 | High priority: 3

⚠️ High Priority

From: boss@company.com
Subject: Urgent: Q4 Report Needed
🔴 High
Key Points:
• Q4 financial report due by end of day
• Include revenue projections and expense breakdown
• Send to board members before 5 PM
Action Items:
• Complete Q4 financial report
• Send to board members

...
```

## 🛠 Development

### Project Structure

```
bored-email/
├── main.py                 # Application entry point
├── email_fetcher.py        # Email retrieval logic
├── email_summarizer.py     # AI summarization
├── email_composer.py       # Email composition & sending
├── models.py               # Data models (Pydantic)
├── requirements.txt        # Python dependencies
├── .env                    # Configuration (not in git)
├── .env.example            # Configuration template
└── README.md              # Documentation
```

### Running Tests

```bash
# Run with test mode to see what would be sent
python main.py --run-once --period morning --dry-run
```

### Logging

Logs are written to:
- `email_digest.log` - File logging
- Console - Standard output

Log levels can be adjusted in `main.py`:
```python
logging.basicConfig(level=logging.INFO)  # Change to DEBUG for verbose logs
```

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Add docstrings to all functions
- Update README.md for new features
- Test thoroughly before submitting PR

## 🐛 Troubleshooting

### Common Issues

**"Authentication failed"**
- Verify your Gmail credentials in `.env`
- For IMAP: Ensure you're using an app password, not your regular password
- For API: Check that `credentials.json` is in the project root

**"No emails found"**
- Check your `MORNING_CUTOFF_HOURS` and `EVENING_CUTOFF_HOURS` settings
- Verify emails exist in your inbox for that time period

**"OpenAI API error"**
- Verify your API key is valid
- Check your OpenAI account has sufficient credits
- Ensure you're using a supported model (gpt-4, gpt-4o-mini, etc.)

**"Email not sent"**
- Check SMTP settings (Gmail uses smtp.gmail.com:465)
- Verify recipient emails are valid
- Check your internet connection

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for GPT API
- Google for Gmail API
- APScheduler for job scheduling
- Pydantic for data validation

## 📧 Contact

Samuel Justin Ifiezibe - [@thetruesammyjay](https://github.com/thetruesammyjay)

Project Link: [https://github.com/thetruesammyjay/bored-email](https://github.com/thetruesammyjay/bored-email)

---

Made with ❤️ by Samuel Justin Ifiezibe