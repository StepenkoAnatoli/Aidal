---
url: https://docs.github.com/en/actions/reference/security/secrets
retrieved: 2026-12-28
command: http-keyless scrape https://docs.github.com/en/actions/reference/security/secrets
statusCode: 200
transport: http-keyless
completeness: partial
omitted: 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture
title: Secrets reference - GitHub Docs
---
In this article



# Secrets reference

 Find technical information about secrets in GitHub Actions.

 Copy markdown Copy markdown Use with any LLM [View as Markdown (opens in new tab)Open page in another tab](/api/article/body?pathname=/en/actions/reference/security/secrets)[Ask Copilot (opens in new tab)Open directly in Copilot Chat](https://github.com/copilot?prompt=I%20need%20help%20with%20this%20GitHub%20Docs%20page%3A%20https%3A%2F%2Fdocs.github.com%2Fen%2Factions%2Freference%2Fsecurity%2Fsecrets.md)



## In this article


- [Naming your secrets](#naming-your-secrets)
- [Limits for secrets](#limits-for-secrets)
- [When GitHub Actions reads secrets](#when-github-actions-reads-secrets)
- [Automatically redacted secrets](#automatically-redacted-secrets)
- [Security](#security)





## [Naming your secrets](#naming-your-secrets)

 Tip


To help ensure that GitHub redacts your secrets in logs correctly, avoid using structured data as the values of secrets.

 The following rules apply to secret names:



- Can only contain alphanumeric characters (`[a-z]`, `[A-Z]`, `[0-9]`) or underscores (`_`). Spaces are not allowed.

- Must not start with the `GITHUB_` prefix.

- Must not start with a number.

- Are case insensitive when referenced. GitHub stores secret names as uppercase regardless of how they are entered.

- Must be unique to the repository, organization, or enterprise where they are created.

 If a secret with the same name exists at multiple levels, the secret at the lowest level takes precedence. For example, if an organization-level secret has the same name as a repository-level secret, then the repository-level secret takes precedence. Similarly, if an organization, repository, and environment all have a secret with the same name, the environment-level secret takes precedence.

## [Limits for secrets](#limits-for-secrets)

 You can store up to 1,000 organization secrets, 100 repository secrets, and 100 environment secrets.

 A workflow created in a repository can access the following number of secrets:



- All 100 repository secrets.

- If the repository is assigned access to more than 100 organization secrets, the workflow can only use the first 100 organization secrets (sorted alphabetically by secret name).

- All 100 environment secrets.

 Secrets are limited to 48 KB in size. To store larger secrets, see [Using secrets in GitHub Actions](/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets#storing-large-secrets).

## [When GitHub Actions reads secrets](#when-github-actions-reads-secrets)

 Organization and repository secrets are read when a workflow run is queued, and environment secrets are read when a job referencing the environment starts.

## [Automatically redacted secrets](#automatically-redacted-secrets)

 GitHub automatically redacts the following sensitive information from workflow logs.

 Note

 If you would like other types of sensitive information to be automatically redacted, please reach out to us in our [community discussions](https://github.com/orgs/community/discussions?discussions_q=is%3Aopen+label%3AActions).



- 32-byte and 64-byte Azure keys

- Azure AD client app passwords

- Azure Cache keys

- Azure Container Registry keys

- Azure Function host keys

- Azure Search keys

- Database connection strings

- HTTP Bearer token headers

- JWTs

- NPM author tokens

- NuGet API keys

- v1 GitHub installation tokens

- v2 GitHub installation tokens (`ghp`, `gho`, `ghu`, `ghs`, `ghr`)

- v2 GitHub PATs

## [Security](#security)

 For security best practices using secrets, see [Secure use reference](/en/actions/reference/security/secure-use#use-secrets-for-sensitive-information).
