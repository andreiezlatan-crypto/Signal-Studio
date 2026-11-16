# GitHub sign-in for private updates

Signal Studio uses the **GitHub App device flow**. Users click **Connect with GitHub**, enter the displayed short code in their browser, and authorize the app with their invited GitHub account. They do not create a personal access token. This does not give access to users who were not invited to the repository.

## One-time owner setup

The repository owner registers one GitHub App for all desktop installations:

1. Open [Register a GitHub App](https://github.com/settings/apps/new) while signed in as the repository owner.
2. Choose a unique name, such as `Signal Studio Updates <your-account>`. Set the homepage to `https://github.com/andreiezlatan-crypto/Signal-Studio`.
3. Enable **Device Flow**. This flow does not use a callback server, client secret or private key. Leave the user-authorization callback unset if optional; do not enable authorization during installation.
4. Disable **Active** under Webhook; this desktop updater does not receive webhooks.
5. Under **Repository permissions**, grant **Contents: Read-only**. Metadata read access is provided by GitHub. Do not request write or account permissions.
6. Allow installation on **Any account** so invited users can authorize the app. This makes the app registration available to other accounts; it does **not** change the repository's private visibility or grant those accounts access to the repository.
7. Create the app. Leave user access token expiration enabled: Signal Studio supports refreshing device-flow tokens without a client secret.
8. Open **Install App**, install on the account owning the repository, select **Only select repositories**, and choose **Signal-Studio**. Ordinary invited users authorize this existing installation; they do not install the app on their personal repositories.
9. On the app's General page, copy **Client ID**, not the numeric App ID. This is a public identifier. Put it in `assets/github_app.json`:

   ```json
   { "client_id": "YOUR_PUBLIC_GITHUB_APP_CLIENT_ID" }
   ```

10. Commit that public configuration before building the desktop release. Assets are included in each installer. Do not add a client secret, private key or user token.

For local testing, `SIGNAL_STUDIO_GITHUB_CLIENT_ID` overrides the bundled Client ID. End users should not need to set an environment variable or enter the Client ID themselves.

The bundled public Client ID is `Iv23liESAO71t3Rhuxzi`, supplied by the repository owner. Device Flow must be enabled and the GitHub App must be installed on Signal-Studio with Contents read access. A build with an empty Client ID reports a setup requirement. Registering and authorizing the real GitHub App require access to the owner's GitHub account.

## User workflow

1. Accept the repository invitation.
2. In Signal Studio, open **Tools → Application updates** and click **Connect with GitHub**.
3. Copy the displayed code. The browser opens `https://github.com/login/device`; enter the code and approve the registered Signal Studio app.
4. The app checks the account and repository access, then checks releases.
5. Keep **Store in Keychain / Windows Credential Manager** selected to reuse the authorization across launches. Otherwise it lasts only for the current process.

The UI offers code copying, reopening the browser and cancellation. Denied or expired codes require a fresh connection attempt. If secure storage fails, sign-in continues for the current process and reports that limitation. Expiring access tokens are refreshed before checks/downloads; revoked or expired refresh tokens require sign-in again.

Checking releases does not sign the user out. If saving a rotated token to the OS credential store fails, the new token pair remains in memory and checking/downloading can continue. A warning explains that the latest credentials may last only for this process; another check retries storage. An HTTP 403/404 release error does not itself clear the local account or start a new device-code flow.

**Disconnect** removes locally stored GitHub credentials. To revoke authorization on GitHub too, use [Authorized GitHub Apps](https://github.com/settings/apps/authorizations). Disconnecting locally does not revoke other installations or other users.

## Troubleshooting

In **Application updates**, use **Connection diagnostics** to check the CA certificate store and HTTPS reachability of `github.com` and `api.github.com` separately. This test does not read or send credentials. A DNS error does not establish that the entire Internet connection is unavailable. When running from source on macOS, reopen the project directly from Finder using **Start Signal Studio.command** if a restricted parent process prevents network access.

Source builds add the pip environment's CA bundle to Python's default trust store when an installer bundle is absent. Packaged builds include a CA bundle. HTTPS certificate and hostname verification remain required. Corporate TLS inspection may require the administrator-provided CA through `SSL_CERT_FILE`; never turn off certificate verification.

| Message / problem | Resolution |
| --- | --- |
| Sign-in is not configured | Owner must supply the registered Client ID and rebuild |
| Device flow disabled | Enable Device Flow in the registered GitHub App |
| Repository access refused | Accept the invitation; confirm the app is installed on Signal-Studio with Contents read access |
| Connected, but no release available | Owner must publish a complete release; connection alone does not create installers |
| Code expired or authorization denied | Start sign-in again |
| Secure storage unavailable | Use session-only sign-in, or restore access to the OS credential store |

The advanced personal-token option remains for existing or managed installations. No client secret is included in the desktop app. Unit/GUI checks use simulated GitHub responses; an end-to-end sign-in must also be verified with the real registration, invited account and private release.

Protocol references: [GitHub App user tokens and device flow](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app), [refreshing device-flow tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/refreshing-user-access-tokens).
