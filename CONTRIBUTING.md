# Contributing to BTHL Healthcare DaaS

Thank you for your interest in contributing to BTHL Healthcare DaaS! This document provides guidelines and instructions for contributing to the project.

## Code of Conduct

By participating in this project, you agree to maintain a professional and respectful environment. We are committed to providing a welcoming and inclusive experience for everyone.

## How to Contribute

### Reporting Issues

1. **Check existing issues** first to avoid duplicates
2. **Use issue templates** when available
3. **Provide detailed information**:
   - Environment (OS, Python version, PostgreSQL version)
   - Steps to reproduce
   - Expected vs actual behavior
   - Error messages and logs
   - Screenshots if applicable

### Suggesting Features

1. **Open a feature request issue**
2. **Describe the problem** you're trying to solve
3. **Propose your solution**
4. **Consider alternatives**
5. **Discuss implementation** details

### Code Contributions

#### Development Setup

```bash
# Fork and clone the repository
git clone https://github.com/YOUR_USERNAME/bthl-healthcare-daas.git
cd bthl-healthcare-daas

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate      # Windows

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Create a feature branch
git checkout -b feature/your-feature-name
```

#### Code Standards

##### Python Style Guide

1. **Follow PEP 8** with these specifications:
   - Line length: 100 characters
   - Use 4 spaces for indentation
   - Use descriptive variable names

2. **Documentation Requirements**:
   ```python
   """
   @HEREDOC
   ================================================================================
   Module/Class/Function Name
   
   Description:
       Detailed description of functionality
   
   Parameters:
       param1: Description of parameter
       param2: Description of parameter
       
   Returns:
       Description of return value
       
   Raises:
       ExceptionType: When this exception occurs
   ================================================================================
   @HEREDOC
   """
   ```

3. **Type Hints** are required for all functions:
   ```python
   def process_spreadsheet(
       filepath: str, 
       validate: bool = True
   ) -> Dict[str, Any]:
       """Process a spreadsheet file."""
       pass
   ```

4. **Error Handling**:
   ```python
   try:
       # Operation
       result = process_data()
   except SpecificException as e:
       logger.error(f"Specific error: {e}")
       # Handle appropriately
   except Exception as e:
       logger.error(f"Unexpected error: {e}")
       raise
   ```

##### File Naming Conventions

- **Main scripts**: `bthl-healthcare-daas-{function}.py`
- **Utility scripts**: `bthl-daas-{function}.py`
- **Test files**: `test_{module_name}.py`
- **Config files**: `{name}-config.yaml`

##### Commit Message Format

```
type(scope): subject

body

footer
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes
- `refactor`: Code refactoring
- `test`: Test additions/changes
- `chore`: Build/maintenance tasks

Example:
```
feat(ingestion): add CSV validation layer

- Implement schema validation for CSV files
- Add custom validators for healthcare data
- Include error reporting mechanism

Closes #123
```

### Testing Requirements

#### Unit Tests

All new code must include unit tests:

```python
# tests/test_your_module.py
import pytest
from your_module import your_function

class TestYourFunction:
    """Test suite for your_function"""
    
    def test_normal_operation(self):
        """Test normal operation"""
        result = your_function("input")
        assert result == "expected"
    
    def test_error_handling(self):
        """Test error conditions"""
        with pytest.raises(ValueError):
            your_function("invalid_input")
```

#### Test Coverage

- Minimum coverage: 80%
- Critical paths: 100%
- Run coverage report:
  ```bash
  pytest --cov=bthl_daas --cov-report=html
  ```

#### Integration Tests

For database operations and file I/O:

```python
# tests/integration/test_database.py
@pytest.fixture
def test_db():
    """Create test database"""
    # Setup test database
    yield db
    # Teardown
    
def test_import_process(test_db):
    """Test full import process"""
    # Test implementation
```

### Pull Request Process

1. **Update your branch**:
   ```bash
   git fetch upstream
   git rebase upstream/dev
   ```

2. **Run all tests**:
   ```bash
   # Linting
   black .
   flake8 .
   mypy .
   
   # Tests
   pytest
   ```

3. **Update documentation** if needed

4. **Create Pull Request**:
   - Target the `dev` branch
   - Use PR template
   - Reference related issues
   - Provide detailed description

5. **PR Checklist**:
   - [ ] Tests pass
   - [ ] Code follows style guide
   - [ ] Documentation updated
   - [ ] CHANGELOG.md updated
   - [ ] No merge conflicts

### Review Process

1. **Automated checks** must pass
2. **Code review** by at least one maintainer
3. **Testing** in development environment
4. **Documentation review**
5. **Merge** after approval

## Development Workflow

### Branch Strategy

```
main (production)
  └── dev (development)
       ├── feature/new-feature
       ├── fix/bug-fix
       └── hotfix/critical-fix
```

### Release Process

1. **Feature Freeze** on dev branch
2. **Testing Phase** (1 week)
3. **Documentation Update**
4. **Version Bump**
5. **Merge to Main**
6. **Tag Release**
7. **Deploy**

## Project Structure

```
bthl-healthcare-daas/
├── bthl-*.py              # Main scripts (prefix: bthl-healthcare-daas or bthl-daas)
├── tests/                 # Test files
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── fixtures/         # Test data
├── docs/                 # Documentation
├── scripts/              # Setup and utility scripts
├── templates/            # Data templates
└── configs/              # Configuration files
```

## Documentation

### Required Documentation

- **Docstrings** for all functions/classes
- **README updates** for new features
- **API documentation** for endpoints
- **Configuration examples**
- **Migration guides** for breaking changes

### Documentation Style

- Use **Markdown** for documentation files
- Include **code examples**
- Add **diagrams** where helpful
- Keep language **clear and concise**

## Security Guidelines

1. **Never commit**:
   - Passwords or API keys
   - Production configuration
   - Sensitive data
   - Personal information

2. **Security checks**:
   - SQL injection prevention
   - Input validation
   - Error message sanitization
   - Secure file operations

3. **Report security issues** privately to maintainers

## Performance Guidelines

1. **Optimize database queries**
2. **Use batch operations**
3. **Implement caching where appropriate**
4. **Profile performance-critical code**
5. **Document performance implications**

## Questions and Support

- **Discord**: [BTHL Development]
- **Email**: dev@bthlcorp.com
- **Issues**: GitHub Issues
- **Wiki**: Project Wiki

## Recognition

Contributors will be recognized in:
- CONTRIBUTORS.md file
- Release notes
- Project documentation

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to BTHL Healthcare DaaS!
