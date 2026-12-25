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
