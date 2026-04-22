import asyncio
from unittest.mock import AsyncMock

import pytest

import main
from main import build_parser


@pytest.mark.parametrize("value", ["0", "-1"])
def test_concurrency_rejects_values_lower_than_one(value, capsys):
    parser = build_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--search", "Renault Clio", "--concurrency", value])

    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert "--concurrency" in captured.err
    assert "1 veya daha büyük" in captured.err


@pytest.mark.parametrize("value", ["abc", "1.5"])
def test_concurrency_rejects_non_integer_values(value, capsys):
    parser = build_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--search", "Renault Clio", "--concurrency", value])

    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert "--concurrency" in captured.err
    assert "invalid" in captured.err


@pytest.mark.parametrize("value", ["0", "-1"])
def test_max_pages_rejects_values_lower_than_one(value, capsys):
    parser = build_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--search", "Renault Clio", "--max-pages", value])

    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert "--max-pages" in captured.err
    assert "1 veya daha büyük" in captured.err


@pytest.mark.parametrize("value", ["abc", "1.5"])
def test_max_pages_rejects_non_integer_values(value, capsys):
    parser = build_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--search", "Renault Clio", "--max-pages", value])

    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert "--max-pages" in captured.err
    assert "invalid" in captured.err


def test_valid_numeric_arguments_are_accepted():
    parser = build_parser()

    args = parser.parse_args(
        ["--search", "Renault Clio", "--concurrency", "3", "--max-pages", "5"]
    )

    assert args.concurrency == 3
    assert args.max_pages == 5


def test_max_pages_defaults_to_none_when_not_provided():
    parser = build_parser()

    args = parser.parse_args(["--search", "Renault Clio", "--concurrency", "3"])

    assert args.concurrency == 3
    assert args.max_pages is None


def test_invalid_concurrency_fails_before_scraping_starts(monkeypatch):
    parser = build_parser()
    async_main_mock = AsyncMock()
    monkeypatch.setattr(main, "async_main", async_main_mock)

    with pytest.raises(SystemExit) as exc_info:
        args = parser.parse_args(["--search", "Renault Clio", "--concurrency", "0"])
        asyncio.run(main.async_main(args))

    assert exc_info.value.code == 2
    async_main_mock.assert_not_called()
