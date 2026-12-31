Output docs/demo/stuck-loop.gif
Set Shell "bash"
Set Width 1100
Set Height 780
Set FontSize 16
Set Padding 16
Set TypingSpeed 18ms
Set Framerate 12
Set Theme "Catppuccin Mocha"
Hide
Type `export PS1='$ ' LOOPMASTER_MEMORY=none; clear`
Enter
Sleep 300ms
Show
Type `python3 docs/demo/stuck_loop.py`
Enter
Sleep 14s
