# say-as-expand

SSML `<say-as>` tag expansion to natural-language text. Drop-in preprocessing for any TTS pipeline — model-agnostic, dependency-light, ~280 lines of pure Python.

```python
from say_as_expand import expand_say_as

expand_say_as('Born on <say-as interpret-as="date">1999-12-31</say-as>.')
# → 'Born on December thirty-first, nineteen ninety-nine.'

expand_say_as('Total: <say-as interpret-as="currency">$1,234.56</say-as>.')
# → 'Total: one thousand two hundred thirty-four dollars and fifty-six cents.'

expand_say_as('Call <say-as interpret-as="telephone">+1-555-867-5309</say-as>.')
# → 'Call plus one five five five eight six seven five three zero nine.'
```

## Why

Most open-source TTS models ignore `<say-as>` SSML tags or handle them inconsistently. They tokenize "12/05/2026" as "twelve slash zero five slash twenty-twenty-six" and "$1,234.56" as "dollar sign one comma two three four point five six". This library expands the tags to clean prose **before** the text reaches the model — so any TTS engine can pronounce numbers, dates, currency, and acronyms naturally.

Built and battle-tested in production at [TTS.ai](https://tts.ai) where it preprocesses every TTS request across 30+ open-source models.

## Install

```bash
pip install say-as-expand                  # English-only, no deps
pip install say-as-expand[multilang]       # add num2words for ~30 more languages
```

## Supported `interpret-as` values

| value | input | spoken as |
|---|---|---|
| `cardinal` (alias `number`) | `1234` | one thousand two hundred thirty-four |
| `ordinal` | `21` | twenty-first |
| `date` | `1999-12-31` | December thirty-first, nineteen ninety-nine |
| `time` | `14:30` | two thirty PM |
| `telephone` | `+1-555-867-5309` | plus one five five five eight six seven… |
| `currency` | `$1,234.56` | one thousand two hundred thirty-four dollars and fifty-six cents |
| `spell-out` (alias `characters`) | `NASA` | N A S A |

### Date format hint

Default is `mdy` for English, `dmy` everywhere else. Override with the `format` attribute:

```python
expand_say_as('<say-as interpret-as="date" format="dmy">26/04/2026</say-as>')
# → 'April twenty-sixth, twenty twenty-six'
```

### Currency code

Auto-detects `$ / € / £ / ¥`. Override with the `currency` attribute:

```python
expand_say_as('<say-as interpret-as="currency" currency="GBP">100</say-as>')
# → 'one hundred pounds'
```

Supported codes (English): USD, EUR, GBP, JPY, CNY, INR, MXN, CAD, AUD.

## Multilingual

English is fully supported with native Python — no dependencies. For the other 30+ languages `num2words` covers (cardinals + ordinals), install the `multilang` extra:

```bash
pip install say-as-expand[multilang]
```

```python
expand_say_as('<say-as interpret-as="cardinal">1234</say-as>', language='es')
# → 'mil doscientos treinta y cuatro'
```

When `num2words` isn't installed and the language isn't English, the library falls back to English number expansion rather than crashing — your TTS won't ship empty output.

## API

```python
def expand_say_as(text: str, language: str = 'en') -> str: ...
```

Single function. Idempotent. Thread-safe. Returns input unchanged when no `<say-as>` tag is present, when the tag has an unrecognized `interpret-as` value, or when the inner content can't be parsed (e.g. malformed date) — your TTS pipeline never gets an empty string.

## Performance

Regex-based parsing — no XML parser, no external libs in the hot path. Sub-millisecond on any reasonable input. The full benchmark suite (47 tests) runs in 0.001s.

## Use case

```python
# Before TTS dispatch:
text = expand_say_as(user_text, language=request_language)
audio = your_tts_model.synthesize(text)
```

Works with any TTS engine — Kokoro, Piper, MeloTTS, Bark, Chatterbox, CosyVoice, Tortoise, etc. The expansion happens before the model's tokenizer ever sees the text.

## Testing

```bash
pip install -e .[dev]
python -m unittest discover -s tests
# or: pytest
```

47 tests covering happy paths, malformed input, multiple-tags-in-one-string, currency singular/plural, year-speech rules, AM/PM auto-pick.

## License

Apache-2.0. See `LICENSE`.

## Origin

Extracted from the [TTS.ai](https://tts.ai) codebase 2026-04-26 as part of an open-source-everything-not-the-moat policy. The original module preprocesses every TTS request across the platform's 30+ open-source models. We keep this in lockstep with our internal copy at `gpu-server/converter/say_as.py` — bug fixes flow both directions.
