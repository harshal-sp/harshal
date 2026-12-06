<p align="center">
  <a href="https://harshal.ai">
    <picture>
      <source srcset="packages/console/app/src/asset/logo-ornate-dark.svg" media="(prefers-color-scheme: dark)">
      <source srcset="packages/console/app/src/asset/logo-ornate-light.svg" media="(prefers-color-scheme: light)">
      <img src="packages/console/app/src/asset/logo-ornate-light.svg" alt="Harshal logo">
    </picture>
  </a>
</p>
<p align="center">Der Open-Source KI-Coding-Agent.</p>
<p align="center">
  <a href="https://harshal.ai/discord"><img alt="Discord" src="https://img.shields.io/discord/1391832426048651334?style=flat-square&label=discord" /></a>
  <a href="https://www.npmjs.com/package/harshal-ai"><img alt="npm" src="https://img.shields.io/npm/v/harshal-ai?style=flat-square" /></a>
  <a href="https://github.com/anomalyco/harshal/actions/workflows/publish.yml"><img alt="Build status" src="https://img.shields.io/github/actions/workflow/status/anomalyco/harshal/publish.yml?style=flat-square&branch=dev" /></a>
</p>

<p align="center">
  <a href="README.md">English</a> |
  <a href="README.zh.md">简体中文</a> |
  <a href="README.zht.md">繁體中文</a> |
  <a href="README.ko.md">한국어</a> |
  <a href="README.de.md">Deutsch</a> |
  <a href="README.es.md">Español</a> |
  <a href="README.fr.md">Français</a> |
  <a href="README.it.md">Italiano</a> |
  <a href="README.da.md">Dansk</a> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.pl.md">Polski</a> |
  <a href="README.ru.md">Русский</a> |
  <a href="README.bs.md">Bosanski</a> |
  <a href="README.ar.md">العربية</a> |
  <a href="README.no.md">Norsk</a> |
  <a href="README.br.md">Português (Brasil)</a> |
  <a href="README.th.md">ไทย</a> |
  <a href="README.tr.md">Türkçe</a> |
  <a href="README.uk.md">Українська</a> |
  <a href="README.bn.md">বাংলা</a> |
  <a href="README.gr.md">Ελληνικά</a> |
  <a href="README.vi.md">Tiếng Việt</a>
</p>

[![Harshal Terminal UI](packages/web/src/assets/lander/screenshot.png)](https://harshal.ai)

---

### Installation

```bash
# YOLO
curl -fsSL https://harshal.ai/install | bash

# Paketmanager
npm i -g harshal-ai@latest        # oder bun/pnpm/yarn
scoop install harshal             # Windows
choco install harshal             # Windows
brew install anomalyco/tap/harshal # macOS und Linux (empfohlen, immer aktuell)
brew install harshal              # macOS und Linux (offizielle Brew-Formula, seltener aktualisiert)
sudo pacman -S harshal            # Arch Linux (Stable)
paru -S harshal-bin               # Arch Linux (Latest from AUR)
mise use -g harshal               # jedes Betriebssystem
nix run nixpkgs#harshal           # oder github:anomalyco/harshal für den neuesten dev-Branch
```

> [!TIP]
> Entferne Versionen älter als 0.1.x vor der Installation.

### Desktop-App (BETA)

Harshal ist auch als Desktop-Anwendung verfügbar. Lade sie direkt von der [Releases-Seite](https://github.com/anomalyco/harshal/releases) oder [harshal.ai/download](https://harshal.ai/download) herunter.

| Plattform             | Download                           |
| --------------------- | ---------------------------------- |
| macOS (Apple Silicon) | `harshal-desktop-mac-arm64.dmg`   |
| macOS (Intel)         | `harshal-desktop-mac-x64.dmg`     |
| Windows               | `harshal-desktop-windows-x64.exe` |
| Linux                 | `.deb`, `.rpm` oder AppImage       |

```bash
# macOS (Homebrew)
brew install --cask harshal-desktop
# Windows (Scoop)
scoop bucket add extras; scoop install extras/harshal-desktop
```

#### Installationsverzeichnis

Das Installationsskript beachtet die folgende Prioritätsreihenfolge für den Installationspfad:

1. `$HARSHAL_INSTALL_DIR` - Benutzerdefiniertes Installationsverzeichnis
2. `$XDG_BIN_DIR` - XDG Base Directory Specification-konformer Pfad
3. `$HOME/bin` - Standard-Binärverzeichnis des Users (falls vorhanden oder erstellbar)
4. `$HOME/.harshal/bin` - Standard-Fallback

```bash
# Beispiele
HARSHAL_INSTALL_DIR=/usr/local/bin curl -fsSL https://harshal.ai/install | bash
XDG_BIN_DIR=$HOME/.local/bin curl -fsSL https://harshal.ai/install | bash
```

### Agents

Harshal enthält zwei eingebaute Agents, zwischen denen du mit der `Tab`-Taste wechseln kannst.

- **build** - Standard-Agent mit vollem Zugriff für Entwicklungsarbeit
- **plan** - Nur-Lese-Agent für Analyse und Code-Exploration
  - Verweigert Datei-Edits standardmäßig
  - Fragt vor dem Ausführen von bash-Befehlen nach
  - Ideal zum Erkunden unbekannter Codebases oder zum Planen von Änderungen

Außerdem ist ein **general**-Subagent für komplexe Suchen und mehrstufige Aufgaben enthalten.
Dieser wird intern genutzt und kann in Nachrichten mit `@general` aufgerufen werden.

Mehr dazu unter [Agents](https://harshal.ai/docs/agents).

### Dokumentation

Mehr Infos zur Konfiguration von Harshal findest du in unseren [**Docs**](https://harshal.ai/docs).

### Beitragen

Wenn du zu Harshal beitragen möchtest, lies bitte unsere [Contributing Docs](./CONTRIBUTING.md), bevor du einen Pull Request einreichst.

### Auf Harshal aufbauen

Wenn du an einem Projekt arbeitest, das mit Harshal zusammenhängt und "harshal" als Teil seines Namens verwendet (z.B. "harshal-dashboard" oder "harshal-mobile"), füge bitte einen Hinweis in deine README ein, dass es nicht vom Harshal-Team gebaut wird und nicht in irgendeiner Weise mit uns verbunden ist.

---

**Tritt unserer Community bei** [Discord](https://discord.gg/harshal) | [X.com](https://x.com/harshal)
