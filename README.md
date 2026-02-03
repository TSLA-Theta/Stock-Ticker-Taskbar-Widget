# Stock Ticker Taskbar

A lightweight real-time stock ticker widget for Windows that sits on your taskbar.

![Screenshot](screenshot-V1.png)

## Features

FIRST ROW
- Trend Indicator (green=8>21 EMA, red=8<21 EMA)
- Ticker symbol
- Real-time price (updates every 60 seconds, or 5 minutes when market closed)
- Dollar change
- VWAP indicator (▲V above, ▼V below)
- SPY/QQQ market status dots

SECOND ROW
- Relative strength vs SPY indicator (⊕ outperforming, ⊖ underperforming, ⊜ neutral)
- 8 EMA (color-coded: green if price above, red if below)
- 21 EMA (color-coded: green if price above, red if below)
- 50 SMA (color-coded: green if price above, red if below)

THIRD ROW
- Session indicator (🔔 market open, 🌙 extended hours, ◌ closed)
- Daily range bar with current position
- Volume bars (6 blocks; red <50%, gray 50-150%, green >150%)

OTHER FUNCTIONS
- Click to cycle through symbols
- Always-on-top, compact design

## Default Symbols

TSLA, SPY, QQQ, NVDA, TLT, VIX, ^TNX, AVUV, NTSX, SCHB

## Download

👉 [Download ZIP](https://github.com/TSLA-Theta/Stock-Ticker-Taskbar-Widget/archive/refs/heads/main.zip)

## Installation

### Prerequisites
- Windows 10 or 11
- Python 3.8+ ([Download here](https://www.python.org/downloads/))

### Setup (2 Steps)

**Step 1: Install Python**
- Download from https://www.python.org/downloads/
- Run installer
- **IMPORTANT:** Check "Add Python to PATH"
- Restart your computer

**Step 2: Run the Installer**
- Download and extract the ZIP file
- Double-click `install.bat` inside the extracted folder
- It will automatically install dependencies and set everything up
- Wait for "Installation Complete!" (ignore any yellow warnings and just wait for install to complete)

That's it! You're done.

## Running

- Double-click `launch.bat` or use the desktop shortcut
- Launch may take 20-30 seconds and then ticker widget appears in bottom-right corner

## Usage

- **Left-click:** Cycle through symbols
- **Right-click:** Menu (move, refresh, quit)
- **Hover:** See detailed info with color-coded values (green=bullish/above, red=bearish/below)
- **Add Symbol:** Add Symbol (will remember until you quit the widget; to save persistently, see below)

## Shortcut

The installer automatically creates a "Stock Ticker" shortcut on your Desktop. Just double-click it anytime to launch.

## Customization

Want to track different symbols?

- Right-click on the widget → Add Symbol (will remember until you quit the widget)
- To make a symbol persistent, edit it directly in the code:
  1. Right-click the widget → Quit (to close it first)
  2. Open `app.py` with Notepad (it's in your `AppData\Local\Stock-Ticker` folder)
  3. Find the `AVAILABLE_SYMBOLS` line
  4. Change the symbols to whatever you want
  5. Save and double-click the Desktop shortcut to restart

## Notes

- Uses Yahoo Finance data (free, ~15 second delay)
- Windows only
- Runs silently in background
- Files are installed to your AppData local folder (no admin rights needed)
- To close: Right-click → Quit

## Disclaimer

**For informational and fun purposes only. Not financial advice. Use at your own risk. No warranty provided. Author not responsible for trading decisions or technical issues.**

## License

MIT License - See [LICENSE](LICENSE) file. Copyright TeslaTheta.

## Contributing

Feel free to improve and build on this! Bug reports, feature requests, and pull requests are all welcome. Open an issue or fork the repo and go for it.