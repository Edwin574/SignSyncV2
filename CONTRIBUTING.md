# Contributing to SignSync

Thank you for your interest in contributing to SignSync! This document provides guidelines and instructions for contributing.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/your-username/SignSync.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes
6. Submit a pull request

## Development Setup

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#local-development-setup) for setup instructions.

## Code Style

### Python
- Follow PEP 8
- Use type hints where possible
- Document functions with docstrings
- Maximum line length: 100 characters

### JavaScript/React
- Use ESLint configuration
- Follow React best practices
- Use functional components with hooks
- Maximum line length: 100 characters

## Testing

Run tests before submitting:

```bash
# Python tests
pytest

# Frontend tests
cd frontend && npm test
```

## Commit Messages

Use clear, descriptive commit messages:

```
feat: Add support for new sign language
fix: Fix video processing error
docs: Update API documentation
test: Add tests for preprocessing
```

## Pull Request Process

1. Update documentation if needed
2. Add tests for new features
3. Ensure all tests pass
4. Update CHANGELOG.md
5. Submit PR with clear description

## Areas for Contribution

- **New Features**: Add support for additional sign languages
- **Model Improvements**: Better accuracy, faster inference
- **UI/UX**: Improve accessibility, user experience
- **Documentation**: Improve guides, add examples
- **Testing**: Increase test coverage
- **Performance**: Optimize processing speed
- **Avatar**: Enhance animation system

## Questions?

Open an issue or contact the maintainers.







