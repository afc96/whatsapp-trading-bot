# Presentation Slides Outline

Maximum 10 slides.

## Slide 1 — Title

ZMX & C-Trade WhatsApp NLP Trading Assistant

## Slide 2 — Problem

Many investors are mobile-first and may find trading platforms complex. WhatsApp voice/text trading lowers the barrier to market participation.

## Slide 3 — Solution

A WhatsApp chatbot that understands natural language, maps it to trading intents, performs MSSQL operations, and replies in plain language.

## Slide 4 — Architecture

Twilio WhatsApp → Flask webhook → speech transcription → hybrid NLP → conversation/action handler → MSSQL → response generator → WhatsApp reply.

## Slide 5 — NLP Approach

Hybrid parser: deterministic rules, aliases, fuzzy matching, number extraction, optional LLM fallback. Handles varied phrasing, starter symbols, ZMX/C-Trade symbols, and partial commands.

## Slide 6 — Core Features

Buy, sell, portfolio, transaction history, price check, account balance, plus market prices/help.

## Slide 7 — Safety and Reliability

Trade confirmation, holdings/cash validation, idempotency for Twilio retries, audit logs, parameterized SQL, transactional order execution.

## Slide 8 — Demo Flow

Show price, portfolio, balance, buy with confirmation, sell with validation, transaction history, partial command clarification, voice note.

## Slide 9 — Technical Highlights

Modular Flask services, MSSQL integration, voice transcription, local API fallback, testable NLP layer, clean setup scripts.

## Slide 10 — Criteria Coverage and Next Steps

Maps to the judging rubric: NLP accuracy, feature completeness, MSSQL integration, WhatsApp UX, and code quality. Next: production trading engine integration, persistent sessions, stronger KYC linkage, production deployment, and more local languages.
