# Contributing Guidelines

Thank you for your interest in contributing to the AI-Powered Decentralized Trust Scoring System!

## 📋 Table of Contents

- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Code Style](#code-style)
- [Making Changes](#making-changes)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Project Structure](#project-structure)

## 🚀 Getting Started

### Prerequisites

Before you begin, ensure you have:
- Python 3.8 or higher
- Node.js 16 or higher
- Docker and Docker Compose (optional)
- Git
- PostgreSQL 13+ (for local development)

### Fork and Clone

1. Fork the repository on GitHub
2. Clone your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/trust-scoring-system.git
   cd trust-scoring-system
   ```
3. Add upstream remote:
   ```bash
   git remote add upstream https://github.com/ORIGINAL_OWNER/trust-scoring-system.git
   ```

## 💻 Development Setup

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Run the server
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## 📝 Code Style

### Python (Backend)

We follow PEP 8 style guidelines:

```python
# Good
def calculate_trust_score(user_id: int, project_data: dict) -> float:
    """
    Calculate trust score for a user based on project data.
    
    Args:
        user_id: The user's unique identifier
        project_data: Dictionary containing project information
        
    Returns:
        Trust score as a float between 0 and 1
    """
    pass

# Use type hints
def process_data(data: List[Dict[str, Any]]) -> pd.DataFrame:
    pass

# Constants in UPPER_CASE
MAX_TRUST_SCORE = 100
MIN_PROJECT_COUNT = 5
```

**Formatting Tools:**
```bash
# Format code
black backend/app/

# Sort imports
isort backend/app/

# Lint
flake8 backend/app/
pylint backend/app/
```

### JavaScript/React (Frontend)

We follow Airbnb JavaScript Style Guide:

```javascript
// Good - Use functional components with hooks
const TrustScore = ({ userId }) => {
  const [score, setScore] = useState(0);
  
  useEffect(() => {
    fetchTrustScore(userId);
  }, [userId]);
  
  return <div className="trust-score">{score}</div>;
};

// Use meaningful variable names
const calculateAverageScore = (scores) => {
  return scores.reduce((sum, score) => sum + score, 0) / scores.length;
};

// Constants in UPPER_SNAKE_CASE
const API_BASE_URL = 'http://localhost:8000';
const MAX_RETRY_ATTEMPTS = 3;
```

**Formatting Tools:**
```bash
# Format code
npm run format

# Lint
npm run lint
```

### Documentation

- Add docstrings to all functions and classes
- Update README.md if adding new features
- Comment complex logic
- Keep comments up-to-date with code changes

```python
def complex_calculation(data: List[float]) -> float:
    """
    Perform complex statistical calculation.
    
    This function applies multiple transformations:
    1. Normalizes input data
    2. Applies weighted average
    3. Adjusts for outliers
    
    Args:
        data: List of numerical values
        
    Returns:
        Calculated result
        
    Raises:
        ValueError: If data is empty or contains invalid values
    """
    pass
```

## 🔄 Making Changes

### Branch Naming

Use descriptive branch names:
- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation updates
- `refactor/` - Code refactoring
- `test/` - Test additions

Examples:
```bash
git checkout -b feature/add-sentiment-analysis
git checkout -b fix/trust-score-calculation
git checkout -b docs/update-api-documentation
```

### Commit Messages

Follow conventional commits:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Formatting
- `refactor`: Code restructuring
- `test`: Tests
- `chore`: Maintenance

Examples:
```bash
git commit -m "feat(ml): add LSTM model for trust prediction"
git commit -m "fix(api): resolve authentication timeout issue"
git commit -m "docs(readme): update installation instructions"
```

### Development Workflow

1. **Create a branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**
   - Write clean, documented code
   - Follow style guidelines
   - Add tests for new features

3. **Test your changes**
   ```bash
   # Backend tests
   pytest tests/backend/ -v
   
   # Frontend tests (if applicable)
   npm test
   ```

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add new feature"
   ```

5. **Keep your branch updated**
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

6. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

## 🧪 Testing

### Backend Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/backend/test_system.py -v

# Run with coverage
pytest tests/ --cov=backend/app --cov-report=html

# Run specific test
pytest tests/backend/test_system.py::test_trust_calculation -v
```

### Writing Tests

```python
import pytest
from app.services.trust_service import calculate_trust_score

def test_trust_score_calculation():
    """Test trust score calculation with valid data."""
    user_id = 1
    project_data = {
        "completion_rate": 0.95,
        "quality_score": 4.5,
        "communication_score": 4.8
    }
    
    score = calculate_trust_score(user_id, project_data)
    
    assert 0 <= score <= 100
    assert isinstance(score, float)

def test_trust_score_with_invalid_data():
    """Test trust score calculation with invalid data."""
    with pytest.raises(ValueError):
        calculate_trust_score(None, {})
```

### Frontend Tests (if applicable)

```javascript
import { render, screen } from '@testing-library/react';
import TrustScore from './TrustScore';

test('renders trust score correctly', () => {
  render(<TrustScore score={85} />);
  const scoreElement = screen.getByText(/85/i);
  expect(scoreElement).toBeInTheDocument();
});
```

## 📤 Submitting Changes

### Pull Request Process

1. **Update documentation**
   - Update README.md if needed
   - Add/update docstrings
   - Update CHANGELOG.md

2. **Ensure tests pass**
   ```bash
   pytest tests/ -v
   npm test
   ```

3. **Create Pull Request**
   - Go to your fork on GitHub
   - Click "New Pull Request"
   - Select your branch
   - Fill in the PR template

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Tests pass locally
- [ ] Added new tests for new features
- [ ] Updated existing tests

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No new warnings generated

## Related Issues
Closes #123
```

### Code Review

- Respond to feedback promptly
- Make requested changes
- Keep discussions professional
- Update PR based on review comments

## 🏗️ Project Structure

```
trust-scoring-system/
├── backend/          # Python/FastAPI backend
├── frontend/         # React frontend
├── database/         # Database migrations
├── docker/           # Docker configuration
├── scripts/          # Utility scripts
├── tests/            # Test suites
└── docs/             # Documentation
```

See [PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) for detailed structure.

## 📚 Additional Resources

- [Setup Guide](docs/SETUP.md)
- [Docker Deployment](docs/DOCKER_DEPLOYMENT.md)
- [API Documentation](http://localhost:8000/docs)
- [Project Structure](docs/PROJECT_STRUCTURE.md)

## 💬 Communication

- **Issues**: Report bugs or request features
- **Discussions**: Ask questions or propose ideas
- **Pull Requests**: Submit code changes

## 🙏 Recognition

Contributors will be acknowledged in:
- README.md
- Release notes
- Project documentation

## ❓ Questions?

If you have questions:
1. Check existing documentation
2. Search closed issues
3. Open a new issue with the "question" label

Thank you for contributing! 🎉
