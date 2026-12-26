# github-get-attachment-url

[日本語](./github-get-attachment-url.ja.md)

A skill that uploads local files (images, videos, documents, archives and so on) to GitHub and gets their `user-attachments` URLs without creating an issue.

> [!WARNING]
> **Archived (2026-09).** GitHub CLI v2.99.0 supports `gh issue|pr create/edit/comment --attach <file>`, so prefer that.
> This skill is needed only for uploading documents / archives (PDF, zip, …) and for getting a URL without posting anything.

## Install

```sh
gh skill install tbsten/skills github-get-attachment-url
```

## Usage

```
Upload this PDF to GitHub and give me the URL.
```

You can also ask for embeddable Markdown instead of the raw URL, and pass several files at once.

## What It Does

1. On first use, it asks before installing Playwright and Chromium into a dedicated cache
2. It opens a GitHub issue draft in a visible Chromium window. If you are not signed in, it waits up to 5 minutes for a manual sign-in (the profile is reused next time)
3. It attaches the files to the draft, waits for the uploads, and returns the generated URLs. **The issue is never submitted**

The browser steps are run the same way every time by the bundled [`scripts/run.sh`](./github-get-attachment-url/scripts/run.sh). The output format is in [`SKILL.md`](./github-get-attachment-url/SKILL.md).

## Prerequisites and Cautions

- Python 3.11+
- A GitHub account you can sign in to interactively (a real browser window opens on first use and when the session expires)
- Network access to install Playwright and Chromium on first use
- Uploaded files get URLs anyone can open. Unless the user explicitly asked for the upload, the agent confirms the files before running
- Files that may contain secrets, credentials or personal information are never uploaded without explicit approval
