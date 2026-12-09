# External Gmail access

Normal file and Infisical OAuth backends remain supported. An operator may instead
explicitly supply `GMAIL_ACCESS_TOKEN` and `GMAIL_EXPECTED_ACCOUNT` in the process
environment. This mode verifies the account with Gmail's read-only `getProfile`
request before returning a client. It never opens a credential backend, refreshes
tokens, starts consent, or writes a token cache. Empty credentials, a missing
expected account, an identity mismatch or an upstream failure stop execution
without selecting another authentication method. Only the Gmail v1 API is
supported in this mode.

The Gmail download command does not initialize or probe an unrelated LLM client.

An external credential executor can supply a finite access token or a public
placeholder handled by its reviewed proxy. That executor must verify transport,
proxy and CA compatibility; no personal runner is an application dependency.
Keep real credentials out of command arguments, checked-in configuration and logs.

With this environment already selected, run `papertrail gmail-check` to verify
account access without loading a profile, creating credential directories,
searching messages, or downloading attachments. Output contains only success and
read-only status. `gmail-auth` refuses to reauthorize in external mode. Renewal
belongs to the external trusted credential manager; remove the explicitly selected
environment to return to the normal user-managed OAuth setup.
