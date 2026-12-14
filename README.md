# AI & Philosophy

Short notes and reflections on technology, AI, and the world around us. The project contains both the writing and the static website used to publish it.

**[Read at olchawa.net](https://olchawa.net/)** · **[Blog](https://olchawa.net/blog/)**

## Content

Notes are written in four languages:

| Language | Address | File suffix |
|---|---|---|
| English | [olchawa.net/blog/](https://olchawa.net/blog/) | `.md` |
| Polish | [olchawa.net/pl/blog/](https://olchawa.net/pl/blog/) | `.pl.md` |
| French | [olchawa.net/fr/blog/](https://olchawa.net/fr/blog/) | `.fr.md` |
| German | [olchawa.net/de/blog/](https://olchawa.net/de/blog/) | `.de.md` |

Files use the `N.YYYYMMDD[language].md` naming convention. The number connects translations of the same note; a missing translation does not break the website.

**Status:** active writing and publishing project.

## Local preview

Requirements: Python 3 and Hugo Extended.

```bash
git clone https://github.com/TOlchawa/ai_and_philosophy.git
cd ai_and_philosophy
python3 site/prepare_content.py
cd site
hugo server
```

Hugo prints the local preview address after startup.

To add a note, create the appropriate Markdown files in the repository root and push them to `main`. Front matter can override the title or mark a note as a draft. Detailed instructions are in [site/README.md](site/README.md).

## Repository structure

| Path | Purpose |
|---|---|
| `*.md` | source notes in four languages |
| `site/` | Hugo configuration, layouts, content preparation, and homepage data |
| `deploy/` | deployment configuration and synchronization scripts |
| `linkedin-export/` | tools for processing LinkedIn exports |
| `.github/workflows/site.yml` | website build, checks, and deployment |

## Tests and automation

The `site` GitHub Actions workflow builds the website on pushes and pull requests. Deployment starts only from `main` when `DEPLOY_ENABLED` is configured. LinkedIn export tools have Python tests in `linkedin-export/tests/`.
