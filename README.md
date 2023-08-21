To start a screen session to the computer, plug in the USB and type:

```
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts
screen /dev/cu.usbserial-A9B566FX 19200
```

Alternatively:
```
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts // unsure if this one is necessary
source venv/bin/activate
python -m serial.tools.miniterm /dev/cu.usbserial-A9B566FX 19200 --encoding ASCII --eol CR
```

To use Wozmon:
```
FF00 <Enter> // Get the value at memory location FF00

FF00.FFFF // Get values at this range of memory locations
```

Magic hexdump to turn Binary into Wozmon input
```
hexdump -e '"1%03_ax: " 16/1 "%02X " "\n"' a.out | awk '{print toupper($0)}'
```
