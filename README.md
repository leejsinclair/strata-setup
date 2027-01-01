# strata-setup

Installs and runs [Strata](https://www.stratat.com/en/install), a local LLM server,
and stops Ollama and similar software while it runs.

## Use

```sh
./stratactl check      # hardware, disk, and what is competing for it
./stratactl install    # once; installs into ~/.local, no sudo
./stratactl plan       # what would be downloaded
./stratactl up         # stop Ollama etc., download the model, start Strata
./stratactl ask "Hello"
./stratactl down       # stop Strata, bring Ollama etc. back
```

The API is OpenAI-compatible at `http://127.0.0.1:8080/v1`.
Choose the model, port and what gets stopped in `config.env`.

## Development process

Claude Code writes the code and stays in charge. Two plugins check its work at the
end of each turn. No model router is involved.

| Who | Job | When |
|---|---|---|
| SonarQube ([sonarhook](../sonarhook)) | Rule-based scan of the files Claude changed | End of turn; Claude waits for it |
| Strata (`plugin/` here) | Looks for logic bugs in the same changes | End of turn, in the background |
| Claude Code | Checks each hint, fixes the real ones, records a verdict | When a check reports something |

Strata wakes Claude at most twice per prompt. If Strata or SonarQube is off, the
session carries on with a notice. Reports are in `docs/.strata-review/` (hidden from
git) and `docs/.sonar-review/`.

Commands Claude can use, or you can run from `plugin/bin/`:

| Command | What it does |
|---|---|
| `strata-run -- npm test` | Shortens long output to the failures; keeps the exit code |
| `strata-commit-msg` | Drafts a message from staged changes; never commits |
| `strata-explain` | Explains low-priority SonarQube issues |
| `strata-review stats` | Shows how many hints turned out to be real |

After about 20 reviews, look at `strata-review stats`. If fewer than a third of the
hints were real, the review isn't earning its keep.

### Add it to a project

Run these in the project folder. `--scope local` affects only you and only that project.

```sh
claude plugin marketplace add ~/projects/strata-setup
claude plugin marketplace add ~/projects/sonarhook
claude plugin install strata-review@strata-setup --scope local
claude plugin install sonar-review@sonarhook --scope local
```

For SonarQube the project also needs a `sonar-project.properties` with a
`sonar.projectKey`, and a working `SONAR_TOKEN` in its `.env`.

### Turn it off

Start Claude Code with `STRATA_REVIEW_DISABLE=1` or `SONAR_REVIEW_DISABLE=1`, or run
`claude plugin disable strata-review@strata-setup --scope local`.

### Limits

- Strata also reviews files changed through shell commands such as `sed -i`, unless
  the same command commits them. `sonarhook` doesn't see shell edits at all.
- Large changes are only partly reviewed (about 36,000 characters per turn). The
  report lists what was left out.

Run the plugin's tests with `python3 tests/test_plugin.py`.

## Stopping Ollama

`up` stops Ollama until `down` or the next reboot. To keep it off across reboots:

```sh
./stratactl stop-others --disable
./stratactl start-others           # undo
```

Here Ollama is a systemd user service with `Restart=always`, so `pkill ollama`
does not work: systemd starts it again within seconds. LiteRAG needs Ollama and
will not work while it is stopped.

## This PC

Checked 2027-01-01: GTX 1660 Ti (6 GB), 32 GB RAM.

- **Inkling-2-Mini SQ-10 works**, at about 11 tok/s with short prompts. It uses
  about 3.4 GB of GPU memory. Strata turned drafting off because its own test
  showed no speedup on this card.
- **Memory is the tighter limit.** About 7 GB of RAM was still available with the
  model loaded and GitLab and SonarQube running. There is no swap.
- **The website's Q2_0 result does not apply here.** It was for an RTX 4090 with
  64 GB RAM. Q2_0 needs about 51 GB of RAM and 74 GB of disk.
- **The GPU is not on Strata's official list** (RTX 20 and newer). Strata 0.2.37
  added code for GTX 16-series cards, and its contributor reported about 55 tok/s
  on a GTX 1660 SUPER with a Qwen4-35B-A3B model.

## Why not `git clone` and `setup.sh`?

The website shows that route, but Strata's own docs describe it as the source
install. This project uses their release installer, which checks the download's
checksum and signature.

## Remove Strata

Strata documents no uninstall command. Run `./stratactl down`, then delete
`~/.local/bin/strata` and `~/.local/share/strata` (this includes downloaded models,
unless you set `DATA_DIR`).
