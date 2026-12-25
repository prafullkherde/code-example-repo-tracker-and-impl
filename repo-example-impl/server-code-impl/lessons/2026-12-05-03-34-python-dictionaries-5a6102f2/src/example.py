import string

def _clean_word(word: str) -> str:
    """Return a lower‑cased word stripped of surrounding punctuation."""
    return word.strip(string.punctuation).lower()

def word_frequencies(text: str) -> dict[str, int]:
    """Count how often each word appears in *text*.

    The function:
    * splits the text on whitespace,
    * normalises each token with :func:`_clean_word`,
    * updates a dictionary mapping words to their occurrence count.

    Empty strings or tokens that become empty after cleaning are ignored.
    """
    freq: dict[str, int] = {}
    for raw in text.split():
        word = _clean_word(raw)
        if not word:
            continue
        if word in freq:
            freq[word] += 1
        else:
            freq[word] = 1
    return freq

if __name__ == "__main__":
    sample_text = "Hello world! Hello Python."
    result = word_frequencies(sample_text)
    print(result)
