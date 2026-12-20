# LinkedIn publishing

The workflow starts disabled. It posts plain text to a personal member account, never an organization. It uses a template and public GitHub metadata. There is no external AI service.

1. While signed in as [Muhammad Usaid](https://www.linkedin.com/in/muhammad-usaid-analyst/), [create a developer app](https://www.linkedin.com/developers/apps/new). Select an authorized LinkedIn Page, complete any verification and supply the required app details.
2. Under Products request **Share on LinkedIn** and **Sign In with LinkedIn using OpenID Connect**. Wait until your app has access.
3. In the [token generator](https://www.linkedin.com/developers/tools/oauth/token-generator) choose your app, member OAuth and the scopes `openid`, `profile` and `w_member_social`. Check that the consent screen is for your personal account. Authorize and note the expiry.
4. Add the token alone as [a repository Actions secret](https://github.com/Usaidprogramz/Usaidprogramz/settings/secrets/actions/new) named `LINKEDIN_ACCESS_TOKEN`. Never put it in a commit, issue, workflow input, screenshot or chat.
5. Open [LinkedIn project posts](https://github.com/Usaidprogramz/Usaidprogramz/actions/workflows/linkedin.yml). Run workflow from main in **preview** mode. Check the summary for a successful member check. The name check cannot verify your vanity URL or posting permission. Confirm the correct signed-in profile yourself.
6. Choose **activate** once. This pins the member ID hash and baselines all existing projects without posting. Later scheduled runs check twice hourly and publish at most one eligible public post per run. Use **pause** to stop. Reactivation skips work added while paused.
7. Renew the secret before the displayed expiration with a token for the same member and app. Run preview again. For immediate revocation remove the token and revoke the grant on LinkedIn.

## Eligibility and limitations

Use a clear project description and README.md. A new original public repository or project folder in the three monitored collections must have a README.md and a supported source file. The workflow checks a source file between 500 and 900,000 bytes for at least 300 characters and eight lines of code. It skips archives, private repositories, forks, flagged topics, incomplete metadata and unsupported files. Folder posts use the first suitable plain README line. The opening description may be quoted publicly. Add `linkedin-hide` or `portfolio-hide` before making a repository public to exclude it. Removing the topic can make it eligible again.

Review existing LinkedIn posts before activation. The workflow cannot check your personal post history. It tracks its own attempts using hashes in .github/linkedin-state.json. A reservation is pushed before submission. If a request fails or times out, inspect your feed and the run before any manual intervention. A reservation prevents blind retries. Do not delete the state file. A rename of a project folder can change its identity.

The [official publishing guide](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin) describes the member post endpoint. A successful submission returns HTTP 201. Keep the main branch and workflow code restricted to trusted collaborators.
