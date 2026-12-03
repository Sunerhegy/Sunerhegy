<p align="center">
  <img src="./assets/hero.svg" alt="Sunerhegy – Don't play. Manage your games." width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/100%25-vibe%20coded-8957e5?style=for-the-badge&labelColor=0d1117" alt="100% vibe coded" />
  <img src="https://img.shields.io/badge/built%20with-Claude%20Code-d97757?style=for-the-badge&labelColor=0d1117" alt="Built with Claude Code" />
  <img src="https://img.shields.io/badge/bots-running%2024%2F7-3fb950?style=for-the-badge&labelColor=0d1117" alt="Bots running 24/7" />
  <img src="https://img.shields.io/badge/status-shipping%20soon-1f6feb?style=for-the-badge&labelColor=0d1117" alt="Status: shipping soon" />
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=500&size=17&duration=2600&pause=900&color=58A6FF&center=true&vCenter=true&width=640&lines=I+don't+grind+games+%E2%80%94+I+build+systems+that+play+them.;Computer+vision+%C2%B7+OCR+%C2%B7+reinforcement+learning;One+control+center.+A+whole+fleet+of+bots.;100%25+vibe+coded" alt="Typing intro" />
</p>

<br />

## 👾 About

Bots that **see** the screen, **read** it, **decide**, **learn** from every match and **report back** to my phone —
all started, steered and supervised from one self-built control center with a local AI watchdog.

Every project here is **100 % vibe coded**: I design, direct, test and measure. The AI writes the code.

```yaml
focus:     game automation · computer vision · decision making
approach:  measure everything, change one thing, measure again
workflow:  idea → prompt → live test → data → next iteration
motto:     "Don't play. Manage your games."
```

## 🛰️ Control room

<p align="center">
  <img src="./assets/terminal.svg" alt="Boot log of the bot control center" width="100%" />
</p>

## 🎮 What I'm building

| | Project | What it does | Status |
|:--:|:--|:--|:--:|
| 🖥️ | **Bot Control Center** | Desktop + web dashboard that starts, controls and supervises every bot. Live logs, flow editor, local LLM watchdog, hourly push reports to my phone. | 🔜 |
| 🧠 | **Auto-Battler AI** | Plays a strategy auto-battler on its own: reads the shop, positions units, adapts to the opponent and learns which moves actually win (multi-armed bandit). | 🔜 |
| 🃏 | **Card Battler Bot** | Runs daily events, quests and leagues of a card battler end-to-end — drafts, energy management, rewards. | 🔜 |
| 🏰 | **Base Builder Manager** | Keeps a base-building game busy 24/7: attacks, upgrades, resources, builders, walls. | 🔜 |
| 🎯 | **Artillery Game Bot** | Physics-based aiming and weapon choice for an artillery shooter, tuned for max XP per hour. | 🔜 |

<sub>Repos go public one by one — ⭐ star or follow to catch the releases.</sub>

## 🧠 How a bot thinks

<p align="center">
  <img src="./assets/pipeline.svg" alt="How a bot thinks: capture, detect, read, decide, act, learn" width="100%" />
</p>

## 🏗️ Architecture

<p align="center">
  <img src="./assets/architecture.svg" alt="Architecture of the bot fleet" width="100%" />
</p>

**Design rules**
- **The dashboard knows nothing about games.** Games, settings, presets and flows live in an Obsidian vault — new game = new notes, no rebuild.
- **Every bot speaks the same protocol** (WebSocket v1: state, logs, commands, questions), so one UI controls them all.
- **A watchdog never sleeps.** A local LLM reads the logs, spots stuck bots and restarts them before I notice.

## 🧰 Toolbox

<p align="left">
  <img src="https://skillicons.dev/icons?i=python,pytorch,opencv,ts,react,electron,vite,tailwind,nodejs,obsidian,githubactions,git&perline=12" alt="Tech stack" />
</p>

<p align="left">
  <img src="https://img.shields.io/badge/YOLO-object%20detection-00FFFF?style=flat-square&labelColor=0d1117" alt="YOLO" />
  <img src="https://img.shields.io/badge/OCR-EasyOCR%20%C2%B7%20RapidOCR-58a6ff?style=flat-square&labelColor=0d1117" alt="OCR" />
  <img src="https://img.shields.io/badge/RL-Stable--Baselines3-8957e5?style=flat-square&labelColor=0d1117" alt="Reinforcement learning" />
  <img src="https://img.shields.io/badge/ADB-Android%20emulators-3ddc84?style=flat-square&labelColor=0d1117" alt="ADB" />
  <img src="https://img.shields.io/badge/Ollama-local%20LLM-ffffff?style=flat-square&labelColor=0d1117" alt="Ollama" />
  <img src="https://img.shields.io/badge/ntfy-push%20reports-317f6f?style=flat-square&labelColor=0d1117" alt="ntfy" />
</p>

## 🏙️ Contribution City

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./profile-3d-contrib/profile-night-rainbow.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./profile-3d-contrib/profile-season-animate.svg" />
    <img src="./profile-3d-contrib/profile-night-rainbow.svg" alt="3D contribution skyline" width="100%" />
  </picture>
</p>

<p align="center"><sub>Every building is a day of commits — the skyline grows with every project that ships. Rebuilt daily by GitHub Actions.</sub></p>

<br />

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:8957e5,45:1f6feb,100:0d1117&height=110&section=footer&text=Don't%20play.%20Manage%20your%20games.&fontSize=18&fontColor=ffffff&fontAlignY=72" alt="" width="100%" />
</p>
