#!/usr/bin/env python3
import argparse
import random
import sys
import time
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple


OperationSymbol = str


@dataclass
class Question:
    prompt: str
    correct_answers: List[str]


@dataclass
class Result:
    is_correct: bool
    user_answer: str
    correct_answers: List[str]
    elapsed_sec: float
    prompt: str


def parse_range(range_str: str) -> Tuple[int, int]:
    try:
        low_str, high_str = range_str.split("-")
        low, high = int(low_str), int(high_str)
    except Exception as exc:  # noqa: BLE001
        raise argparse.ArgumentTypeError("--range must be in form low-high, e.g., 1-9") from exc

    if low < 0 or high < 0 or low > high:
        raise argparse.ArgumentTypeError("--range must have non-negative bounds and low <= high")
    return low, high


@dataclass
class Config:
    operations: List[OperationSymbol]
    allow_negatives: bool
    division_mode: str  # 'integer' or 'exact'
    low: int
    high: int
    minutes: Optional[float]
    count: Optional[int]
    seed: Optional[int]


def format_integer_division(a: int, b: int) -> Tuple[str, List[str]]:
    q, r = divmod(a, b)
    prompt = f"{a} / {b} = ? (q r r)"
    return prompt, [f"{q} r {r}", f"{q}R{r}", f"{q} remainder {r}"]


def question_add(a: int, b: int) -> Question:
    return Question(prompt=f"{a} + {b} = ", correct_answers=[str(a + b)])


def question_sub(a: int, b: int, allow_negatives: bool) -> Question:
    if not allow_negatives and a < b:
        a, b = b, a
    return Question(prompt=f"{a} - {b} = ", correct_answers=[str(a - b)])


def question_mul(a: int, b: int) -> Question:
    return Question(prompt=f"{a} x {b} = ", correct_answers=[str(a * b)])


def question_div(a: int, b: int, mode: str) -> Question:
    b = b or 1
    if mode == "integer":
        # avoid b == 0; generate a dividend consistent with divisor to vary remainder
        a = a
        prompt, answers = format_integer_division(a, b)
        return Question(prompt=prompt, correct_answers=answers)
    else:
        # exact decimal up to 3 decimals; accept equivalent forms
        value = a / b
        answers = {str(value)}
        # accept rounded to up to 3 decimals and fraction form
        for d in range(0, 4):
            answers.add(f"{value:.{d}f}")
        # Simplest fraction form
        from math import gcd

        g = gcd(a, b)
        answers.add(f"{a//g}/{b//g}")
        return Question(prompt=f"{a} / {b} = ", correct_answers=sorted(answers))


def build_generator(cfg: Config) -> Callable[[], Question]:
    ops = cfg.operations

    def gen() -> Question:
        a = random.randint(cfg.low, cfg.high)
        b = random.randint(cfg.low, cfg.high)
        op = random.choice(ops)
        if op == "+":
            return question_add(a, b)
        if op == "-":
            return question_sub(a, b, cfg.allow_negatives)
        if op == "x":
            return question_mul(a, b)
        if op == "/":
            return question_div(a, b, cfg.division_mode)
        raise AssertionError("Unknown operation")

    return gen


def normalize_answer(text: str) -> str:
    text = text.strip()
    # unify common forms for integer division answers, e.g. "2 r 1", "2R1"
    text = text.replace("R", " r ")
    text = text.replace("  ", " ")
    return text


def ask_question(gen: Callable[[], Question]) -> Result:
    q = gen()
    start = time.perf_counter()
    try:
        user_text = input(q.prompt)
    except EOFError:
        print("\nEnded.")
        sys.exit(0)
    elapsed = time.perf_counter() - start
    user_norm = normalize_answer(user_text)
    correct_norms = [normalize_answer(ans) for ans in q.correct_answers]
    is_correct = user_norm in correct_norms
    return Result(
        is_correct=is_correct,
        user_answer=user_text,
        correct_answers=q.correct_answers,
        elapsed_sec=elapsed,
        prompt=q.prompt,
    )


def run_session(cfg: Config) -> None:
    rng = random.Random(cfg.seed)
    random.seed(cfg.seed)

    gen = build_generator(cfg)
    results: List[Result] = []
    end_time: Optional[float] = None
    if cfg.minutes is not None:
        end_time = time.time() + cfg.minutes * 60

    total_questions = cfg.count if cfg.count is not None else float("inf")

    try:
        idx = 0
        while idx < total_questions:
            if end_time is not None and time.time() >= end_time:
                break
            result = ask_question(gen)
            results.append(result)
            if result.is_correct:
                print("✅ Correct!", f"({result.elapsed_sec:.1f}s)")
            else:
                print(
                    "❌ Incorrect.",
                    f"Answer(s): {', '.join(result.correct_answers)}",
                    f"({result.elapsed_sec:.1f}s)",
                )
            idx += 1
    except KeyboardInterrupt:
        print("\nSession interrupted.")

    if not results:
        print("No questions answered.")
        return

    correct = sum(1 for r in results if r.is_correct)
    total = len(results)
    avg_time = sum(r.elapsed_sec for r in results) / total
    best_streak = 0
    current_streak = 0
    for r in results:
        if r.is_correct:
            current_streak += 1
            best_streak = max(best_streak, current_streak)
        else:
            current_streak = 0

    print("\n--- Summary ---")
    print(f"Correct: {correct}/{total} ({(100*correct/total):.0f}%)")
    print(f"Avg time: {avg_time:.1f}s per question")
    print(f"Best streak: {best_streak}")


def parse_args(argv: List[str]) -> Config:
    parser = argparse.ArgumentParser(description="Mental math trainer (1–9 by default)")
    parser.add_argument("--ops", nargs="*", default=["+", "-", "x", "/"], choices=["+", "-", "x", "/"], help="Operations to drill")
    parser.add_argument("--minutes", type=float, default=3.0, help="Session length in minutes (ignored if --count is set)")
    parser.add_argument("--count", type=int, default=None, help="Fixed number of questions instead of minutes")
    parser.add_argument("--division", choices=["integer", "exact"], default="integer", help="Division answer type")
    parser.add_argument("--allow-negatives", action="store_true", help="Allow negative answers in subtraction")
    parser.add_argument("--range", type=parse_range, default=(1, 9), help="Operand range low-high")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")

    ns = parser.parse_args(argv)
    low, high = ns.range

    return Config(
        operations=ns.ops,
        allow_negatives=ns.allow_negatives,
        division_mode=ns.division,
        low=low,
        high=high,
        minutes=None if ns.count is not None else ns.minutes,
        count=ns.count,
        seed=ns.seed,
    )


def main(argv: List[str]) -> int:
    cfg = parse_args(argv)
    try:
        run_session(cfg)
        return 0
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
