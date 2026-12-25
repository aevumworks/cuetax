# Notebook examples can drift in both prose and field nesting

A narrow static qualification of the Gemini Cookbook Grounding notebook,
not a model evaluation or a server compatibility test.

The public [SDK report #2727](https://github.com/googleapis/python-genai/issues/2727)
described an unsupported top-level video metadata argument. Three
public notebook revisions illustrate how the syntax and prose evolved:

| Revision | Code location of frame-rate setting | Prose points to legacy field |
| --- | --- | --- |
| [a171c99](https://github.com/google-gemini/cookbook/blob/a171c9983be57ebf09bd219680259e4e23479b1d/quickstarts/Grounding.ipynb) | Legacy GenerateContent Part.video_metadata.fps | yes |
| [f15f357](https://github.com/google-gemini/cookbook/blob/f15f357ecfe0fa4d64356b1edf8107950d768ba3/quickstarts/Grounding.ipynb) | Interactions create keyword video_metadata | yes |
| [f4671ad](https://github.com/google-gemini/cookbook/blob/f4671addda4dcb866bee3f645ae600961adcce93/quickstarts/Grounding.ipynb) | Interactions video block fps directly | yes |

The last notebook's exact blob is 689789c8388fa561a20475fac38af4d6186c92ee.
Its install cell permits google-genai >=2.9.0. The current
[official custom-frame-rate guide](https://ai.google.dev/gemini-api/docs/video-understanding#custom-frame-rate)
instead places the sampling field under the video's static processing
configuration. The distinction is semantic, not a preference about prose.

Download that exact notebook and the selected published wheels into
a separate directory. No wheel is imported or installed. For example:

```sh
python -m pip download --no-deps google-genai==3.12.0
python audit.py Grounding.ipynb google_genai-3.12.0-py3-none-any.whl
python audit.py Grounding.ipynb google_genai-3.12.0-py3-none-any.whl --nested-fps-control
python -m unittest discover -s . -v
```

Independent inspection of five actual published wheels:

| Version | Direct VideoContentParam.fps declared? | StaticMediaProcessingParam.fps declared? |
| --- | --- | --- |
| 2.9.0 | no | no |
| 2.11.0 | no | no |
| 2.34.0 | no | yes |
| 3.0.0 | no | yes |
| 3.12.0 | no | yes |

The static AST replay finds the same unknown direct video field in
all five. A controlled local change moving the field inside the
static processing object removes that direct-field mismatch on the
three later sampled wheels; the earlier two still lack the processing
schema. We did not determine the first supporting release.

The checker only compares declared field names from explicit generated
TypedDict classes with a narrowly structured literal call adjacent to
the specified heading. It does not interpret dynamic dictionaries,
required fields, all unions, arbitrary notebook text or runtime
serialization. A null nested-field result means not checked (or no
matching schema), not a pass. The source notebook and wheels are not
bundled, executed, edited or sent to any API. No claim is made that
a given model or YouTube input accepts the request in production,
or that the SDK necessarily rejects undeclared dictionary keys.
The latest sampled current code has a static schema mismatch; updating
the prose, code and tested dependency target together is a sensible
review candidate. No upstream comment or PR was submitted.

Wheel SHA-256 values for the exact local evidence:

- `google_genai-2.11.0-py3-none-any.whl`: `5bc8186100e1d34d691fbe0cba392b7e04e98d286ca952323a6672d054accf95`
- `google_genai-2.34.0-py3-none-any.whl`: `a4cb02aebc4c357f863d2938132f0e3f7967fc5e00b8a4078673f68aad340665`
- `google_genai-2.9.0-py3-none-any.whl`: `2a79e2b08e8439f5f25c2b42f98e3f3e8ea4be9c9265f5d7321580dbaf2764f4`
- `google_genai-3.0.0-py3-none-any.whl`: `af56a7754312c3a4a562e100160d05b701d03d5f49101e6c85796694a789ae07`
- `google_genai-3.12.0-py3-none-any.whl`: `5e4568139b26829212b5925462a3d3d17d76f68958289b44575a9c80fb01103c`


## Separate runtime replay: static absence does not predict wire behavior

The static checker above never imports a wheel. In this **separate**
controlled experiment, seven installed SDK versions executed their real
Interactions request construction against an in-process mock transport.
Both sync and async clients were supplied mock transports and the
Python socket connection/DNS functions were blocked during the replay.
The model, API key and media URL were fictional; the mock always
returned a synthetic error. No service, media download or actual API
request was made.

Run only in an isolated Python environment with one of the seven
explicitly sampled versions of google-genai installed. For example:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install google-genai==3.12.0
python mock_replay.py
```

The script captures only whether a synthetic request reached the mock
and the two relevant video fields, asserting the recorded result for
that version. Actual Python 3.12.16, Pydantic 2.13.4, google-auth 2.63.7,
tenacity 9.1.4, requests 2.34.2; HTTPX 0.28.1 for 2.x and HTTPX2
2.18.2 for 3.x.

| SDK | Top-level legacy video_metadata | Direct video fps | Nested processing.fps |
| --- | --- | --- | --- |
| 2.9.0 | rejected locally | omitted | omitted |
| 2.11.0 | rejected locally | omitted | omitted |
| 2.17.0 | rejected locally | omitted | omitted |
| 2.18.0 | rejected locally | omitted | retained |
| 2.34.0 | rejected locally | omitted | retained |
| 3.0.0 | rejected locally | retained | retained |
| 3.12.0 | rejected locally | retained | retained |

All three video-block variants reached the fake transport once on
each version. The old top-level keyword was rejected before the mock
in all seven. The plain control never contained a sampling setting.
The direct-field variant's serialized setting disappears in all five
sampled 2.x versions, even though the call reaches the mock; two
sampled 3.x versions preserve that undeclared field. The correct
nested spelling, according to the current published guide, survives
serialization in four sampled wheels starting at the verified boundary below.

See the [actual observed records](observed-mock-requests.json).
This clarifies **why** both the static contract and actual SDK replay
matter: a missing declaration alone cannot tell whether a field is
rejected, discarded, or forwarded. The 3.x direct-field behavior
does not establish backend acceptance or effect on model sampling.
The synthetic mock error is deliberate, not an observed service
failure. This optional runtime experiment is not part of the
dependency-free static pilot or its strict default CI suite.


## Resolve the advertised dependency floor, rather than guess it

The initial five-wheel sample did not identify when the documented
nested form first appeared. A separate repeatable inventory now
examines **all 29 stable releases** in the explicitly bounded
google-genai 2.9.0–2.34.0 range listed by the package index on
December 26, 2026: each minor release and the three patch releases
2.12.1, 2.18.1 and 2.30.1. It requires all 29 local wheel files and
checks their embedded package/version metadata. No SDK code executes
during this inventory.

```sh
python -c "from version_floor import VERSIONS; print(' '.join(VERSIONS))"
# Download those exact wheels independently, without dependencies, to wheels/.
python version_floor.py wheels/
```

The [recorded complete matrix](observed-version-floor.json) contains
the SHA-256 of every wheel. The checker follows the generated
VideoContentParam.processing annotation through ProcessingParam and
MediaProcessingParam to StaticMediaProcessingParam, and checks its
fps field. The result:

- 2.9.0–2.17.0: no linked static fps declaration (10 releases).
- 2.18.0–2.34.0: linked static fps declaration in all 19 releases.
- None of the 29 declares a direct fps field on the video block.

The boundary is independently corroborated by actual **2.17.0 and
2.18.0** SDK mock-transport runs added to the previous experiment
(28 total runtime controls across seven explicitly tested versions).
In 2.17.0 the nested setting disappears before the mock transport;
in 2.18.0 the same named field survives, with the direct field
still omitted. Both reject the obsolete top-level keyword before
the mock.

Within the specified stable-release range, 2.18.0 is thus the first
version with this exact linked declaration, and the two boundary
versions differ in actual serialization. A sample intended to use
the documented nested form should not claim the earlier 2.9.0
dependency floor is sufficient for that local behavior. This does
not establish the minimum backend-compatible SDK for arbitrary
models, prereleases, later package versions or other features.
