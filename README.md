To start a screen session to the computer, plug in the USB and type:

```
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts
screen /dev/cu.usbserial-A9B566FX 19200
```
