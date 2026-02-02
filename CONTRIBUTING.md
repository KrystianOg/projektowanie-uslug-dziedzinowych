# Contributing to Trading System

Thank you for your interest in contributing!
This document provides guidelines and instructions for contributing to this project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Process](#development-process)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Commit Guidelines](#commit-guidelines)
- [Pull Request Process](#pull-request-process)
- [Project Structure](#project-structure)

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors. We expect:

- Respectful and constructive communication
- Consideration of diverse perspectives
- Graceful acceptance of constructive criticism
- Focus on what's best for the community

## Getting Started

### Prerequisites

Before contributing, ensure you have:

1. **Development Environment**:
   - Docker and Docker Compose
   - Python 3.11+ with `uv` package manager
   - Node.js 22+ with Yarn
   - Git

2. **Knowledge Areas**:
   - Python (FastAPI, async programming)
   - TypeScript/Vue 3 (for frontend)
   - Docker and containerization
   - Basic understanding of microservices

### Setting Up Your Development Environment

1. **Fork and Clone**:

   ```bash
   git clone https://github.com/YOUR_USERNAME/project-name.git
   cd project-name
   ```

2. **Install Dependencies**:

   ```bash
   # Install pre-commit hooks
   pip install pre-commit
   pre-commit install

   # Setup backend services
   cd services/api_gateway
   uv sync

   # Setup dashboard
   cd ../../dashboard
   yarn install
   ```

3. **Configure Environment**:

   ```bash
   # Copy environment templates
   cp .env.example .env
   # Edit .env with your local settings
   ```

4. **Start Infrastructure**:

   ```bash
   make infra-up
   ```

5. **Run Tests**:

   ```bash
   make test
   ```

## Development Process

### Finding an Issue

1. Check the [Issues](https://github.com/yourproject/issues) page
2. Look for issues labeled `good first issue` or `help wanted`
3. Comment on the issue to express interest
4. Wait for assignment or approval

### Creating a New Feature

1. **Discuss First**: Open an issue to discuss the feature before implementation
2. **Get Approval**: Wait for maintainer approval
3. **Create Branch**: Follow the branching strategy below

### Branching Strategy

```bash
# Feature branch
git checkout -b feature/short-description

# Bug fix branch
git checkout -b fix/short-description

# Documentation branch
git checkout -b docs/short-description

# Refactoring branch
git checkout -b refactor/short-description
```

## Coding Standards

### Python Code Style

We follow PEP 8 with some modifications:

```python
# Use type hints
def process_data(input_data: dict[str, Any]) -> pd.DataFrame:
    """
    Process input data and return a DataFrame.

    Args:
        input_data: Dictionary containing raw data

    Returns:
        Processed DataFrame

    Raises:
        ValueError: If input_data is invalid
    """
    pass

# Use dataclasses for data models
from dataclasses import dataclass

@dataclass
class TradeSignal:
    symbol: str
    action: str
    price: float
    timestamp: datetime
```

**Configuration**:

- Max line length: 100 characters
- Use `ruff` for linting
- Use `black` for formatting
- Use `mypy` for type checking

### TypeScript/Vue Code Style

```typescript
// Use TypeScript strict mode
// Use composition API with <script setup>

<script setup lang="ts">
import { ref, computed } from 'vue'

interface Trade {
  id: string
  symbol: string
  price: number
}

const trades = ref<Trade[]>([])

const activeTrades = computed(() =>
  trades.value.filter(t => t.price > 0)
)
</script>

// Use props with TypeScript
interface Props {
  title: string
  count?: number
}

const props = withDefaults(defineProps<Props>(), {
  count: 0
})
```

**Configuration**:

- ESLint with TypeScript rules
- Prettier for formatting
- Vue 3 Composition API preferred

### File Naming Conventions

**Python**:

- Modules: `snake_case.py`
- Classes: `PascalCase`
- Functions: `snake_case`
- Constants: `UPPER_CASE`

**TypeScript/Vue**:

- Components: `PascalCase.vue`
- Composables: `useCamelCase.ts`
- Utilities: `camelCase.ts`
- Types: `PascalCase` interfaces/types

### Documentation Standards

**Python Docstrings** (Google style):

```python
def calculate_risk(position: Position, market_data: MarketData) -> float:
    """
    Calculate the risk score for a given position.

    This function evaluates position risk based on current market conditions,
    position size, and historical volatility.

    Args:
        position: The trading position to evaluate
        market_data: Current market data for risk calculation

    Returns:
        Risk score between 0.0 and 1.0, where 1.0 is highest risk

    Raises:
        ValueError: If position or market_data is invalid

    Example:
        >>> position = Position(symbol="AAPL", size=100)
        >>> market = MarketData(volatility=0.25)
        >>> risk = calculate_risk(position, market)
        >>> print(f"Risk: {risk:.2f}")
        Risk: 0.35
    """
    pass
```

**JSDoc for TypeScript**:

```typescript
/**
 * Fetch trade history for a given symbol
 *
 * @param symbol - The trading symbol (e.g., 'AAPL')
 * @param startDate - Start date for history
 * @param endDate - End date for history
 * @returns Promise resolving to array of trades
 * @throws {ApiError} If the API request fails
 */
async function fetchTradeHistory(
  symbol: string,
  startDate: Date,
  endDate: Date,
): Promise<Trade[]> {
  // implementation
}
```

## Testing Guidelines

### Test Structure

```sh
tests/
├── unit/           # Fast, isolated tests
├── integration/    # Tests with external dependencies
└── e2e/           # Full system tests
```

### Writing Tests

**Python Tests** (pytest):

```python
import pytest
from src.services.risk_manager import RiskManager

class TestRiskManager:
    """Test suite for RiskManager"""

    @pytest.fixture
    def risk_manager(self):
        """Fixture providing a RiskManager instance"""
        return RiskManager(max_risk=0.02)

    def test_validates_position_size(self, risk_manager):
        """Test that position size validation works correctly"""
        # Arrange
        position = {"symbol": "AAPL", "size": 1000}

        # Act
        result = risk_manager.validate_position(position)

        # Assert
        assert result.is_valid
        assert result.risk_score < 0.5

    @pytest.mark.parametrize("size,expected", [
        (100, True),
        (10000, False),
        (0, False),
    ])
    def test_position_size_limits(self, risk_manager, size, expected):
        """Test position size limits with various inputs"""
        position = {"symbol": "AAPL", "size": size}
        result = risk_manager.validate_position(position)
        assert result.is_valid == expected
```

### Test Coverage

- Aim for **80%+ code coverage**
- All new features must include tests
- Bug fixes must include regression tests

Run coverage:

```bash
pytest --cov=src --cov-report=html tests/
```

### Integration Tests

```python
@pytest.mark.integration
async def test_redis_cache_integration():
    """Test Redis caching with real Redis instance"""
    cache = RedisCache()

    # Test set/get
    await cache.set("test_key", {"data": "value"})
    result = await cache.get("test_key")

    assert result["data"] == "value"
```

## Commit Guidelines

### Commit Message Format

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```sh
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples**:

```md
feat(ml-processor): add sentiment analysis caching

Implement Redis caching for sentiment analysis results to reduce
API calls and improve response times.

- Add cache layer in sentiment analyzer
- Set TTL to 1 hour for cached results
- Add cache hit/miss metrics

Closes #123
```

```sh
fix(trade-executor): prevent duplicate order submission

Fixed race condition that could cause duplicate orders when
processing signals rapidly.

Fixes #456
```

### Commit Best Practices

- Write clear, descriptive commit messages
- Keep commits focused on a single concern
- Squash work-in-progress commits before PR
- Reference relevant issues

## Pull Request Process

### Before Submitting

1. **Update Your Branch**:

   ```bash
   git checkout main
   git pull upstream main
   git checkout your-branch
   git rebase main
   ```

2. **Run All Checks**:

   ```bash
   # Run tests
   make test

   # Run linters
   make lint

   # Check types
   mypy src/
   ```

3. **Update Documentation**:
   - Update README if adding features
   - Add docstrings to new functions
   - Update API documentation if needed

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

- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] All tests passing

## Checklist

- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex logic
- [ ] Documentation updated
- [ ] No new warnings generated

## Related Issues

Closes #(issue number)

## Screenshots (if applicable)
```

### Review Process

1. **Automated Checks**: CI must pass
2. **Code Review**: At least one approval required
3. **Testing**: Reviewer may test functionality
4. **Merge**: Maintainer will merge when approved

### Addressing Review Comments

```bash
# Make changes based on feedback
git add .
git commit -m "address review comments"
git push origin your-branch
```

## Project Structure

### Adding a New Service

1. Create service directory: `services/new_service/`
2. Add required files:

   ```sh
   new_service/
   ├── Dockerfile
   ├── pyproject.toml
   ├── requirements.txt
   ├── README.md
   └── src/
       ├── __init__.py
       ├── main.py
       ├── config.py
       └── ...
   ```

3. Update `docker-compose.yaml`
4. Add service documentation
5. Add tests in `tests/`

### Adding a New API Endpoint

1. Define endpoint in appropriate service
2. Add input/output models
3. Add validation logic
4. Write unit tests
5. Update API documentation
6. Add integration tests

### Modifying the Database

1. Create migration script in `infrastructure/migrations/`
2. Update `init.sql` if needed
3. Update relevant models
4. Test migration locally
5. Document schema changes

## Getting Help

- **Questions**: Open a GitHub Discussion
- **Bugs**: Open a GitHub Issue
- **Security**: Email <security@yourproject.com>
- **Chat**: Join our Discord/Slack

## Recognition

Contributors will be:

- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Recognized in the project README

Thank you for contributing! 🎉
