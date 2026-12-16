# Local receiver journal

Python standard library. Each call to read_journal reads a single snapshot.
The public API is reader.read_journal(path), returning records in file order.
Contract and maintenance notes live in docs/.
