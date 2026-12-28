# Raw slash-command argument fidelity

[Gemini CLI #31094](https://github.com/google-gemini/gemini-cli/issues/31094)
reports multiline argument loss. The isolated parser from pinned source
65067659da4db7a7f354379b7aa118b3cf2b749a is replayed with Node 24 and no
model or shell call. In 13 synthetic inputs the existing parser loses
internal whitespace in 10; the local span-preserving candidate accepts
all 13 while preserving resolved command identity and canonical route.
Cases include Python indentation, CRLF, tabs, quoted spaces, NBSP, CJK,
nested paths, alias precedence, and fallback from a no-args child to its
parent. This candidate deliberately retains current outer trimming and
separator handling. It isn't an integrated Gemini patch, a shell escaping
test, or a complete proof of command semantics.

The independent stdlib CLI checks whether an already-approved UTF-8 byte
range in the original input survives delivery. Provide original and
delivered arguments as separate settled UTF-8 files, the recorded
original SHA-256 and independently chosen zero-based half-open byte
offsets. For `/review a  b`, the expected argument occupies [8,12).
No parsing or shell expansion is performed.

```sh
python -S -B pilots/slash-argument-span/span_receipt.py input.txt args.txt --source-sha256 APPROVED_PIN --start 8 --end 12
```

Exit 0 exact, 1 changed, 2 invalid input or pin. Each file is limited to
4 MiB; ranges splitting a UTF-8 character are refused even when empty.
No text content is printed. Digests and lengths may still disclose
metadata. This is a comparison of settled files, not a live monitor or
proof of where the receiving system obtained its input.
