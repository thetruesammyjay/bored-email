# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-11-25

### Added
- Initial release of Bored Email Digest System
- Email fetching via Gmail API and IMAP
- AI-powered email summarization using OpenAI GPT
- Priority classification (High/Medium/Low)
- Action item extraction
- Beautiful HTML email templates
- Automated scheduling with configurable cron times
- Comprehensive logging system
- Morning and evening digest support
- Retry logic for API calls
- Error handling and recovery
- Command-line interface with multiple options

### Features
- **Email Fetching**: Support for both Gmail API (OAuth2) and IMAP (app password)
- **AI Summarization**: Intelligent extraction of key points and action items
- **Priority System**: Automatic classification based on urgency and importance
- **Scheduling**: Flexible cron-based scheduling for automated digests
- **HTML Templates**: Professional, responsive email design
- **Logging**: Comprehensive logging to file and console
- **Configuration**: Environment-based configuration with validation

### Documentation
- Comprehensive README with setup instructions
- Architecture diagrams and flow charts
- Troubleshooting guide
- Contributing guidelines
- MIT License

## [Unreleased]

### Planned Features
- Multi-language support
- Custom email templates
- Email filtering rules
- Statistics dashboard
- Slack integration
- Microsoft Teams integration
- Custom AI prompts
- Email threading support
- Attachment preview
- Dark mode email template

---

## Release Notes

### Version 1.0.0 Release Notes

This is the first stable release of Bored Email. The system is production-ready and includes all core features:

**What's Working:**
- ✅ Email fetching from Gmail
- ✅ AI-powered summarization
- ✅ Priority classification
- ✅ Automated scheduling
- ✅ HTML email generation
- ✅ Error handling and logging

**Known Limitations:**
- Gmail API requires OAuth2 setup (IMAP is simpler alternative)
- Only supports Gmail accounts currently
- English language only for AI summaries
- Maximum 50 emails per digest (configurable)

**System Requirements:**
- Python 3.8 or higher
- Gmail account with app password or API access
- OpenAI API key
- Internet connection

**Next Steps:**
We welcome contributions! Check out CONTRIBUTING.md for guidelines.

---

For detailed changes, see: https://github.com/thetruesammyjay/bored-email/releases