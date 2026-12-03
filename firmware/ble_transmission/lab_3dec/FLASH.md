# Getting the lab build onto the Nano ESP32

**Status: none of these routes has been run on the board.** The project builds here (PlatformIO 6.2.0, espressif32@6.9.0) and the images in `flash/` were checked on the PC. The steps are from PlatformIO's board file and Arduino's documentation; where a step is from general experience only, it says so. Try route 1 first.

Before any route: **unplug the power bank.** Only one supply at a time (AA: never the power bank and laptop USB together). Use a USB-C **data** cable.

It worked if the Serial monitor (115200) shows `[tx] H fw=ble3 ... m=T deg=83 trk=ok ard=ok mot=ok sen=ok` and the page lists **G8-SolarTracker**.

## Route 1: Chimdi's laptop (PlatformIO and his project are already there)

Safest: open the lab folder as its own project, so nothing of his is overwritten.

1. Get the repository (`git pull`, or *Code → Download ZIP* on GitHub) and in VS Code choose *File → Open Folder…* → `firmware/ble_transmission/lab_3dec/tracker_lab`.
2. Wait for PlatformIO to finish loading the project (first time: it downloads espressif32 6.9.0, a few minutes).
3. Plug the board in. Press **→ (Upload)** in the blue bar at the bottom, or in a terminal in that folder:
   ```
   pio run -t upload
   pio device monitor -b 115200
   ```
4. If the upload ends with "No DFU capable USB device available": double-press the white RST button (see "Bootloader mode" below) and press Upload again.

Or, to put it in his own project folder: copy `tracker_lab/platformio.ini`, `tracker_lab/include/*` and `tracker_lab/src/*` over his, **after committing his own work** (the copy replaces `main.cpp`, `power_monitor.*`, `servo_driver.*`, `transmission.*`), or run `git apply changes_vs_chimdi_b60595e.patch` in a clean b60595e. Then Upload.

## Route 2: any laptop with VS Code (Windows or Mac)

1. Install VS Code, then the **PlatformIO IDE** extension (Extensions → search "PlatformIO IDE" → Install; restart VS Code when it asks).
   Without VS Code, PlatformIO alone also works: `python3 -m pip install --user platformio` (Mac; on Windows `py -m pip install --user platformio`), then use `python3 -m platformio` wherever these steps say `pio`.
2. Open the folder `tracker_lab` and upload, as in route 1 steps 1 to 3.
3. **How the upload works.** For this board PlatformIO uploads over USB **DFU** with `dfu-util` (`"protocol": "dfu"`, USB id 2341:0070, in its board file `arduino_nano_esp32.json`); it downloads the tool itself. There is no serial port to choose for the upload.
4. **Mac:** no driver. If the board is not found, put it in bootloader mode (below) and upload again.
5. **Windows:** DFU needs a WinUSB driver for the board. *Not verified here, from general experience:* the easiest way to get it is to install the Arduino IDE and, in its Boards Manager, "Arduino ESP32 Boards", which installs the driver; then PlatformIO's upload works. If "No DFU capable USB device available" stays after that, use bootloader mode, another USB port, or route 3.

Already have `firmware.bin` and dfu-util, and no time to build? `dfu-util -d 2341:0070 -D flash/firmware.bin`, then press RST. (PlatformIO runs the same with Arduino's dfu-util build and one extra flag, `-Q`.) *Not run here.*

### Bootloader mode (for routes 1 and 2)

From Arduino's user manual, <https://docs.arduino.cc/tutorials/nano-esp32/cheat-sheet/> ("Arduino Bootloader Mode"): with the board powered, press RST once, and press it again when the RGB LED flashes. A slowly pulsing green LED means the board is in bootloader mode and no sketch is running. (On some early boards green and blue are swapped, the manual says.) Upload, then press RST once.

## Route 3: a browser only (Chrome or Edge on a laptop), no installation

This writes the merged image over USB with Espressif's web flasher. It needs the board in **ROM boot mode**, which Arduino describes in the same manual ("ROM Boot Mode") and in <https://support.arduino.cc/hc/en-us/articles/9810414060188-Reset-the-Arduino-bootloader-on-the-Nano-ESP32>:

1. Connect a jumper wire between **GND and B1**. The RGB LED turns green or blue.
2. With the jumper in place, press RST.
3. Remove the jumper. The LED stays on, purple or yellow: firmware download mode.
4. Open <https://espressif.github.io/esptool-js/>. Under *Program*, press **Connect** and pick the board's port (it may show under an unexpected name).
5. Set **Flash Address** to `0x0`, choose the file `flash/g8_lab3dec_merged_0x0.bin`, press **Program**. Do **not** press *Erase Flash*: the board's own recovery program sits higher up in the flash (0xF70000) and this image leaves it alone.
6. When it has finished, press RST on the board.

Steps 1 to 3 and 6 are Arduino's. Steps 4 and 5 are how the esptool-js page is laid out as far as I know it; *not run here*. Arduino's article does the same job from the Arduino IDE (*Programmer: Esptool*, *Upload Using Programmer*), which is the fallback if the web page will not connect.

What is in the merged image (offsets from the PlatformIO build; ESP32-S3, flash mode dio, 80 MHz, 16 MB):

| Address | File |
| --- | --- |
| 0x0 | `bootloader.bin` |
| 0x8000 | `partitions.bin` (`app3M_fat9M_fact512k_16MB`) |
| 0xe000 | `boot_app0.bin` |
| 0x10000 | `firmware.bin` |

With esptool on a computer instead of the web page (*not run here*): `esptool.py --chip esp32s3 write_flash 0x0 flash/g8_lab3dec_merged_0x0.bin`.

## After flashing

1. Serial monitor at 115200: the `[tx] H fw=ble3 ...` line appears about 15 s after power-on (up to 10 s waiting for Serial, 3 s of sensor readings; 5 s more with "where?" if the panel's INA219 does not answer).
2. Unplug the laptop, **then** connect the power bank. The board starts by itself within about 20 s; connect from the page.
3. Going back to Chimdi's own firmware is just an upload of his project.
