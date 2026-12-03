<p align="center">
  <img src="./assets/hero.svg" alt="Sunerhegy – Don't play. Manage your games." width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/100%25-vibe%20coded-8957e5?style=for-the-badge&labelColor=0d1117" alt="100% vibe coded" />
  <img src="https://img.shields.io/badge/built%20with-Claude%20Code-d97757?style=for-the-badge&labelColor=0d1117" alt="Built with Claude Code" />
  <img src="https://img.shields.io/badge/bots-running%2024%2F7-3fb950?style=for-the-badge&labelColor=0d1117" alt="Bots running 24/7" />
  <img src="https://img.shields.io/badge/privacy-scanned%20before%20every%20push-1f6feb?style=for-the-badge&labelColor=0d1117" alt="Privacy scanned before every push" />
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=500&size=17&duration=2600&pause=900&color=58A6FF&center=true&vCenter=true&width=660&lines=I+don't+grind+games+%E2%80%94+I+build+systems+that+play+them.;Computer+vision+%C2%B7+OCR+%C2%B7+learning+from+every+match;One+control+center.+A+whole+fleet+of+bots.;100%25+vibe+coded" alt="Typing intro" />
</p>

<p align="center">
  <img src="./assets/stats.svg" alt="6 bots in the fleet · 1 control center · 160+ AI iterations · running 24/7" width="100%" />
</p>

## 👾 About

I build **automation that runs while I don't**: bots that **see** the screen, **read** it, **decide**, **learn** from every
match and **report back** to my phone — all started, steered and supervised from one self-built control center with a
local AI watchdog. Game bots are where it started; more automation and tools will follow.

Every project here is **100 % vibe coded**: I design, direct, test and measure. The AI writes the code.

```yaml
focus:     game automation · computer vision · decision making
approach:  measure everything, change one thing, measure again
workflow:  idea → prompt → live test → data → next iteration
motto:     "Don't play. Manage your games."
```

## 🚀 Projects

<!-- PROJECTS:START -->
### 🎮 Game automation

<p align="center">
  <a href="https://github.com/Sunerhegy?tab=repositories"><img src="./assets/cards/bot-control-center.svg" width="48%" alt="Bot Control Center" /></a>
  <a href="https://github.com/Sunerhegy?tab=repositories"><img src="./assets/cards/card-arena-bot.svg" width="48%" alt="Card Arena Bot" /></a>
</p>

<p align="center">
  <a href="https://github.com/Sunerhegy?tab=repositories"><img src="./assets/cards/card-battler-bot.svg" width="48%" alt="Card Battler Bot" /></a>
  <a href="https://github.com/Sunerhegy?tab=repositories"><img src="./assets/cards/base-builder-bot.svg" width="48%" alt="Base Builder Manager" /></a>
</p>

<p align="center">
  <a href="https://github.com/Sunerhegy?tab=repositories"><img src="./assets/cards/shellshock-live-bot.svg" width="48%" alt="Artillery Game Bot" /></a>
  <a href="https://github.com/Sunerhegy?tab=repositories"><img src="./assets/cards/mmo-farming-bot.svg" width="48%" alt="MMO Farming Bot" /></a>
</p>

<sub>0 of 6 projects public · cards rebuild automatically from each repo · ⭐ star or follow to catch the releases</sub>
<!-- PROJECTS:END -->

## 🛰️ Control room

<p align="center">
  <img src="./assets/terminal.svg" alt="Boot log of the bot control center" width="100%" />
</p>

## 🧠 How a bot thinks

<p align="center">
  <img src="./assets/pipeline.svg" alt="How a bot thinks: capture, detect, read, decide, act, learn" width="100%" />
</p>

| Step | What happens | Example |
|:--|:--|:--|
| **Capture** | Grab the frame as fast as possible | 40 ms straight from the emulator renderer instead of 1.4–3.5 s via ADB |
| **Detect** | Find units, cards and UI elements | YOLO troop detector, template matching, colour masks |
| **Read** | Turn pixels into numbers and words | RapidOCR / EasyOCR / Windows OCR, custom digit templates |
| **Decide** | Rules first, learning on top | Priority planners, placement scoring, multi-armed bandits |
| **Act** | Touch the game like a human would | Raw touch events over one persistent ADB shell, keyboard aiming |
| **Learn** | Every decision gets a score | Win rates per move, re-calibration after every shot |

## 🏗️ Architecture

<p align="center">
  <img src="./assets/architecture.svg" alt="Architecture of the bot fleet" width="100%" />
</p>

**Design rules**
- **The dashboard knows nothing about games.** Games, settings, presets and flows live in an Obsidian vault — new game = new notes, no rebuild.
- **Every bot speaks the same protocol** (WebSocket v1: state, logs, commands, questions), so one UI controls them all.
- **A watchdog never sleeps.** A local LLM reads the logs, spots stuck bots and escalates in four levels — from auto-fix to "human needed".
- **Bots never spend.** No purchases, no premium currency, no ranked games on protected accounts — hard-coded, not a setting.

## 🔒 How I ship

```text
work copy ──► export (allow-list only) ──► privacy scan ──► commit as noreply ──► GitHub ──► profile cards rebuild
```

- **Allow-list exports:** only code that is meant to be public leaves the work copy — no logs, screenshots, saves or notes.
- **Privacy scan before every push:** paths, e-mails, tokens, push topics and account names block the release automatically.
- **Self-updating profile:** every repo carries a small `project.yml`; the cards above rebuild from it every day.

## 🧰 Toolbox

<p align="left">
  <img src="https://skillicons.dev/icons?i=python,pytorch,opencv,ts,react,electron,vite,tailwind,nodejs,obsidian,githubactions,git&perline=12" alt="Tech stack" />
</p>

<p align="left">
  <img src="https://img.shields.io/badge/YOLO-object%20detection-00FFFF?style=flat-square&labelColor=0d1117" alt="YOLO" />
  <img src="https://img.shields.io/badge/OCR-RapidOCR%20%C2%B7%20EasyOCR%20%C2%B7%20WinRT-58a6ff?style=flat-square&labelColor=0d1117" alt="OCR" />
  <img src="https://img.shields.io/badge/learning-bandits%20%C2%B7%20Stable--Baselines3-8957e5?style=flat-square&labelColor=0d1117" alt="Learning" />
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
