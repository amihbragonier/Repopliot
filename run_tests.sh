#!/bin/bash
# Run tests for RepoPilot

set -e

echo "Running syntax checks..."
python -c "
import ast, os
errors = []
for root, dirs, files in os.walk('app'):
    for file in files:
        if file.endswith('.py'):
            path = os.path.join(root, file)
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    ast.parse(f.read())
            except SyntaxError as e:
                errors.append(f'{path}: {e}')
if errors:
    for e in errors:
        print(f'  ✗ {e}')
    exit(1)
print('✓ All files have valid syntax')
"

echo ""
echo "Running tests..."
pytest tests/ -v --tb=short

echo ""
echo "All checks passed!"
