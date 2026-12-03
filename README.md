# Twenty Questions

Zippy the Genie is thinking of something: an animal, a food, an object or a place. You have **20 questions** to find out
what it is. Ask yes-or-no questions, use one hint when you are stuck, and make a guess when you think you know. The fewer
questions you need, the more points you score, and the best players reach the top of the leaderboard. The game is made
for every age: big buttons, one-tap starter questions for younger players, and a celebration when you win.

<!-- TODO: replace YOUR-USERNAME/YOUR-REPO with your GitHub repository -->
**[⬇️ Download the game (Releases page)](https://github.com/YOUR-USERNAME/YOUR-REPO/releases/latest)**

## Install and play

1. **Download** the installer for your computer from the [Releases page](https://github.com/YOUR-USERNAME/YOUR-REPO/releases/latest):

   | Your computer | File to download |
   |---|---|
   | Windows 10 or 11 (64-bit) | `TwentyQuestions-Setup-<version>.exe` |
   | Ubuntu 22.04+ or Debian 12+ (64-bit) | `TwentyQuestions-<version>-amd64.deb` (easiest) or `TwentyQuestions-<version>.AppImage` |

2. **Run it** and follow the screens.
   - **Windows:** double-click the file, then **Next** and **Finish**. Windows may show *"Windows protected your PC"*
     because the installer is not code-signed. Click **More info**, then **Run anyway**.
   - **Ubuntu/Debian, `.deb`:** double-click the file and press **Install**.
   - **Ubuntu/Debian, `.AppImage`:** right-click the file, **Properties**, **Permissions**, tick
     **Allow executing file as program**, then double-click it.

3. **Open the game** from the Start menu or the desktop icon (Windows), or from your applications menu (Linux).
   A small *Twenty Questions is running* window appears and your web browser opens the game.
   **Closing that small window stops the game.**

4. **First time only:** a setup window asks for your **OpenAI API key**.
   Paste it, press **Test key**, then **Save and play**.
   Adding an email and app password is optional and only needed if you want **Forgot password** to send emails.

   <!-- TODO: add a screenshot of the setup pop-up: docs/setup-popup.png -->
   ![The first-run setup window](docs/setup-popup.png)

5. **Create an account and play.** Pick a username, write down the **recovery code** you are shown, and press
   **Start a new game**.

## Rules

| Rule | What happens |
|---|---|
| The secret | The genie picks one of ten things: elephant, penguin, pizza, banana, bicycle, guitar, umbrella, pyramid, moon or telescope. You are told if it is an animal, a food, an object or a place |
| Your moves | Each turn you **ask** a yes/no question, **guess** what it is, or use your **hint** |
| Your 20 questions | Every move uses one question: a question, a wrong guess and the hint all cost one |
| Answers | The genie answers with one word: **yes**, **no**, **sometimes** or **hmm** (unclear) |
| Guessing | A right guess wins straight away. "an elephant", "the bike" and plurals count |
| The hint | Unlocks after 10 questions, can be used once, and never says the secret's name |
| Winning | Guess correctly within 20 questions |
| Losing | You use your 20th question without the right guess, and the genie shows the answer |
| Points | A win scores 50, plus 10 for every question you did not use, minus 15 if you used the hint. A loss scores 0 |
| Leaderboard | Ranked by total points, then wins, then your best (fewest questions) win. See *All time* or *This week* |
| Game ID | Every player gets a Game ID such as `TQ-7K3P9X`. It never changes, even if you change your username |

## Controls

| To do this | Do this |
|---|---|
| Ask a question | Type it in the box and press **Enter** or **❓ Ask** |
| Ask a starter question | Click one of the question buttons above the box |
| Guess | Type what you think it is and press **🎯 Guess** |
| Use your hint | Press **💡 Hint!** when it glows (after 10 questions) |
| Close the win/lose window | **Esc** or the ✕ button |
| Turn sound on or off | The 🔊 button in the top bar |
| Change your username, avatar or password | Click your name in the top bar |
| Change your key or email settings | **⚙️ Settings** in the top bar |

## Your OpenAI key and what it costs

The genie's answers come from OpenAI using **your own key**, so OpenAI charges **your** account.
In our test of 20 full games, one game cost about **$TODO** on average (see `submission/cost_report.md`).
The key is saved only on your computer and the game page never shows it again (only its last four characters).
Get a key at [platform.openai.com/api-keys](https://platform.openai.com/api-keys).

## Where your data lives

Your accounts, games and settings stay on your computer, in your own data folder (not the install folder):

| System | Folder |
|---|---|
| Windows | `%APPDATA%\TwentyQuestions` (paste this into the File Explorer address bar) |
| Linux | `~/.config/twenty-questions` |

It holds `settings.json` (your key and email settings, readable only by you), `twenty.db` (accounts, games, leaderboard) and
`launcher.log`. Updating the game keeps this folder.

## Uninstall

- **Windows:** Settings, Apps, **Twenty Questions**, Uninstall. You are asked *"Also remove my data?"*. The default is **No**.
- **Linux `.deb`:** remove *Twenty Questions* in the App Center, or run `sudo apt remove twenty-questions`.
- **Linux `.AppImage`:** delete the file.
- To also remove your data on Linux, delete `~/.config/twenty-questions`.

## Troubleshooting

| Problem | Try this |
|---|---|
| The page does not open | In the small *Twenty Questions is running* window, press **Open the game**, or type the address it shows into your browser |
| "Windows protected your PC" | Click **More info**, then **Run anyway** |
| Key rejected | Check you copied the whole key and that your OpenAI account has credit. The setup window opens again so you can fix it |
| Port in use | Nothing to do: the game picks a free port by itself. Use the address shown in the small window |
| I want to change my key | **⚙️ Settings** in the top bar |
| Forgot password says reset is off | Use your recovery code, or add an email and app password in **⚙️ Settings** |
| The AppImage will not start on Ubuntu | Use the `.deb` file instead, or install FUSE: `sudo apt install libfuse2` (22.04) or `sudo apt install libfuse2t64` (24.04) |

Developers: see [DEVELOPING.md](DEVELOPING.md) and [ARCHITECTURE.md](ARCHITECTURE.md).
