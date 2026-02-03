# Agora Python Server Gateway for Raspberry Pi

Simple video publisher using Agora Server Gateway SDK on Raspberry Pi. Captures video from camera with OpenCV and publishes to an Agora channel.

## Requirements

- Raspberry Pi (tested on aarch64)
- Python 3.11+
- Camera (USB or Pi Camera)

## Installation

```bash
# Clone the repo
git clone https://github.com/jayalbo/agora_python_server_gw_raspberry_pi.git
cd agora_python_server_gw_raspberry_pi

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Note:** The Agora SDK will automatically download native libraries on first run. If you encounter missing `.so` files, copy them from the `aarch64` folder (if available) to the SDK directory.

## Usage

```bash
source venv/bin/activate
python simple_video_publisher.py --appId YOUR_APP_ID --channelId CHANNEL_NAME
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--appId` | (required) | Agora App ID |
| `--channelId` | (required) | Channel name to join |
| `--userId` | cv2_publisher | User ID |
| `--token` | "" | Agora token (if required) |
| `--camera` | 0 | Camera device index |
| `--width` | 640 | Video width |
| `--height` | 480 | Video height |
| `--fps` | 15 | Frame rate |
| `--test` | false | Use test pattern instead of camera |

### Examples

```bash
# Stream from camera at default 640x480@15fps
python simple_video_publisher.py --appId YOUR_APP_ID --channelId test

# Stream at 1280x720@30fps
python simple_video_publisher.py --appId YOUR_APP_ID --channelId test --width 1280 --height 720 --fps 30

# Use test pattern (no camera needed)
python simple_video_publisher.py --appId YOUR_APP_ID --channelId test --test

# Use different camera
python simple_video_publisher.py --appId YOUR_APP_ID --channelId test --camera 1
```

Press `Ctrl+C` to stop streaming.

## Viewing the Stream

Join the same channel from any Agora client:
- [Agora Web Demo](https://webdemo.agora.io/)
- Agora mobile/desktop SDK apps

## Troubleshooting

### Missing .so files
If you get errors about missing shared libraries, you may need to copy additional `.so` files to the SDK directory:
```bash
cp /path/to/aarch64/*.so venv/lib/python3.11/site-packages/agora/agora_sdk/
```

### Camera not opening
- Check camera is connected: `ls /dev/video*`
- Test with: `python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"`
- Use `--test` flag to verify SDK works without camera

## License

MIT
