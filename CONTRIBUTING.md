# Contributing to Discord YouTube Streamer Bot

First off, thank you for considering contributing to the Discord YouTube Streamer Bot! It's people like you that make this project better.

## Code of Conduct

By participating in this project, you are expected to uphold our Code of Conduct:

- Be respectful and inclusive in your language and actions
- Be collaborative and constructive
- Focus on what is best for the community
- Show empathy towards other community members

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues as you might find out that you don't need to create one. When you are creating a bug report, please include as many details as possible:

- **Use a clear and descriptive title**
- **Describe the exact steps to reproduce the problem**
- **Provide specific examples to demonstrate the steps**
- **Describe the behavior you observed after following the steps**
- **Explain which behavior you expected to see instead and why**
- **Include screenshots and animated GIFs if possible**

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

- **Use a clear and descriptive title**
- **Provide a step-by-step description of the suggested enhancement**
- **Provide specific examples to demonstrate the steps**
- **Describe the current behavior and explain which behavior you expected to see instead**
- **Explain why this enhancement would be useful**

### Pull Requests

1. Fork the repo and create your branch from `main`
2. If you've added code that should be tested, add tests
3. If you've changed APIs, update the documentation
4. Ensure the test suite passes
5. Make sure your code follows the existing style
6. Commit your changes and push to your fork
7. Create a Pull Request

## Development

### Setting up your development environment

```bash
# Clone your fork
git clone https://github.com/yourusername/discord-youtube-streamer.git
cd discord-youtube-streamer

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`

# Install development dependencies
pip install -r enhanced_requirements.txt
pip install -e .[dev]

# Install pre-commit hooks
pre-commit install
```

### Code Style

We use several tools to maintain code quality:

- **Black** for code formatting
- **Flake8** for linting
- **isort** for import sorting
- **mypy** for type checking

Run them with:

```bash
# Format code
black .
isort .

# Lint code
flake8 .

# Type checking
mypy .
```

### Testing

We use pytest for testing. Run the test suite with:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=.

# Run specific test file
pytest tests/test_specific_feature.py
```

### Building documentation

If you add new features, please update the documentation:

```bash
# Install documentation dependencies
pip install -r docs/requirements.txt

# Build documentation
mkdocs build

# Serve documentation locally
mkdocs serve
```

## Coding Guidelines

### Python Style Guide

We follow PEP 8 with some modifications:

- Line length: 88 characters (Black default)
- Use f-strings for string formatting
- Use type hints where possible
- Docstrings in Google style

### Code Structure

- Keep functions small and focused
- Use descriptive variable names
- Add type hints for all public functions and methods
- Write docstrings for all modules, classes, and functions

### Error Handling

- Use specific exceptions where possible
- Log errors with appropriate levels
- Don't catch exceptions without proper handling
- Always clean up resources in finally blocks

## Commit Message Guidelines

We follow the Conventional Commits specification:

```
type(scope): description

[optional body]

[optional footer(s)]
```

Types:
- `feat`: A new feature
- `fix`: A bug fix
- `docs`: Documentation only changes
- `style`: Changes that do not affect the meaning of the code
- `refactor`: A code change that neither fixes a bug nor adds a feature
- `perf`: A code change that improves performance
- `test`: Adding missing tests or correcting existing tests
- `chore`: Changes to the build process or auxiliary tools

Examples:
```
feat(discord): add voice channel auto-join feature
fix(telegram): resolve bot polling timeout issues
docs: update installation instructions
```

## Release Process

1. Update version in `__version__.py`
2. Update `CHANGELOG.md`
3. Create a pull request for all changes
4. After merge, create a GitHub release with tag

## Questions?

If you have any questions about contributing, please:

1. Check existing issues and discussions
2. Create a new issue with the `question` label
3. Join our community discussions

Thank you for contributing to the Discord YouTube Streamer Bot! 🎉