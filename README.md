# PolymarketOrderBookMp4

> **Disclaimer:** This is a proof-of-concept (POC) / minimum viable product (MVP) built for internal use. It is provided as-is without warranties and is not guaranteed to be production-ready.

## What it is

OrderBookMp4 is a lightweight tool that converts raw orderbook websocket message dumps into watchable MP4 videos. It takes tab-delimited JSONL files containing market data events and renders a split-screen bid/ask ladder visualization that traders can play back to review historical market activity frame by frame.

## Why it is

Reviewing raw websocket logs or spreadsheet snapshots is slow and error-prone when you want to understand how a market moved. By turning the data into a video, you can visually scan hours of orderbook history in minutes, spot gaps, see how liquidity shifted, and share findings with others without requiring them to parse JSON.

## How it is

The tool reads one or more market JSONL files, rebuilds the live Level-2 orderbook state from `book` snapshots and `price_change` deltas, and renders each update as a video frame using PIL. A timeline tracker ensures smooth playback even when the event stream has long idle gaps, while duplicate-frame suppression keeps file sizes reasonable. The final MP4 is encoded via `imageio` with an included ffmpeg codec.

## Prerequisites

- Python 3.10+
- `ffmpeg` (bundled automatically via `imageio[ffmpeg]`)

## Setup

1. Navigate to the `OrderBookMp4` folder:
   ```bash
   cd OrderBookMp4
   ```

2. Create and activate a virtual environment:
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

```bash
python main.py <folder_path>
```

`<folder_path>` should contain the market JSONL files you want to visualize.

### Output

Rendered videos are saved to the `videos/` directory (relative to the working directory):
```
videos/<filename>_orderbook.mp4
```

## Input Data Format

Each `.jsonl` file is tab-delimited:
```
<wall_ms>\t<json_payload>
```

Supported event types in the JSON payload:
- `book` — full snapshot replacement for a token
- `price_change` — delta updates per price level

## Configuration

Edit `config.py` to customize rendering behavior:

| Variable | Description |
|---|---|
| `WIDTH`, `HEIGHT`, `FPS` | Canvas dimensions and frame rate |
| `MAX_VIDEO_DURATION_MS` | Hard cap on generated video length |
| `SETTLE_BID_THRESHOLD` / `SETTLE_ASK_THRESHOLD` | Auto-stop triggers when market settles |
| `BG_COLOR`, `ASK_COLOR`, `BID_COLOR`, ... | UI color palette (RGB tuples) |
| `LADDER_LEVELS` | Number of orderbook rows to render per side |
| `OUTPUT_DIR` | Output directory name |

## Project Structure

```
OrderBookMp4/
├── config.py        # Visual & timing settings
├── main.py          # Orchestrator & event loop
├── orderbook.py     # L2 orderbook engine
├── parser.py        # JSONL reader & metadata extractor
├── renderer.py      # PIL frame renderer
├── timeline.py      # Frame scheduling & idle-gap capping
├── video_writer.py  # imageio / ffmpeg MP4 encoder
└── requirements.txt # Python dependencies
```

## License

This project is public but currently unlicensed. It is intended for demonstration and internal evaluation only. 