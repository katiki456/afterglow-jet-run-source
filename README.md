# Afterglow: Jet Run

Fly through gold rings over the ocean. Each of three levels lasts 60 seconds of active flight. Score one point per ring. A miss lets the next ring through without adding a point. Boost increases the number of rings you can reach in a minute. The score screen waits for you to start the next level.

## Choose a version

| Version | Files relative to this README | Requirements |
| --- | --- | --- |
| Standalone | `index.html` | A modern browser with JavaScript, Canvas and Pointer Events. Works offline. |
| Python | `python/game.py`, `python/server.py`, `python/play.html` | Python 3.10 or newer on the host and a modern browser on the player’s device. No pip packages for local play. |

The two versions run independently. Keep this README and all four game files together in the repository. Exclude macOS metadata such as `._*` and `.DS_Store`, plus `__pycache__` and `*.pyc`.

## Run locally

Start in the directory containing this README.

**Standalone game.** Open `index.html` directly. For an HTTP preview, run the following command and visit [the standalone game](http://127.0.0.1:8000/index.html).

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

**Python game.** Run the following commands and visit [the Python game](http://127.0.0.1:8765/). Keep the terminal open while playing. Opening `play.html` directly will leave the start button disabled because the page needs the Python endpoint.

```sh
cd python
python3 -B server.py
```

Use `--port 8766` if 8765 is busy and adjust the URL accordingly. Stop either server with Ctrl+C.

### Play on a phone over trusted Wi-Fi

The default loopback address works only on the host computer. To allow a phone on the same private network to connect, substitute the computer's Wi-Fi IPv4 address for the example address below. Run one command from the folder containing this README.

```sh
# Standalone version
python3 -m http.server 8000 --bind 192.168.1.20

# Python version
python3 -B python/server.py --host 192.168.1.20 --port 8765
```

Open `http://192.168.1.20:8000/index.html` or `http://192.168.1.20:8765/` on the phone with the same address substitution. No Python installation is needed on the phone. These development servers use plain HTTP. The static preview exposes the current directory, so use only a trusted network and stop the server afterward.

## Controls

| Action | Touch | Keyboard |
| --- | --- | --- |
| Start, continue or replay | Tap the main button | Space |
| Aim | Tap the closest gold ring to line up, or drag anywhere on the flight area | Arrows or WASD |
| Boost | Tap Boost to toggle | Hold Shift |
| Pause and resume | Tap pause, then Resume | P |
| Restart the current level | Pause, then tap Restart level | R |

The aiming marker turns turquoise when aligned. Restarting a level keeps the scores from earlier levels. Refreshing the page starts a new run.

## Create a variation

Make a copy of the standalone file or the entire Python folder before editing. Both versions use the same starting values.

| Level | Speed multiplier | Ring radius | Course spread |
| --- | ---: | ---: | ---: |
| 1 | 1.00 | 0.205 | 0.85 |
| 2 | 1.15 | 0.190 | 1.00 |
| 3 | 1.30 | 0.175 | 1.10 |

1. For the standalone version, edit `levels`, `course` and `duration` in the script inside `index.html`. The `step` function handles flight and scoring. The `scene`, `ring` and `jet` functions draw the game.
2. For Python, edit `LEVELS`, `COURSE` and `DURATION` in `game.py`. The `Game` class processes input, advances the simulation and returns a view for rendering. For an easier final level, change `Level(1.3, .175, 1.1)` to `Level(1.2, .19, 1.0)`.
3. Course pairs are horizontal and vertical offsets. Positive values move right and down. Keep the scaled offsets within ±0.65 horizontally and ±0.46 vertically so manual steering can reach the centers. Try changing one pair at a time.
4. Edit `play.html` for the Python version's canvas drawing, controls and labels. Keep its projection and the tap calculation in `Game.command` consistent. If you change the number of levels or their duration, update the labels and timer formatting in each affected interface.
5. Restart the Python server after changes and reload the page. For the standalone game, reload the edited file. Edits to one version do not propagate to the other.

## Manual checks before release

Run these checks separately for each version. Use Safari on a phone for native touch behavior.

- In portrait, launch, tap the next gold ring and confirm the jet aligns and the score increases. Drag in all four directions and release. Rotate to landscape and repeat. Check that the page stays still and both buttons remain reachable.
- Toggle boost on and off. Check speed changes. Pause for five seconds and confirm the countdown stays fixed. Resume and try restarting the current level.
- On a keyboard, check Space, both steering key sets, Shift, P and R.
- Time each level with a stopwatch, excluding pauses. Confirm each runs for about 60 seconds, including with boost. Check both transitions, cumulative scores, the final total and Play Again.
- For Python, open two tabs and confirm they have independent scores. Stop the server during play and check that the page offers to reload. Restart the server before reloading.

## Deployment options

**Static hosting.** Copy only `index.html` into the site's public directory as its default page. Choose a static host with HTTPS. Open the published URL in desktop and mobile browsers and repeat the checks above. For a repository-based static site, select a publishing directory or build artifact containing the standalone file. Static hosting alone cannot run the Python game.

**Python hosting.** Choose an HTTPS host that supports a persistent Python WSGI process. Upload the three files under `python/` together. Set that directory as the working directory and configure the host's production WSGI server to load `server:application`. Use a single worker process so requests for a game reach the same in-memory session store. For a host that already provides Gunicorn and a PORT environment variable, an example start command is:

```sh
gunicorn --workers 1 --bind "0.0.0.0:${PORT}" server:application
```

Gunicorn is an optional production dependency. The bundled development server is intended for local testing. Serve the Python app at its own origin root, forwarding both `GET /` and `POST /frame` without caching. Use a separate hostname for the standalone game if offering both. Configure HTTPS, request limits and monitoring through the provider before public use.

### Python limitations

The browser sends input and requests updated frames roughly 30 times per second during flight. Latency affects steering, and offline play requires the server running locally. Sessions live in memory, expire after 30 minutes of inactivity and are capped at 128 entries. Older sessions can be evicted. Server restarts clear all progress. For a larger audience, plan for shared session storage, load testing and abuse controls. Neither version includes accounts or persistent high scores.
