---
url: https://docs.github.com/en/actions/concepts/workflows-and-actions/custom-actions
retrieved: 2026-12-28
command: http-keyless scrape https://docs.github.com/en/actions/sharing-automations/creating-actions/about-custom-actions
statusCode: 200
transport: http-keyless
completeness: partial
omitted: 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture
title: About custom actions - GitHub Docs
---
In this article



# About custom actions

 Actions are individual tasks that you can combine to create jobs and customize your workflow. You can create your own actions, or use and customize actions shared by the GitHub community.

 Copy markdown Copy markdown Use with any LLM [View as Markdown (opens in new tab)Open page in another tab](/api/article/body?pathname=/en/actions/concepts/workflows-and-actions/custom-actions)[Ask Copilot (opens in new tab)Open directly in Copilot Chat](https://github.com/copilot?prompt=I%20need%20help%20with%20this%20GitHub%20Docs%20page%3A%20https%3A%2F%2Fdocs.github.com%2Fen%2Factions%2Fconcepts%2Fworkflows-and-actions%2Fcustom-actions.md)



## In this article


- [About custom actions](#about-custom-actions)
- [Types of actions](#types-of-actions)
- [Next steps](#next-steps)





## [About custom actions](#about-custom-actions)

 You can create actions by writing custom code that interacts with your repository in any way you'd like, including integrating with GitHub's APIs and any publicly available third-party API. For example, an action can publish npm modules, send SMS alerts when urgent issues are created, or deploy production-ready code.

 You can write your own actions to use in your workflow or share the actions you build with the GitHub community. To share actions you've built with everyone, your repository must be public.

 Actions can run directly on a machine or in a Docker container. You can define an action's inputs, outputs, and environment variables.

## [Types of actions](#types-of-actions)

 Note


You can build Docker container, JavaScript, and composite actions. Actions require a metadata file to define the inputs, outputs, and runs configuration for your action. Action metadata files use YAML syntax, and the metadata filename must be either `action.yml` or `action.yaml`. The preferred format is `action.yml`.




| Type | Linux | macOS | Windows |
| Docker container | | | |
| JavaScript | | | |
| Composite Actions | | | |

### [Docker container actions](#docker-container-actions)

 Docker containers package the environment with the GitHub Actions code. This creates a more consistent and reliable unit of work because the consumer of the action does not need to worry about the tools or dependencies.

 A Docker container allows you to use specific versions of an operating system, dependencies, tools, and code. For actions that must run in a specific environment configuration, Docker is an ideal option because you can customize the operating system and tools. Because of the latency to build and retrieve the container, Docker container actions are slower than JavaScript actions.

 Docker container actions can only execute on runners with a Linux operating system. Self-hosted runners must use a Linux operating system and have Docker installed to run Docker container actions. For more information about the requirements of self-hosted runners, see [Self-hosted runners reference](/en/actions/reference/runners/self-hosted-runners#requirements-for-self-hosted-runner-machines).

### [JavaScript actions](#javascript-actions)

 JavaScript actions can run directly on a runner machine, and separate the action code from the environment used to run the code. Using a JavaScript action simplifies the action code and executes faster than a Docker container action.

 To ensure your JavaScript actions are compatible with all GitHub-hosted runners (Ubuntu, Windows, and macOS), the packaged JavaScript code you write should be pure JavaScript and not rely on other binaries. JavaScript actions run directly on the runner and use binaries that already exist in the runner image.

 If you're developing a Node.js project, the GitHub Actions Toolkit provides packages that you can use in your project to speed up development. For more information, see the [actions/toolkit](https://github.com/actions/toolkit) repository.

### [Composite Actions](#composite-actions)

 A *composite* action allows you to combine multiple workflow steps within one action. For example, you can use this feature to bundle together multiple run commands into an action, and then have a workflow that executes the bundled commands as a single step using that action. To see an example, check out [Creating a composite action](/en/actions/tutorials/create-actions/create-a-composite-action).

## [Next steps](#next-steps)

 To learn about how to manage your custom actions, see [Managing custom actions](/en/actions/how-tos/create-and-publish-actions/manage-custom-actions).
