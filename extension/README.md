# SignSync Chrome Extension

Chrome extension for real-time sign language interpretation in Google Meet.

## Installation

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable "Developer mode" (toggle in top right)
3. Click "Load unpacked"
4. Select the `extension/` directory

## Usage

1. Join a Google Meet call
2. Click the SignSync extension icon
3. Configure settings:
   - Enter API URL (default: http://localhost:8000)
   - Enable/disable captions
   - Enable/disable avatar
   - Enable/disable video processing
   - Set caption position and size
4. Click "Save Settings"
5. Captions will appear on screen when signs are detected

## Features

- Real-time sign language recognition
- Live captions overlay
- Optional avatar animation
- Customizable caption position and size
- Low-latency processing (<100ms)
- Privacy-focused (processing can be done locally)

## Privacy

- Video processing is done locally or sent to your configured API
- No data is sent to third-party services
- All settings are stored locally in Chrome

## Troubleshooting

- **Captions not appearing**: Check that API is running and accessible
- **No predictions**: Ensure camera permissions are granted and hands are visible
- **Extension not working**: Reload the Google Meet page after changing settings







