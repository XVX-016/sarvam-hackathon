# Security policy

Use fictional data in the public demo. Never put credentials, session cookies, private uploads or unredacted logs in an issue, recording or commit.

## Report a concern

Use GitHub's private vulnerability reporting option if available, or contact the repository maintainers privately. Include the affected commit, environment, impact and a minimal reproduction using your own synthetic data. Stop if another visitor's data becomes visible. Do not copy or publish it.

## Demo boundaries

- The two web interfaces use anonymous browser sessions. Anyone with the session cookie can access its workspace. Closing or clearing the session can remove access without deleting server records.
- These sessions do not establish a person's identity. Keep the local test-user override off outside isolated development. Do not rely on task IDs as access credentials.
- Google actions are simulated in demo mode. A configured Sarvam key can still incur charges and transmit input to the provider. Limit public traffic at the host and monitor usage.
- If a credential is exposed, the account owner should revoke and replace it, review usage and update the host secret store. Removing a file from a commit alone does not revoke a credential.
