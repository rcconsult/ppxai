# Release Notes — v1.19.8

> **Scope:** a maintenance release: Office files, attachments and licence
> notices.
>
> - **Office previews** no longer hold up the server or wait for printers,
>   and the model can read old `.doc`, `.xls` and `.ppt` files.
> - **`@file`, `@git` and the other `@` references** now work in a message
>   with attachments.
> - **A missing API key is explained** in the chat.
> - **Fuller licence notices:** the Windows gap listed in v1.19.7 is
>   closed, and the web UI's JavaScript libraries have a notice.
>
> The v1 API gateway (`POST /v1/oneshot`) is unchanged on the wire.

## Branch

From master @ v1.19.7 (`b6f7f1f6`). `CHANGELOG.md` `[1.19.8]` lists every
change; these notes cover what a user, operator or integrator needs to know.

## Office files

- A preview is rendered outside the server's main loop, so a chat sent
  meanwhile no longer waits for it. Conversions run one at a time, with a
  LibreOffice profile of their own, so an open LibreOffice window no
  longer gets in the way.
- LibreOffice is told not to look up printers. On one Windows PC with an
  unreachable network printer, the first preview went from 59 s to about
  8 s.
- With LibreOffice installed, the model can read `.doc`, `.xls` and `.ppt`
  files. Without it, the tools say what is missing.
- The web app shows dates, percentages and other cell formats as Excel
  does, counts hidden sheets instead of showing them, and shows CSV cells
  as written.
- The slide tools no longer mix up two decks in one folder, text inside
  grouped shapes is read, and decks of 100 slides or more are in order.
- A file that cannot be rendered shows its text or the reason instead of
  a server error.

## Chat

- `@` references are read from the text you type, never from the attached
  files. `@file` beside a text attachment was tried with real models on
  Windows, macOS Intel and Linux; image, PDF and Office attachments were
  not tried that way.
- Without any API key, the chat names the missing key and the `.env` file
  it goes in.
- A file made by a shell command no longer triggers the "no write tool was
  called" warning.

## Licence notices

- **Windows:** the notices now name the libraries that come with Python
  (OpenSSL, SQLite, libffi, bzip2, liblzma, mpdecimal, Expat, zlib,
  Zstandard) and Microsoft's C runtime. A build fails on a native file it
  cannot account for, as on macOS and Linux.
- **All platforms:** added are texts that Pillow's wheels leave out, the
  ICU licence for the Unicode headers in tree-sitter, and code carried
  inside anthropic, jedi, mdit-py-plugins and setuptools.
- **Web UI:** its JavaScript libraries, including the HashiCorp HCL code
  (MPL-2.0) inside `hcl2-parser`, have a notice in the web UI zip and in
  ppxai-desktop's notice.

## Upgrade

No configuration changes are needed.

- **Building Windows binaries yourself** now needs uv's own Python, not
  python.org's:
  `uv sync --frozen --all-extras --no-build --managed-python --python 3.15.3`.
- Slide images now go to `~/.ppxai/.preview-cache/`. An old `slides/`
  folder next to a deck can be deleted if you did not create it.

## Known limitations

- **The licence notices may still miss something.** The build check works
  per file. Libraries embedded inside another package's file were searched
  for by name, so a rarer one could have been missed.
