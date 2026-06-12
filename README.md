---
title: Grandma Gets It
emoji: "G"
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 5.32.0
app_file: app.py
pinned: false
---

# Grandma Gets It

Grandma Gets It is a small Gradio app for the Hugging Face Build Small Hackathon.

The current recommended API path for this project is the OpenBMB sponsor API, using the OpenAI-compatible chat completions endpoint:

- `OPENAI_BASE_URL=http://35.203.155.71:8002/v1`
- `VISION_MODEL=MiniCPM-V-4.5`

Do not use the old Hugging Face router path, old sponsor ports, or old `MiniCPM-V-4.6` examples for this repo.

Upload a phone screenshot, and the app returns three simple answers in the screenshot's main language:

- What is this?
- Do I need to act?
- Risk warning

This MVP is designed for older adults and family members who need quick help understanding confusing phone screens such as SMS messages, account alerts, payment prompts, popups, login pages, and verification code screens.

## What It Does

1. Upload one screenshot
2. Analyze the screenshot with a vision model
3. Return three structured results in Chinese or English

## What It Does Not Do

- no multi-turn chat
- no voice input
- no automatic clicking
- no account login
- no guaranteed scam detection

## Run Locally

1. Install dependencies:

```bash
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

2. Create `.env` from `.env.example`.

3. Fill in the OpenBMB sponsor values:

- `OPENAI_API_KEY`: your real OpenBMB sponsor bearer key
- `OPENAI_BASE_URL`: `http://35.203.155.71:8002/v1`
- `VISION_MODEL`: `MiniCPM-V-4.5`

4. Start the app:

```bash
.\.venv\Scripts\python.exe app.py
```

If `OPENAI_API_KEY`, `OPENAI_BASE_URL`, or `VISION_MODEL` is missing or invalid, screenshot analysis will fail.

## Which Key To Use

- `OPENAI_API_KEY` in this project means the bearer key for the OpenBMB sponsor API.
- `HF_TOKEN` is only for Hugging Face features such as Spaces, account access, or other HF services.
- `HF_TOKEN` is not the value this app expects in `OPENAI_API_KEY`.
- The 401 issue seen before was caused by a copied sponsor key being wrong: `IlN2` was mistakenly written as `|IN2`.

If you are troubleshooting auth errors, re-check the key character by character before changing code or endpoints.

## Environment Variables

The app reads exactly these three variables:

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `VISION_MODEL`

Recommended current values for this repo:

- `OPENAI_API_KEY`: your OpenBMB sponsor bearer key
- `OPENAI_BASE_URL`: `http://35.203.155.71:8002/v1`
- `VISION_MODEL`: `MiniCPM-V-4.5`

## Deployment To Hugging Face Space

1. Create a new `Gradio` Space on Hugging Face.
2. Upload the project files.
3. In the Space settings, add these secrets:
   - `OPENAI_API_KEY`
   - `OPENAI_BASE_URL`
   - `VISION_MODEL`
4. Use the same OpenBMB sponsor values listed above.

Without valid secrets, the Space may start, but screenshot analysis will not work.

## Safety Note

This tool helps users understand screens and notice possible warning signs. For verification codes, transfers, passwords, unknown links, or account decisions, users should still confirm with family members or trusted contacts first.
