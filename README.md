<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero.svg" />
  <img src="./assets/hero-light.svg" alt="Sunerhegy – Don't play. Manage your games. 100% vibe coded." width="100%" />
</picture>

<!-- LINKS:START -->
<!-- LINKS:END -->

I build automation for games and the tools around it. Every project here is 100% vibe coded: I design, direct and test, the AI writes the code.

<!-- PROJECTS:START -->
## Projects

<a href="https://github.com/Sunerhegy/bot-control-center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cards/bot-control-center.svg" />
  <img src="./assets/cards/bot-control-center-light.svg" alt="Bot Control Center" width="100%" />
</picture>
</a>

<a href="https://github.com/Sunerhegy/bot-control-center"><img src="https://raw.githubusercontent.com/Sunerhegy/bot-control-center/HEAD/.sunerhegy/showcase.png" alt="Bot Control Center screenshot" width="100%" /></a>

<a href="https://github.com/Sunerhegy/shellshock-live-bot">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cards/shellshock-live-bot.svg" />
  <img src="./assets/cards/shellshock-live-bot-light.svg" alt="ShellShock Live Bot" width="100%" />
</picture>
</a>

<a href="https://github.com/Sunerhegy/shellshock-live-bot"><img src="https://raw.githubusercontent.com/Sunerhegy/shellshock-live-bot/HEAD/.sunerhegy/showcase.png" alt="Illustration: simulated shots and the chosen bounce shot off the wall" width="100%" /></a>

<sub>Built with TypeScript · React · Electron · Node.js · Python · OpenCV · Windows</sub>
<!-- PROJECTS:END -->

<!-- HOW:START -->
## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/how-it-works.svg" />
  <img src="./assets/how-it-works-light.svg" alt="How the bots work: bots report to the hub, the app controls them, a watchdog supervises, the vault stores everything" width="100%" />
</picture>

- **Bots** watch the game, read it and decide. Each one sends its state, live image and logs to the hub over WebSocket.
- **The app** starts, stops and configures every bot from one window. It knows no game: each bot describes itself in its own YAML files.
- **The watchdog** checks heartbeats and logs. A local Ollama model escalates in four steps: retry, restart, push alert, hand over to a human.
- **The vault** is a plain folder that Obsidian can open, with each bot's settings, accounts and logs. No cloud, no account.
<!-- HOW:END -->

<!-- ACTIVITY:START -->
## Recent activity

- [ShellShock Live Bot v1.0.0](https://github.com/Sunerhegy/shellshock-live-bot/releases/tag/v1.0.0) released <sub>2026-12-04</sub>
- [Bot Control Center v1.0.0](https://github.com/Sunerhegy/bot-control-center/releases/tag/v1.0.0) released <sub>2026-12-04</sub>
<!-- ACTIVITY:END -->
