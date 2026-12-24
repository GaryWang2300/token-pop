# Token Pop

A small pixel-art window that floats over everything and shows how many tokens Claude Code is using, and how much of your plan is left. For Mac, Windows and Linux.

<img src="docs/pop.png" width="225" alt="Token Pop showing tokens a second, this chat, today, and both plan limits"> <img src="docs/ocean.png" width="225" alt="Token Pop in blue with a graph, chat fullness and the model"> <img src="docs/paper.png" width="225" alt="Token Pop in a light color with only three things turned on">

*The numbers in these pictures are made up.*

## What it shows

You can turn each of these on or off, and change the order.

| Info | What it means |
|---|---|
| **Tokens a second** | New tokens from every chat, averaged over the last minute |
| **Last 20 minutes** | A graph of the same |
| **This chat** | The chat you typed in last, with its helpers |
| **Chat fullness** | How much of its memory the chat has used |
| **Model** | The model that answered last in this chat |
| **Today** | Every chat on this computer since midnight |
| **Written today** | Only what Claude wrote and thought |
| **Last 7 days** | Every chat on this computer |
| **Working now** | Chats that finished a step in the last minute |
| **5-hour and weekly limit** | What is left of your plan, and when it resets |

You can also change its size, colors, position and see-through, or lock it in place.

## How to use it

| To | Do this |
|---|---|
| Change anything | Click the gear, or right-click the window |
| Resize it | Drag its bottom right corner |
| Move it | Drag it anywhere |
| Turn it off | Click the X. It also stops opening at login |
| Turn it on again | Open Token Pop from your apps |

## How it counts

- **Tokens** come from the logs Claude Code keeps on your computer. It looks at them every second. Claude Code writes to its logs when it finishes a step, so the numbers jump then and stay still during a long step.
- **New and re-read tokens are separate.** Claude re-reads the chat at every step. Those tokens count for much less, so they have their own line.
- **Limits** come from Claude Code's own `/usage` report, about once a minute while you use it and every 5 minutes otherwise. Asking for it uses no tokens. That report shows how much is *used*, so 11% used there is 89% left here.
- It only knows about Claude Code on this computer. Chats on claude.ai aren't in the token counts, but your plan's limits do include them.
- Limits need a paid Claude plan. If you pay for the API by use, turn them off.

## Privacy

Token Pop sends nothing anywhere itself. It has no account and no tracking. It reads your logs only to count tokens, and saves only your choices, your limits and how full your newest chats are. For the limits, it runs Claude Code, which asks Anthropic with the account you're signed in to.

## What it changes on your computer

- It opens when you log in, until you turn it off.
- It adds a `statusLine` entry to Claude Code's settings, which tells it how full a chat is. A backup is saved first. If you already have a status line, it's left alone, and chat fullness shows no percentage.

Removing it with the steps below undoes both.

## How to set it up

You need [Claude Code](https://code.claude.com/docs/en/setup). There is no ready-made download, so you set it up yourself with a few steps. First, on this page, click **Code**, then **Download ZIP**, and open the ZIP.

### Mac

You need macOS 15 or later and Apple's build tools. If you don't have them, run `xcode-select --install` in Terminal.

1. Download the ZIP and open it (see above).
2. In Terminal, type `cd ` with a space after it, drag the Token Pop folder into the window and press Return.
3. Run:

   ```sh
   zsh install.sh
   ```

This builds the app on your Mac, puts it in Applications and opens it. **To remove it,** run `zsh uninstall.sh` in the same folder.

### Windows (experimental)

1. Install [Python](https://www.python.org/downloads/) 3.9 or later.
2. Download the ZIP (see above), extract it and open the folder. Right-click an empty space and choose **Open in Terminal**.
3. Run:

   ```powershell
   py windows-linux\install.py
   ```

**To remove it,** run `py windows-linux\install.py --remove`.

It counts the Claude Code you use in Windows itself. If you use it inside WSL, those chats are not counted.

### Linux (experimental)

These steps are for Ubuntu and Debian. Other systems have the same tools under similar names.

1. Install Python's window part:

   ```sh
   sudo apt install python3-tk
   ```

2. Download the ZIP and extract it (see above). Open a terminal in the folder and run:

   ```sh
   python3 windows-linux/install.py
   ```

**To remove it,** run `python3 windows-linux/install.py --remove`.

**To update** on any system, download it again and repeat the last step. Your choices stay.

## What has been tested

- **Mac:** used on one Mac with macOS 27. GitHub's test computers also build and try it on macOS 15 and 26.
- **Windows and Linux:** only on GitHub's test computers (Windows Server 2022 and 2025, Ubuntu 22.04 and 24.04, Debian 12), never on a real one yet. On Linux it was only tried without Wayland. If you try it, please [open an issue](https://github.com/GaryWang2300/token-pop/issues) and say what happened.

The tests are in [`tests/`](tests), and they run after every change.

## License

[MIT](LICENSE). See [CREDITS](CREDITS.md) for the font.

Token Pop is an independent project. It isn't made or endorsed by Anthropic.
