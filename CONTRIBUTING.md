# Contributing to FetchMeIfYouCan

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to this project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [How to Contribute](#how-to-contribute)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)

## Code of Conduct

Be respectful, inclusive, and collaborative. We're all here to learn and improve this project together.

## Getting Started

### Prerequisites

- Python 3.10 or higher
- Git
- A GitHub account
- Basic knowledge of Python and RSS feeds

### Fork and Clone

1. **Fork the repository:**
   - Go to https://github.com/mlederbauer/fetchmeifyoucan
   - Click the "Fork" button in the top-right corner

2. **Clone your fork:**
   ```bash
   git clone https://github.com/YOUR-USERNAME/fetchmeifyoucan.git
   cd fetchmeifyoucan
   ```

3. **Add upstream remote:**
   ```bash
   git remote add upstream https://github.com/mlederbauer/fetchmeifyoucan.git
   ```

4. **Keep your fork in sync:**
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   ```

## Development Setup

1. **Install dependencies:**
   
   Using uv (recommended):
   ```bash
   uv sync
   ```
   
   Or using pip:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your test API keys
   ```

3. **Test your setup:**
   ```bash
   uv run main.py
   # or
   python main.py
   ```

## How to Contribute

### Types of Contributions

We welcome various types of contributions:

1. **Bug Fixes:** Fix existing issues
2. **New Features:** Add new functionality
3. **Documentation:** Improve or add documentation
4. **Testing:** Add or improve tests
5. **Code Quality:** Refactoring, optimization, code cleanup
6. **LLM Providers:** Add support for new LLM providers
7. **Feed Sources:** Improve feed parsing or add new feed types

### Contribution Workflow

1. **Create a new branch:**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/bug-description
   ```

2. **Make your changes:**
   - Write clean, readable code
   - Follow the existing code style
   - Add comments for complex logic
   - Update documentation if needed

3. **Test your changes:**
   ```bash
   # Run the main script
   uv run main.py
   
   # Check for Python errors
   python -m py_compile *.py
   ```

4. **Commit your changes:**
   ```bash
   git add .
   git commit -m "Brief description of your changes"
   ```
   
   Write clear commit messages:
   - Use present tense ("Add feature" not "Added feature")
   - Be specific about what changed
   - Reference issue numbers if applicable (#123)

5. **Push to your fork:**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Create a Pull Request:**
   - Go to your fork on GitHub
   - Click "Pull Request" button
   - Select your branch
   - Write a clear description of your changes
   - Reference any related issues

## Coding Standards

### Python Style

- Follow PEP 8 style guide
- Use descriptive variable and function names
- Keep functions focused and single-purpose
- Add docstrings to functions and classes
- Use type hints where appropriate

### Example:

```python
def fetch_article_content(url: str) -> str | None:
    """
    Fetch the full content of an article from a URL.
    
    Args:
        url: The URL of the article to fetch
        
    Returns:
        The article content as a string, or None if fetching fails
    """
    # Implementation here
    pass
```

### Code Organization

- Keep related functionality together
- Avoid deeply nested code
- Use helper functions for repeated logic
- Handle errors gracefully with try/except
- Log important events and errors

### Configuration

- Don't hardcode values - use config.py or environment variables
- Add new configuration options to .env.example
- Document new configuration in README.md

## Testing

While this project doesn't have formal unit tests yet, please:

1. **Test your changes manually:**
   - Run the script with different configurations
   - Test edge cases and error conditions
   - Verify Todoist tasks are created correctly
   - Check cost tracking is accurate

2. **Test with different providers:**
   - If changing LLM code, test with both OpenAI and Hugging Face
   - Verify both filtering and detailed analysis work

3. **Document test scenarios:**
   - In your PR description, explain how you tested
   - Include screenshots if relevant
   - Note any edge cases you tested

## Submitting Changes

### Pull Request Guidelines

Your pull request should:

1. **Have a clear title:**
   - `feat: Add support for Anthropic Claude`
   - `fix: Handle missing RSS feed gracefully`
   - `docs: Update installation instructions`

2. **Include a detailed description:**
   - What problem does this solve?
   - How did you implement it?
   - Are there any breaking changes?
   - Screenshots (if applicable)

3. **Reference related issues:**
   - Use keywords: "Fixes #123" or "Closes #456"
   - Explain the connection to the issue

4. **Keep changes focused:**
   - One feature/fix per PR
   - Avoid unrelated changes
   - Don't mix refactoring with feature additions

5. **Update documentation:**
   - Update README.md if adding features
   - Add entries to .env.example for new config
   - Update CONTRIBUTING.md if changing dev process

### Pull Request Checklist

Before submitting, ensure:

- [ ] Code follows existing style and conventions
- [ ] No hardcoded credentials or sensitive data
- [ ] All new dependencies added to requirements.txt and pyproject.toml
- [ ] Documentation updated (README, docstrings, comments)
- [ ] Tested manually with different configurations
- [ ] Commit messages are clear and descriptive
- [ ] PR description explains the changes

## Reporting Bugs

### Before Reporting

1. Check existing issues - someone might have already reported it
2. Try the latest version - update your fork and test again
3. Verify it's a bug, not a configuration issue

### Creating a Bug Report

Include:
- Clear title and description
- Environment (Python version, OS, install method)
- Steps to reproduce
- Expected vs actual behavior
- Error messages or traceback
- Relevant parts of .env (without API keys!)

## Suggesting Features

When suggesting a feature:
1. Check if it's already been proposed
2. Explain the use case and why it's needed
3. Describe how it should work
4. Consider alternatives

## Areas for Contribution

Here are some areas where contributions are especially welcome:

**Easy/Good First Issues:** Error messages, logging, documentation, code comments

**Medium Difficulty:** New LLM providers, improved web extraction, podcast RSS support, configuration validation, retry logic

**Advanced:** Testing framework, LLM response caching, database support, web UI, multiple task managers

## Questions?

If you have questions:
- Check the [README.md](README.md) and troubleshooting section
- Open an [issue](https://github.com/mlederbauer/fetchmeifyoucan/issues) with the "question" label

## License

By contributing, you agree that your contributions will be licensed under the same license as the project (see LICENSE file).

---

Thank you for contributing to FetchMeIfYouCan! 🎉
