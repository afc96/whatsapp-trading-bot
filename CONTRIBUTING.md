# Contributing

For a bug report, give the commit, operating system, input sequence, expected reply and actual reply. Replace phone numbers and message IDs with invented examples. For sensitive issues, see [Security](SECURITY.md).

For a proposed change, use a short-lived branch and keep each pull request focused on one behaviour. Follow the [setup](README.md#setup), run the [application tests](README.md#tests) and list the checks you ran. Use the separate SQL Server suite for ledger, receipt or migration changes. Run it against a disposable instance.

When a change affects confirmation or retry handling, include a regression test that checks the final account state as well as the reply. Update the [walkthrough](DEMO_SCRIPT.md) if a user-facing message or setup step changes.
