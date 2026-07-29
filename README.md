# SeedVault

A local, offline desktop app for encrypting and decrypting seed phrases (12 or 24 words) into a custom `.xxxx` file format. No network calls, no telemetry — everything happens on-disk.

## Purpose

To Provide Full Offline Decryption and Encryption of Seed Phrases for Enhanced Security

![Alt Text](https://i.ibb.co/pjfDSn84/Screenshot-from-2026-07-29-23-45-10.png)

## Security Design

- **Key derivation:** Argon2id (time_cost=4, memory_cost=128MB, parallelism=2) over `password + magic_number + random salt`
- **Encryption:** AES-256-GCM (authenticated encryption — tampering and wrong-password/wrong-magic-number attempts are both rejected with the same generic error, to avoid leaking which factor was wrong)
- **Random values:** 32-byte salt and 12-byte nonce generated fresh per encryption via `os.urandom`
- **File format:** fixed binary header (magic bytes, version, seed type, salt, nonce, ciphertext length) followed by ciphertext+tag — see `seedvault/file_format.py` for the exact byte layout

## Install

```bash
pip install -r requirements.txt
```

## Build Commmand

Require PyInstaller
```bash
pip install pyinstaller
```

```bash
pyinstaller --noconfirm --onefile --windowed   --name SeedVault   --collect-all customtkinter   --collect-all darkdetect   --collect-all argon2   main.py
```

Requires Python 3.9+. On Linux you may also need the system `python3-tk` package (Tkinter is bundled on Windows/macOS Python installs).

## Run

```bash
python3 main.py
```

## Usage

**Encrypt tab**
1. Choose 12 or 24 words — the word grid rebuilds automatically
2. Fill in every word, a password, and a magic number (integer)
3. Optionally add notes
4. Click **Encrypt & Save** and choose where to save the `.xxxx` file

**Decrypt tab**
1. Click **Load .xxxx File** and select a previously saved vault
2. Enter the same password and magic number used to encrypt it
3. Click **Decrypt** — the seed grid and notes populate automatically on success

Wrong password, wrong magic number, or any file tampering will all surface as an "Authentication Failed" error.

## Project Structure

```
seedvault/
├── main.py                    # entry point
├── requirements.txt
└── seedvault/
    ├── crypto_engine.py        # Argon2id + AES-256-GCM
    ├── file_format.py          # binary .xxxx builder/parser
    ├── vault.py                 # validation, JSON serialization, orchestration
    └── gui.py                   # CustomTkinter interface
```

## Notes

- Losing the password, the magic number, or the file itself means the seed is unrecoverable — there is no backdoor or recovery mechanism by design.
- The magic number acts as a second secret factor (like a pepper) alongside the password; both are required to derive the correct key.
