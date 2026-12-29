# Libroubli

**Get your personal data erased from data brokers, from your own mailbox.**

Libroubli is a free command-line tool. It knows more than 600 data brokers, picks the law that protects you (GDPR or CCPA), writes each erasure request and opens it as a draft in your mail client. You read the draft and send it yourself. Libroubli then tracks the legal deadlines and prepares the reminders.

The full documentation is in French: [README](README.md), [step-by-step guide](GUIDE.md) and [wiki](https://github.com/gridboy/libroubli/wiki). The command names, prompts and messages of the tool are in French too. Letters to brokers outside France, Belgium, Switzerland and Luxembourg are in English.

## Who can use it

Residents of the European Union, Iceland, Liechtenstein, Norway, the United Kingdom, Switzerland and the United States.

| You live in | Law cited |
|---|---|
| EU, Iceland, Liechtenstein, Norway | GDPR, Articles 17, 21, 15, 19 and 12(3) |
| California | CCPA, for US brokers |
| United Kingdom, Switzerland, other US states | voluntary removal request |

## What it does

- One letter per broker address, with a unique reference in the subject line.
- Drafts only: nothing leaves your computer until you click Send in your own mail client.
- Simulation by default. No command opens a draft without `--confirmer`.
- No server and no account. Your profile and your history stay on your disk.
- Deadline tracking, one reminder per silent broker, then an access request to check the erasure.
- Letters carry your name and one contact address. They add a postal address or a phone number only when the broker needs it to find you.

## With an AI assistant

[`AGENTS.md`](AGENTS.md) sets the rules for an assistant such as Claude Code, Codex or Cursor. The assistant runs simulations and reads `--json` output, which carries neither your name nor the text of the letters. You read and send every letter yourself.

## What it does not do

- It does not check which brokers hold your data. It writes to every broker in the categories you accept, so some brokers learn your name and contact address. Use an address reserved for these requests.
- It does not fill in web forms, solve captchas or read replies.

## Install

Python 3.11 or later and Git:

```
git clone https://github.com/gridboy/libroubli.git
cd libroubli
python3 -m venv .venv
.venv/bin/pip install ./outil
.venv/bin/libroubli init
```

## The open registry

`registre/courtiers/` holds one YAML file per broker: contact address or opt-out form, country, category, source. Other tools may reuse it under the EUPL 1.2. Corrections are welcome: see [CONTRIBUTING](CONTRIBUTING.md).

## Licence

[EUPL 1.2](LICENSE) for the code, the registry and the letter templates. Credits are in [`registre/CREDITS.md`](registre/CREDITS.md).
