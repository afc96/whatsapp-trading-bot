# Security and demo data

This project simulates trades. Use a disposable database and invented customer records. Keep the local API on loopback. For the optional WhatsApp demo, expose only the dedicated signed webhook listener described in the [setup guide](README.md#twilio-whatsapp-setup).

Use a unique database password per installation. If you previously used a shared example password, change it in SQL Server and update your local configuration. Editing the environment file alone leaves an existing database password unchanged.

## Reporting a concern

Please keep credentials, phone numbers, media and message contents out of public issues. Use GitHub’s private vulnerability reporting option if available. Otherwise, request a private contact channel without including sensitive details. Include the affected revision and the smallest example that uses fictional records. If a credential was exposed, its owner should revoke or rotate it promptly.
