# REF! FOX v0.6 — mobile alpha

Desktop: `py -m pip install -r requirements.txt`, then `py main.py`.
Browser local test: `py -m pip install pygbag`, then `py -m pygbag --ume_block 0 .`, open http://localhost:8000.

Mobile: portrait and landscape layouts selected when loading the browser page. Reload after changing orientation. Desktop portrait preview: `py main.py --portrait`. Tap a mode, tap the formula bar or KEYBOARD to open the built-in formula keyboard. DONE closes it; CHECK submits. HINT and GUIDE are disabled in Month-End. Guide has PREV/NEXT/CLOSE. Desktop hotkeys remain available.

GitHub: create public repository ref-fox; upload this folder's contents (including .github) to main. Settings > Pages > Source > GitHub Actions. Run Publish game workflow manually if necessary. After successful deployment, copy the URL from Pages.

Browser/mobile compatibility needs real-device testing. The game uses an in-game keyboard, not native OS keyboard, to avoid mobile browser input inconsistencies. No actual user files are accessed.
