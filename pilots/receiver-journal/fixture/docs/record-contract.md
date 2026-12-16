# Receiver file contract
A physical LF byte commits the preceding record. CRLF is supported, but a
bare CR and Unicode line separators are not commit boundaries. Read through
the last LF only. Anything after it is an incomplete append, even if
syntactically valid or not UTF-8. Ignore ASCII-whitespace-only committed lines.
All other committed frames must decode as strict UTF-8 and contain one JSON
value. Nonfinite JSON tokens (NaN, Infinity, -Infinity) are invalid. On
failure raise JournalError("line N") with the original 1-based physical line
number (including blank frames). The file encoding has no BOM; reject an
initial BOM in a committed record. Do not alter the API or require packages.
