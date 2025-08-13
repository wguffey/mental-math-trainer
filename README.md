# Mental Math Trainer

A simple Python CLI to practice mental arithmetic for numbers 1–9.

## Features
- Addition, subtraction, multiplication, division
- Randomized operands from 1–9
- Timed session with score and accuracy
- Adjustable difficulty: operation set, mixed mode, and division mode (integer or exact)
- Optional negatives for subtraction
- Streak tracking and gentle feedback

## Quick start
Requires Python 3.8+.

```bash
python3 math_trainer.py --help
python3 math_trainer.py --ops + - x / --minutes 3 --division integer --allow-negatives
```

## Options
- `--ops`: Choose operations from `+ - x /` (default: all)
- `--minutes`: Session length (default: 3)
- `--count`: Or use a fixed number of questions instead of minutes
- `--division`: `integer` for quotient with remainder (e.g., `7 / 3 = 2 r 1`), `exact` for decimal answers
- `--allow-negatives`: Allow negative results in subtraction
- `--range`: Operand range, `low-high` (default: 1-9)
- `--seed`: Seed RNG for reproducibility

## Examples
- Mixed operations for 5 minutes:
  ```bash
  python3 math_trainer.py --minutes 5
  ```
- Only multiplication table practice:
  ```bash
  python3 math_trainer.py --ops x --count 20 --range 1-12
  ```
- Integer division with remainder:
  ```bash
  python3 math_trainer.py --ops / --division integer --count 15
  ```

Enjoy training!
