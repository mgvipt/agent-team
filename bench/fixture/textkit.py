"""Small text utilities. Implement the three functions so that tests pass."""


def slugify(text: str, max_len: int = 50) -> str:
    """Lower-case ASCII slug: words joined by '-', no leading/trailing '-',
    accents removed (e.g. 'Café' -> 'cafe'), other non-alphanumerics dropped,
    cut to max_len without leaving a trailing '-'."""
    raise NotImplementedError


def top_words(text: str, n: int = 3, stopwords=frozenset()) -> list:
    """Return the n most frequent words as (word, count) tuples.
    Words are case-insensitive sequences of letters/digits/apostrophes.
    Ties are broken alphabetically. Stopwords are ignored."""
    raise NotImplementedError


def wrap(text: str, width: int) -> list:
    """Greedy word wrap into lines of at most `width` characters.
    Words longer than width are split into width-sized chunks.
    Raises ValueError if width < 1. Whitespace runs collapse to one space."""
    raise NotImplementedError
