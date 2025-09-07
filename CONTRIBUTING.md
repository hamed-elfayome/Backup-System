# 🤝 Contributing to Backup System Automation

Thank you for your interest in contributing to the Backup System Automation project! This document provides guidelines and information for contributors.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How to Contribute](#how-to-contribute)
- [Development Setup](#development-setup)
- [Pull Request Process](#pull-request-process)
- [Issue Reporting](#issue-reporting)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Documentation](#documentation)

## 📜 Code of Conduct

This project and everyone participating in it is governed by our Code of Conduct. By participating, you are expected to uphold this code. Please report unacceptable behavior to the project maintainers.

### Our Pledge

We pledge to make participation in our project a harassment-free experience for everyone, regardless of age, body size, disability, ethnicity, gender identity and expression, level of experience, nationality, personal appearance, race, religion, or sexual identity and orientation.

### Our Standards

Examples of behavior that contributes to creating a positive environment include:

- Using welcoming and inclusive language
- Being respectful of differing viewpoints and experiences
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Linux environment (Ubuntu recommended)
- Basic knowledge of backup systems and data protection
- Understanding of SSH, cloud storage, and system administration
- Git and GitHub experience

### Development Environment

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/yourusername/backup-system-automation.git
   cd backup-system-automation
   ```
3. **Add upstream remote**:
   ```bash
   git remote add upstream https://github.com/original-owner/backup-system-automation.git
   ```

## 🔧 How to Contribute

### Types of Contributions

We welcome several types of contributions:

- **Bug fixes** - Fix issues and improve reliability
- **New features** - Add support for new backup targets or cloud providers
- **Documentation** - Improve guides, add examples, fix typos
- **Testing** - Add tests, improve test coverage
- **Performance** - Optimize backup and restore operations
- **Security** - Enhance security features and configurations
- **Monitoring** - Improve health monitoring and alerting

### Contribution Workflow

1. **Create an issue** to discuss your proposed changes
2. **Fork the repository** and create a feature branch
3. **Make your changes** following our coding standards
4. **Test your changes** thoroughly
5. **Update documentation** if needed
6. **Submit a pull request** with a clear description

## 🛠 Development Setup

### Local Testing

Set up a local testing environment:

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-cov black flake8

# Run tests
pytest tests/

# Check code style
black --check .
flake8 .
```

### Testing Checklist

Before submitting a pull request, ensure:

- [ ] All tests pass
- [ ] Code follows style guidelines
- [ ] Documentation is updated
- [ ] Configuration examples are updated
- [ ] No sensitive information is exposed
- [ ] Error handling is comprehensive
- [ ] Logging is appropriate

## 📝 Pull Request Process

### Before Submitting

1. **Update your fork** with the latest changes:
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   ```

2. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes** and commit them:
   ```bash
   git add .
   git commit -m "Add: Brief description of your changes"
   ```

4. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

### Pull Request Template

When creating a pull request, include:

```markdown
## Description
Brief description of the changes made.

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Performance improvement
- [ ] Security enhancement
- [ ] New backup target support

## Testing
- [ ] Tested on Ubuntu 20.04+
- [ ] All existing tests pass
- [ ] New tests added for new functionality
- [ ] Manual testing completed
- [ ] Configuration examples updated

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No breaking changes introduced
- [ ] Security considerations addressed
```

### Review Process

1. **Automated checks** must pass
2. **Code review** by maintainers
3. **Testing** on different environments
4. **Documentation review**
5. **Final approval** and merge

## 🐛 Issue Reporting

### Before Creating an Issue

1. **Search existing issues** to avoid duplicates
2. **Check documentation** for solutions
3. **Test on latest version** of the project

### Issue Template

Use this template when reporting issues:

```markdown
## Bug Description
Clear and concise description of the bug.

## Steps to Reproduce
1. Configure backup target as...
2. Run backup command...
3. See error...

## Expected Behavior
What you expected to happen.

## Actual Behavior
What actually happened.

## Environment
- OS: [e.g., Ubuntu 20.04]
- Python Version: [e.g., 3.8.10]
- Backup Target: [e.g., Bunny.net, SSH Server]
- Configuration: [Attach sanitized config files]

## Logs
```
Paste relevant log output here
```

## Additional Context
Add any other context about the problem here.
```

## 📏 Coding Standards

### Python Code Style

- **Use PEP 8** style guidelines
- **Use type hints** where appropriate
- **Write docstrings** for all functions and classes
- **Use meaningful variable names**
- **Keep functions small and focused**

### Example Code Structure

```python
"""
Module for handling Bunny.net backup operations.

This module provides functionality for backing up and restoring
data from Bunny.net Storage Zones.
"""

import logging
from typing import List, Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class BunnyBackup:
    """Handle backup operations for Bunny.net Storage Zones."""
    
    def __init__(self, credentials: Dict[str, str]) -> None:
        """
        Initialize Bunny.net backup handler.
        
        Args:
            credentials: Dictionary containing API credentials
        """
        self.credentials = credentials
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def backup_files(self, source_path: Path, target_path: str) -> bool:
        """
        Backup files to Bunny.net storage.
        
        Args:
            source_path: Local path to backup
            target_path: Remote path in storage zone
            
        Returns:
            True if backup successful, False otherwise
        """
        try:
            # Implementation here
            self.logger.info(f"Backing up {source_path} to {target_path}")
            return True
        except Exception as e:
            self.logger.error(f"Backup failed: {e}")
            return False
```

### Documentation

- **Use clear, concise language**
- **Include code examples**
- **Add screenshots** for complex procedures
- **Keep documentation up-to-date**
- **Use consistent formatting**

## 🧪 Testing

### Test Categories

1. **Unit Tests** - Test individual functions
2. **Integration Tests** - Test component interactions
3. **End-to-End Tests** - Test complete backup/restore workflows
4. **Security Tests** - Test security configurations

### Test Environment

- **Ubuntu 20.04+ LTS**
- **Python 3.8+**
- **Test backup targets** (mock or sandbox)
- **Isolated test data**

### Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=. tests/

# Run specific test file
pytest tests/test_bunny_backup.py

# Run with verbose output
pytest -v tests/
```

### Writing Tests

```python
"""Tests for Bunny.net backup functionality."""

import pytest
from unittest.mock import Mock, patch
from helpers.bunny_backup import BunnyBackup


class TestBunnyBackup:
    """Test cases for BunnyBackup class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.credentials = {
            "storage_zone": "test-zone",
            "access_read_key": "test-key"
        }
        self.backup = BunnyBackup(self.credentials)
    
    def test_backup_success(self):
        """Test successful backup operation."""
        with patch('helpers.bunny_backup.requests') as mock_requests:
            mock_requests.get.return_value.status_code = 200
            result = self.backup.backup_files("/test/path", "remote/path")
            assert result is True
    
    def test_backup_failure(self):
        """Test backup failure handling."""
        with patch('helpers.bunny_backup.requests') as mock_requests:
            mock_requests.get.side_effect = Exception("Network error")
            result = self.backup.backup_files("/test/path", "remote/path")
            assert result is False
```

## 📚 Documentation

### Documentation Standards

- **Use Markdown** for all documentation
- **Include table of contents** for long documents
- **Add code examples** with syntax highlighting
- **Keep documentation current** with code changes
- **Use consistent formatting** and style

### Documentation Types

- **README.md** - Project overview and quick start
- **Installation guides** - Step-by-step setup instructions
- **Configuration guides** - Detailed configuration reference
- **Usage guides** - How to use backup and restore features
- **API documentation** - Programmatic usage and integration
- **Troubleshooting guides** - Common issues and solutions

## 🏷️ Release Process

### Version Numbering

We use [Semantic Versioning](https://semver.org/):

- **MAJOR** - Incompatible API changes
- **MINOR** - New functionality in a backwards compatible manner
- **PATCH** - Backwards compatible bug fixes

### Release Checklist

- [ ] Update version numbers
- [ ] Update CHANGELOG.md
- [ ] Test all functionality
- [ ] Update documentation
- [ ] Create release notes
- [ ] Tag the release
- [ ] Publish release

## 🤔 Questions?

If you have questions about contributing:

- **Check existing issues** and discussions
- **Join our community** discussions
- **Contact maintainers** directly
- **Read the documentation** thoroughly

## 🙏 Recognition

Contributors will be recognized in:

- **CONTRIBUTORS.md** file
- **Release notes**
- **Project documentation**
- **GitHub contributors page**

Thank you for contributing to Backup System Automation! 🛡️
