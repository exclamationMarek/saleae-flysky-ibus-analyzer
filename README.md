# Flysky iBus decoder for Saleae Logic 2
Decodes the output of FlySky RC receivers that use their i.bus format, like the FS-A8S

![](images/poster.png)

## How to use

1. Add a async serial decoder with the following settings:
	* Baud rate 115200
	* One stop bit
	* No parity
	* All other settings "standard"

2. Add the "Flysly i.bus" decoder and select the async serial from step 1 as its input

3. Output format can be selected between:
	* "Raw", with values from 1000 to 2000, with 1500 being "center stick". This is equivalent to microseconds of pulse time of an RC servo PWM signal.
	* "Percent", with values from -100% to +100%, with 0 being "center stick"

4. Channel filter can be selected between:
	"All" showing all 14 channels of i.bus
	"CH n" showing only the nth channel, for easy observation of changes to that channel

![](images/settings.png)

## Example use cases

*Checking latency of radio link*
![](images/switch.png)
Channel A4 shows readout from the switch on the transmitter, D5 shows how (and when) the change is  reflected on the receiver.

![](images/stick.png)
Same setup can be done with an analog stick